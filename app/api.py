from __future__ import annotations

import csv
from collections import deque
import hashlib
import hmac
import io
import logging
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from fastapi.responses import PlainTextResponse, Response
from app.rules import category_for
from app import store

@asynccontextmanager
async def lifespan(_: FastAPI):
    store.init_db()
    from app.jobs import start_worker
    stop = start_worker()
    try:
        yield
    finally:
        stop.set()


app = FastAPI(title="SehatSathi API", version="0.3.0", lifespan=lifespan)
from app.semantic import SemanticUnavailable


@app.exception_handler(SemanticUnavailable)
async def semantic_unavailable(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=503, content={"detail": "The configured local embedding model is unavailable."})
allowed_origins = [x.strip() for x in os.getenv("SEHATSAATHI_ALLOWED_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501").split(",") if x.strip()]
allowed_hosts = [x.strip() for x in os.getenv("SEHATSAATHI_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type", "X-Request-ID"])
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
logger = logging.getLogger("sehatsaathi.api")
LOGIN_FAILURES: dict[str, list[float]] = {}
PUBLIC_AUTH_ATTEMPTS: deque[float] = deque()
PUBLIC_AUTH_LOCK = Lock()
METRIC_LOCK = Lock()
REQUEST_METRICS = {"requests": 0, "server_errors": 0, "duration_ms_total": 0.0, "duration_ms_max": 0.0}
LOGIN_FAILURE_WINDOW_SECONDS = 300
MAX_LOGIN_TRACKED_USERNAMES = 5000
SYNTHETIC_ONLY = os.getenv("SEHATSAATHI_SYNTHETIC_ONLY", "false").casefold() in {"1", "true", "yes"}
DUMMY_SALT = bytes.fromhex("c4d7b77f25e4a7c56e5ad278f88ddc1e")
DUMMY_PASSWORD_HASH = hashlib.pbkdf2_hmac("sha256", b"not-a-real-password", DUMMY_SALT, 310000).hex()


@app.middleware("http")
async def security_headers(request, call_next):
    started = time.perf_counter()
    supplied_request_id = request.headers.get("X-Request-ID", "")
    request_id = supplied_request_id if re.fullmatch(r"[A-Za-z0-9._-]{1,80}", supplied_request_id) else str(uuid4())
    audit_owner = None
    should_audit = request.method in {"POST", "PUT", "DELETE"} or (
        request.method == "GET" and request.url.path.endswith(("/original", "/report.csv", "/report.pdf")))
    if should_audit and request.headers.get("Authorization"):
        from starlette.concurrency import run_in_threadpool
        from app.audit import owner_from_header
        try:
            audit_owner = await run_in_threadpool(owner_from_header, request.headers.get("Authorization"))
        except Exception:
            logger.error("audit_identity_unavailable request_id=%s", request_id)
    try:
        response = await call_next(request)
    except Exception as exc:
        from fastapi.responses import JSONResponse
        logger.error("request_failed request_id=%s error_type=%s", request_id, type(exc).__name__)
        response = JSONResponse(status_code=500, content={"detail": "An internal error occurred."})
    elapsed_ms = (time.perf_counter() - started) * 1000
    with METRIC_LOCK:
        REQUEST_METRICS["requests"] += 1
        if response.status_code >= 500:
            REQUEST_METRICS["server_errors"] += 1
        REQUEST_METRICS["duration_ms_total"] += elapsed_ms
        REQUEST_METRICS["duration_ms_max"] = max(REQUEST_METRICS["duration_ms_max"], elapsed_ms)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = request_id
    route = getattr(request.scope.get("route"), "path", "<unmatched>")
    if should_audit and route != "<unmatched>":
        from starlette.concurrency import run_in_threadpool
        from app.audit import record
        try:
            await run_in_threadpool(record, audit_owner, request.method, route, response.status_code, request_id)
        except Exception:
            logger.error("audit_write_failed request_id=%s", request_id)
    logger.info("request_complete request_id=%s method=%s route=%s status=%s duration_ms=%s",
                request_id, request.method, route, response.status_code,
                round(elapsed_ms, 2))
    return response


def csv_safe(value: object) -> str:
    text = str(value if value is not None else "")
    if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text

def current_owner(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in to use the workspace.")
    owner = store.session_owner(authorization.removeprefix("Bearer ").strip())
    if not owner:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Sign in again.")
    return owner


def require_custom_text_enabled() -> None:
    if SYNTHETIC_ONLY:
        raise HTTPException(status_code=403, detail="This public service accepts only the bundled synthetic examples; custom health text is disabled.")


def limit_public_auth_attempts() -> None:
    if not SYNTHETIC_ONLY:
        return
    now = time.monotonic()
    with PUBLIC_AUTH_LOCK:
        while PUBLIC_AUTH_ATTEMPTS and now - PUBLIC_AUTH_ATTEMPTS[0] >= 60:
            PUBLIC_AUTH_ATTEMPTS.popleft()
        if len(PUBLIC_AUTH_ATTEMPTS) >= 20:
            raise HTTPException(status_code=429, detail="The public service has reached its sign-in limit. Wait one minute and try again.")
        PUBLIC_AUTH_ATTEMPTS.append(now)


class BillLine(BaseModel):
    description: str = Field(min_length=1, max_length=180)
    amount: Decimal = Field(ge=0, le=9999999999, max_digits=12, decimal_places=2)
    category: str = Field(min_length=1, max_length=60)
    review_required: bool = False
    review_reason: str | None = Field(default=None, max_length=500)
    confidence: float = Field(ge=0, le=1, default=0.7)


class BillReview(BaseModel):
    source_label: str
    items: list[BillLine]
    total: Decimal
    possible_duplicates: list[str] = Field(default_factory=list)
    disclaimer: str = "Check every item against the original bill. A repeated item is a review prompt, not proof of error."


class BillTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class PolicyClause(BaseModel):
    clause_id: str
    title: str
    text: str
    page: int


class PolicyQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    clauses: list[PolicyClause] = Field(min_length=1, max_length=100)


class PolicyAnswer(BaseModel):
    answer: str
    citations: list[PolicyClause]
    needs_human_review: bool
    disclaimer: str = "This is a document explanation, not a coverage decision. Confirm with your insurer or a qualified human."


class FeedbackRequest(BaseModel):
    analysis_id: str | None = None
    rating: str = Field(pattern="^(helpful|needs-change)$")
    note: str = Field(default="", max_length=2000)


class ChecklistRequest(BaseModel):
    bill_text: str = Field(min_length=1, max_length=20000)
    policy_text: str = Field(default="", max_length=100000)


class ChecklistItem(BaseModel):
    label: str
    status: str
    reason: str


class ReviewUpdate(BaseModel):
    items: list[BillLine] = Field(min_length=1, max_length=500)


class AuthRequest(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern="^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=10, max_length=200)


def parse_bill_text(text: str, source_label: str = "Pasted text (not OCR)") -> BillReview:
    """Parse synthetic or user-provided rows formatted `description | amount`."""
    items: list[BillLine] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or "|" not in line:
            continue
        description, raw_amount = (part.strip() for part in line.rsplit("|", 1))
        if re.search(r"\b(sub\s*total|grand\s*total|total|balance\s*due)\b", description, re.IGNORECASE):
            continue
        raw_amount = raw_amount.replace(",", "").replace("₹", "").strip()
        try:
            amount = Decimal(raw_amount)
            if not amount.is_finite() or amount < 0 or amount > 9999999999:
                continue
            amount = amount.quantize(Decimal("0.01"))
        except InvalidOperation:
            continue
        if description and len(description) <= 180 and len(items) < 500:
            category = category_for(description)
            unknown = category == "Other"
            items.append(BillLine(description=description, amount=amount, category=category,
                                  review_required=unknown,
                                  review_reason="Category is unclear; confirm it manually." if unknown else None,
                                  confidence=0.55 if unknown else 0.9))
    if not items:
        raise HTTPException(status_code=422, detail="No readable `description | amount` rows found.")

    seen: set[tuple[str, Decimal]] = set()
    duplicates: list[str] = []
    for item in items:
        key = (re.sub(r"\s+", " ", item.description.casefold()), item.amount)
        if key in seen:
            item.review_required = True
            item.review_reason = "Same description and amount appeared earlier; verify against source."
            duplicates.append(item.description)
        seen.add(key)
    return BillReview(source_label=source_label, items=items,
                      total=sum((item.amount for item in items), Decimal("0.00")),
                      possible_duplicates=duplicates)


def retrieve_policy(question: str, clauses: list[PolicyClause]) -> PolicyAnswer:
    """Small transparent keyword retriever. It does not determine coverage."""
    stopwords = {"the", "and", "for", "does", "what", "about", "with", "that", "this", "from", "are", "can", "you"}
    words = {w for w in re.findall(r"[a-z0-9]+", question.casefold()) if len(w) > 2 and w not in stopwords}
    scored = []
    for clause in clauses:
        content_words = set(re.findall(r"[a-z0-9]+", f"{clause.title} {clause.text}".casefold()))
        score = sum(2 if word in clause.title.casefold() else 1 for word in words if word in content_words)
        if score:
            scored.append((score, clause))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    selected = [clause for _, clause in scored[:3]]
    if not selected:
        return PolicyAnswer(answer="I could not find a matching clause in the supplied text. Please check the full policy or ask the insurer.",
                            citations=[], needs_human_review=True)
    excerpts = " ".join(f"{c.title}: {c.text}" for c in selected)
    return PolicyAnswer(answer=f"The closest policy text says: {excerpts}", citations=selected,
                        needs_human_review=True)


def build_checklist(bill_text: str, policy_text: str = "") -> list[ChecklistItem]:
    text = bill_text.casefold()
    policy = policy_text.casefold()
    checks = [
        ("Itemised hospital bill", any(x in text for x in ("itemised", "itemized", "invoice", "bill")), "A bill-like title or itemised document text was found."),
        ("Discharge summary", "discharge summary" in text, "Check the original hospital discharge packet."),
        ("Prescriptions", "prescription" in text or "prescribed" in text, "Check the treating clinician's documents."),
        ("Investigation reports", any(x in text for x in ("test report", "investigation report", "lab report")), "Check reports for tests billed."),
        ("Payment receipts", any(x in text for x in ("receipt", "paid", "payment")), "Check receipts for amounts paid."),
        ("Claim form", "claim form" in text or "claim form" in policy, "Use the form required by the insurer or TPA."),
        ("Policy schedule", "schedule" in policy, "Confirm limits and member details against the schedule."),
    ]
    return [ChecklistItem(label=label, status="mentioned" if found else "check", reason=("Mentioned in supplied text; verify the actual document." if found else reason))
            for label, found, reason in checks]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "sehatsaathi-api"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    """Dependency-free Prometheus metrics; values are scoped to this process."""
    with METRIC_LOCK:
        requests = REQUEST_METRICS["requests"]
        errors = REQUEST_METRICS["server_errors"]
        total = REQUEST_METRICS["duration_ms_total"]
        maximum = REQUEST_METRICS["duration_ms_max"]
    average = total / requests if requests else 0.0
    return ("# HELP sehatsaathi_http_requests_total Completed HTTP requests.\n"
            "# TYPE sehatsaathi_http_requests_total counter\n"
            f"sehatsaathi_http_requests_total {requests}\n"
            "# HELP sehatsaathi_http_server_errors_total HTTP responses with a 5xx status.\n"
            "# TYPE sehatsaathi_http_server_errors_total counter\n"
            f"sehatsaathi_http_server_errors_total {errors}\n"
            "# HELP sehatsaathi_http_request_duration_ms_avg Average request duration in milliseconds.\n"
            "# TYPE sehatsaathi_http_request_duration_ms_avg gauge\n"
            f"sehatsaathi_http_request_duration_ms_avg {average:.3f}\n"
            "# HELP sehatsaathi_http_request_duration_ms_max Maximum request duration since process start.\n"
            "# TYPE sehatsaathi_http_request_duration_ms_max gauge\n"
            f"sehatsaathi_http_request_duration_ms_max {maximum:.3f}\n")


@app.get("/health/ready")
def readiness() -> dict[str, str]:
    try:
        with store.connect() as db:
            db.execute("SELECT 1").fetchone()
        return {"status": "ready", "database": "reachable"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable.") from exc


@app.post("/api/auth/register")
def register(request: AuthRequest):
    limit_public_auth_attempts()
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac("sha256", request.password.encode(), salt, 310000).hex()
    if not store.add_user(request.username, password_hash, salt.hex()):
        raise HTTPException(status_code=409, detail="That username is already in use.")
    token = secrets.token_urlsafe(32)
    expiry = store.create_session(request.username, token)
    return {"access_token": token, "token_type": "bearer", "expires_at": expiry, "username": request.username}


@app.post("/api/auth/login")
def login(request: AuthRequest):
    limit_public_auth_attempts()
    now = time.monotonic()
    failures = [stamp for stamp in LOGIN_FAILURES.get(request.username, []) if now - stamp < LOGIN_FAILURE_WINDOW_SECONDS]
    if len(failures) >= 5:
        raise HTTPException(status_code=429, detail="Too many failed attempts. Wait five minutes before trying again.")
    user = store.get_user(request.username)
    salt = bytes.fromhex(user["salt"]) if user else DUMMY_SALT
    expected_hash = user["password_hash"] if user else DUMMY_PASSWORD_HASH
    actual = hashlib.pbkdf2_hmac("sha256", request.password.encode(), salt, 310000).hex()
    if not user or not hmac.compare_digest(actual, expected_hash):
        LOGIN_FAILURES[request.username] = failures + [now]
        for key, stamps in list(LOGIN_FAILURES.items()):
            if not any(now - stamp < LOGIN_FAILURE_WINDOW_SECONDS for stamp in stamps):
                LOGIN_FAILURES.pop(key, None)
        if len(LOGIN_FAILURES) > MAX_LOGIN_TRACKED_USERNAMES:
            for key in list(LOGIN_FAILURES)[:len(LOGIN_FAILURES) - MAX_LOGIN_TRACKED_USERNAMES]:
                LOGIN_FAILURES.pop(key, None)
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    LOGIN_FAILURES.pop(request.username, None)
    token = secrets.token_urlsafe(32)
    expiry = store.create_session(request.username, token)
    return {"access_token": token, "token_type": "bearer", "expires_at": expiry, "username": request.username}


@app.post("/api/auth/logout")
def logout(owner: str = Depends(current_owner), authorization: str = Header(...)):
    store.delete_session(authorization.removeprefix("Bearer ").strip())
    return {"logged_out": True}


@app.delete("/api/account")
def delete_account(owner: str = Depends(current_owner)):
    store.delete_account(owner)
    return {"deleted": True}


def extract_text(filename: str, content: bytes) -> str:
    suffix = filename.casefold().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix in {"txt", "md", "csv"}:
        return "[PAGE 1]\n" + content.decode("utf-8-sig", errors="replace")
    if suffix == "pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            if len(reader.pages) > 30:
                raise HTTPException(status_code=413, detail="PDFs are limited to 30 pages.")
            return "\n\n".join(f"[PAGE {index + 1}]\n{page.extract_text() or ''}" for index, page in enumerate(reader.pages))
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=422, detail="Could not read this PDF.") from exc
    raise HTTPException(status_code=415, detail="Supported files: text, Markdown, CSV, and text-based PDF. Scanned-image OCR is not available yet.")


@app.post("/api/documents/upload")
async def upload_document(kind: str = Form(...), file: UploadFile = File(...), owner: str = Depends(current_owner)):
    require_custom_text_enabled()
    if kind not in {"bill", "policy"}:
        raise HTTPException(status_code=422, detail="kind must be bill or policy")
    content = await file.read(8 * 1024 * 1024 + 1)
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum upload size is 8 MB.")
    text = extract_text(file.filename or "upload.txt", content).strip()
    if not text:
        raise HTTPException(status_code=422, detail="No selectable text was found in the document.")
    raw_filename = (file.filename or f"{kind}.txt").replace("\\", "/")
    title = Path(raw_filename).name.replace("\x00", "")[:160] or f"{kind}.txt"
    from app.workspace import require_mode
    try:
        require_mode(owner, "custom")
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    doc_id = store.save_document(owner, kind, title, text[:100000])
    return {"id": doc_id, "kind": kind, "title": title, "characters_extracted": len(text),
            "source_label": "Uploaded text; review against original. No OCR was performed."}


@app.post("/api/demo/sample-workspace")
def load_sample_workspace(owner: str = Depends(current_owner)):
    """Create an idempotent, synthetic-only starter workspace."""
    samples_dir = Path(__file__).resolve().parent.parent / "data" / "synthetic"
    from app.workspace import require_mode
    try:
        require_mode(owner, "sample")
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    samples = (("policy", "sample_policy.txt"), ("bill", "sample_bill.txt"))
    existing = {(doc["kind"], doc["title"]): doc for doc in store.list_documents(owner)}
    documents = []
    for kind, filename in samples:
        key = (kind, filename)
        doc = existing.get(key)
        if not doc:
            content = (samples_dir / filename).read_text(encoding="utf-8")
            doc_id = store.save_document(owner, kind, filename, "[PAGE 1]\n" + content[:100000])
            doc = {"id": doc_id, "kind": kind, "title": filename}
        documents.append(doc)
    return {"loaded": True, "synthetic_only": True, "documents": documents}


@app.get("/api/documents")
def documents(kind: str | None = None, owner: str = Depends(current_owner)):
    return store.list_documents(owner, kind)


@app.get("/api/documents/{doc_id}/preview")
def document_preview(doc_id: str, owner: str = Depends(current_owner)):
    doc = store.get_document(owner, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"id": doc["id"], "kind": doc["kind"], "title": doc["title"],
            "text": doc["content"][:12000], "truncated": len(doc["content"]) > 12000,
            "source_label": "Extracted text preview; verify against the original document."}


@app.get("/api/summary")
def workspace_summary(owner: str = Depends(current_owner)):
    docs = store.list_documents(owner)
    analyses = store.list_analyses(owner)
    feedback_rows = store.list_feedback(owner)
    return {"documents": len(docs), "bills": sum(d["kind"] == "bill" for d in docs),
            "policies": sum(d["kind"] == "policy" for d in docs), "analyses": len(analyses),
            "feedback": len(feedback_rows), "recent_analyses": analyses[:5]}


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str, owner: str = Depends(current_owner)):
    with store.connect() as db:
        exists = db.execute("SELECT 1 FROM documents WHERE id=? AND owner=?", (doc_id, owner)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Document not found.")
        from app.assistant import purge_references
        purge_references(db, owner, doc_id)
        analysis_ids = [row["id"] for row in db.execute("SELECT id FROM analyses WHERE document_id=? AND owner=?", (doc_id, owner))]
        for analysis_id in analysis_ids:
            db.execute("DELETE FROM feedback WHERE analysis_id=? AND owner=?", (analysis_id, owner))
        db.execute("DELETE FROM analyses WHERE document_id=? AND owner=?", (doc_id, owner))
        db.execute("DELETE FROM documents WHERE id=? AND owner=?", (doc_id, owner))
    return {"deleted": True}


@app.post("/api/documents/{doc_id}/analyze")
def analyze_document(doc_id: str, owner: str = Depends(current_owner)):
    doc = store.get_document(owner, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc["kind"] != "bill":
        raise HTTPException(status_code=422, detail="Only bill documents can be analyzed here.")
    from app.jobs import get_job
    job = get_job(owner, doc_id)
    if job and job["status"] != "ready":
        raise HTTPException(409, "Document processing is not ready.")
    text = doc["content"]
    if job:
        text = "\n".join(f"{line['description']} | {line['amount']}" for line in job["facts"].get("lines", []))
    review = parse_bill_text(text, source_label=f"{doc['title']} (extracted; verify original)")
    result = review.model_dump(mode="json")
    from app.bill_checks import checks
    result["quality_checks"] = checks(owner, doc_id, result["items"])
    result["policy_matches"] = []
    policies = store.list_documents(owner, "policy")
    policy_texts = []
    for policy in policies:
        full = store.get_document(owner, policy["id"])
        policy_texts.append(full["content"])
        clauses = []
        pages = re.findall(r"\[PAGE (\d+)\]\s*(.*?)(?=\[PAGE \d+\]|\Z)", full["content"], flags=re.DOTALL)
        if not pages:
            pages = [("1", full["content"])]
        for page_number, page_text in pages:
            for i, paragraph in enumerate(re.split(r"\n\s*\n|(?<=[.!?])\s+", page_text)):
                if paragraph.strip():
                    clauses.append(PolicyClause(clause_id=f"{policy['id'][:8]}-{page_number}-{i+1}", title=paragraph.strip()[:70], text=paragraph.strip(), page=int(page_number)))
        for item in review.items:
            answer = retrieve_policy(item.description, clauses) if clauses else None
            if answer and answer.citations:
                result["policy_matches"].append({"bill_item": item.description, "answer": answer.answer,
                                                  "citations": [c.model_dump() for c in answer.citations], "needs_human_review": True})
    result["claim_checklist"] = [item.model_dump() for item in build_checklist(doc["content"], "\n".join(policy_texts))]
    result["analysis_id"] = store.save_analysis(owner, doc_id, result)
    return result


@app.get("/api/analyses")
def analyses(owner: str = Depends(current_owner)):
    return store.list_analyses(owner)


@app.put("/api/analyses/{analysis_id}/review")
def save_review(analysis_id: str, request: ReviewUpdate, owner: str = Depends(current_owner)):
    if SYNTHETIC_ONLY:
        sample_path = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "sample_bill.txt"
        sample_items = parse_bill_text(sample_path.read_text(encoding="utf-8")).items
        allowed_categories = {item.description: item.category for item in sample_items}
        allowed_reasons = {item.review_reason for item in sample_items}
        if any(item.description not in allowed_categories
               or item.category != allowed_categories.get(item.description)
               or item.review_reason not in allowed_reasons for item in request.items):
            raise HTTPException(status_code=403, detail="The hosted service only saves edits to bundled synthetic sample rows.")
    history = store.list_analyses(owner)
    analysis = next((a for a in history if a["id"] == analysis_id), None)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    result = analysis["result"]
    result["items"] = [item.model_dump(mode="json") for item in request.items]
    result["total"] = str(sum((item.amount for item in request.items), Decimal("0.00")))
    result["reviewed_by_user"] = True
    from app.bill_checks import checks
    if analysis["document_id"]:
        result["quality_checks"] = checks(owner, analysis["document_id"], result["items"])
    if not store.update_analysis(owner, analysis_id, result):
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return {"saved": True, "analysis_id": analysis_id, "total": result["total"]}


@app.get("/api/analyses/{analysis_id}/report.pdf")
def analysis_report(analysis_id: str, owner: str = Depends(current_owner)):
    analysis = next((a for a in store.list_analyses(owner) if a["id"] == analysis_id), None)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 48
    pdf.setTitle("SehatSathi review summary")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(42, y, "SehatSathi review summary")
    y -= 28
    pdf.setFont("Helvetica", 9)
    lines = ["Synthetic/local document assistant output. Verify every detail against originals.",
             f"Source: {analysis['result'].get('source_label', 'Bill')}",
             f"Reviewed total (INR): {analysis['result'].get('total', 'unknown')}", "", "Bill line items:"]
    for item in analysis["result"].get("items", []):
        lines.append(f"- {item.get('description', '')}: INR {item.get('amount', '')} [{item.get('category', '')}]")
    lines.extend(["", "Claim readiness:"])
    for item in analysis["result"].get("claim_checklist", []):
        lines.append(f"- [{item.get('status', 'check')}] {item.get('label', '')}: {item.get('reason', '')}")
    lines.extend(["", "Potential policy references (review required):"])
    for match in analysis["result"].get("policy_matches", []):
        lines.append(f"- {match.get('bill_item', '')}: {match.get('answer', '')}")
        for citation in match.get("citations", []):
            lines.append(f"  Source page {citation.get('page', '?')}: {citation.get('title', '')}")
    for line in lines:
        for wrapped in [line[i:i+105] for i in range(0, max(1, len(line)), 105)]:
            if y < 48:
                pdf.showPage(); pdf.setFont("Helvetica", 9); y = height - 48
            pdf.drawString(42, y, wrapped)
            y -= 13
    pdf.save()
    return Response(buffer.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=sehatsaathi-review-summary.pdf"})


@app.get("/api/analyses/{analysis_id}/report.csv")
def analysis_csv(analysis_id: str, owner: str = Depends(current_owner)):
    analysis = next((a for a in store.list_analyses(owner) if a["id"] == analysis_id), None)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["record_type", "description", "amount_inr", "category", "confidence", "status", "source"])
    result = analysis["result"]
    for item in result.get("items", []):
        writer.writerow(["bill_item", csv_safe(item.get("description")), item.get("amount"), csv_safe(item.get("category")), item.get("confidence"),
                         "review" if item.get("review_required") else "user_check", csv_safe(result.get("source_label"))])
    for item in result.get("claim_checklist", []):
        writer.writerow(["claim_checklist", csv_safe(item.get("label")), "", "", "", csv_safe(item.get("status")), csv_safe(item.get("reason"))])
    for match in result.get("policy_matches", []):
        for citation in match.get("citations", []):
            writer.writerow(["policy_reference", csv_safe(match.get("bill_item")), "", "", "", "human_review",
                             csv_safe(f"{citation.get('title')} page {citation.get('page')}")])
    return Response(output.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=sehatsaathi-case-export.csv"})


@app.post("/api/feedback")
def feedback(request: FeedbackRequest, owner: str = Depends(current_owner)):
    if SYNTHETIC_ONLY and request.note.strip():
        raise HTTPException(status_code=403, detail="Free-text feedback is disabled on the synthetic-only public service.")
    if request.analysis_id and not any(a["id"] == request.analysis_id for a in store.list_analyses(owner)):
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return {"id": store.save_feedback(owner, request.analysis_id, request.rating, request.note)}


@app.get("/api/feedback")
def feedback_history(owner: str = Depends(current_owner)):
    rows = store.list_feedback(owner)
    return {"count": len(rows), "helpful": sum(r["rating"] == "helpful" for r in rows),
            "needs_change": sum(r["rating"] == "needs-change" for r in rows), "entries": rows}


@app.post("/api/bills/parse-text", response_model=BillReview)
def parse_text_bill(request: BillTextRequest, owner: str = Depends(current_owner)) -> BillReview:
    require_custom_text_enabled()
    return parse_bill_text(request.text)


@app.post("/api/policies/retrieve", response_model=PolicyAnswer)
def policy_retrieve(request: PolicyQuestion, owner: str = Depends(current_owner)) -> PolicyAnswer:
    require_custom_text_enabled()
    return retrieve_policy(request.question, request.clauses)


@app.post("/api/claims/checklist", response_model=list[ChecklistItem])
def claim_checklist(request: ChecklistRequest, owner: str = Depends(current_owner)) -> list[ChecklistItem]:
    require_custom_text_enabled()
    return build_checklist(request.bill_text, request.policy_text)


@app.post("/api/bills/export.csv")
def bill_export(request: BillTextRequest, owner: str = Depends(current_owner)) -> dict[str, str]:
    require_custom_text_enabled()
    review = parse_bill_text(request.text)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["description", "amount_inr", "category", "confidence", "review_required", "review_reason"])
    for item in review.items:
        writer.writerow([csv_safe(item.description), str(item.amount), csv_safe(item.category), item.confidence, item.review_required, csv_safe(item.review_reason)])
    return {"filename": "sehatsaathi_review.csv", "content": output.getvalue()}


from app.product_api import make_router
from app.processing_api import make_router as processing_router
from app.assistant_api import make_router as assistant_router
from app.comparison_api import make_router as comparison_router
from app.accounts_api import make_router as accounts_router

app.include_router(make_router(current_owner, SYNTHETIC_ONLY))
app.include_router(processing_router(current_owner, SYNTHETIC_ONLY))
app.include_router(assistant_router(current_owner, SYNTHETIC_ONLY))
app.include_router(comparison_router(current_owner, SYNTHETIC_ONLY))
app.include_router(accounts_router(current_owner, SYNTHETIC_ONLY))
