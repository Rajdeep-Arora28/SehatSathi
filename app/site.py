"""Public web application. Personal documents never cross this HTTP boundary."""
import mimetypes
import os
import secrets
import threading
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.concurrency import run_in_threadpool

from app import api, assistant, audit, product, store
from app.accounts_api import make_router as account_routes
from app.assistant_api import make_router as assistant_routes
from app.comparison_api import make_router as comparison_routes
from app.product_api import make_router as product_routes
from app.workspace import SAMPLES

DIST = Path(__file__).resolve().parents[1] / "web" / "dist"
SECURE = os.getenv("SEHATSAATHI_REQUIRE_POSTGRES", "").lower() in {"true", "1", "yes"} or os.getenv("RENDER") == "true"
COOKIE = "__Host-sehatsathi" if SECURE else "sehatsathi"
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("text/javascript", ".mjs")


def connection_errors():
    # SQLite installations need no native PostgreSQL client.
    if store.DATABASE_URL:
        from psycopg import OperationalError
        return (OperationalError, ConnectionError)
    return (ConnectionError,)


def initialize_accounts(app):
    # Never replace a managed database with ephemeral storage. Only transport
    # failures allow the informational homepage to run without accounts.
    with app.state.db_lock:
        if not app.state.retry_at or time.monotonic() < app.state.retry_at:
            return
        try:
            store.init_db()
        except connection_errors():
            app.state.retry_at = time.monotonic() + 60
            api.logger.warning("site_database_unavailable")
        else:
            app.state.retry_at = None


@asynccontextmanager
async def lifespan(app):
    app.state.db_lock = threading.Lock()
    app.state.retry_at = -1
    await run_in_threadpool(initialize_accounts, app)
    yield


site = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
site.add_middleware(GZipMiddleware, minimum_size=1024)
hosts = api.allowed_hosts + [os.getenv("STREAMLIT_BROWSER_SERVER_ADDRESS", "localhost")]
site.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
lock = threading.Lock()
attempts = deque()


def identity(request: Request) -> str:
    if hasattr(request.state, "owner"):
        return request.state.owner
    token = request.cookies.get(COOKIE)
    owner = store.session_owner(token) if token else None
    if not owner:
        raise HTTPException(401, "Sign in again.")
    request.state.owner = owner
    return owner


@site.middleware("http")
async def protect(request, call_next):
    # This app has no CORS opt-in. A custom header also blocks cross-site form posts.
    if request.method not in ("GET", "HEAD") and (
        request.headers.get("X-SehatSathi") != "1" or
        request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
    ):
        return Response(status_code=403)
    if request.headers.get("content-length", "0").isdigit() and int(request.headers.get("content-length", 0)) > 600000:
        return Response(status_code=413)
    path = request.url.path
    reader = path.startswith((
        "/assets/reader-", "/assets/pdf.", "/assets/ocr", "/assets/eng.traineddata.",
        "/assets/wasm/", "/assets/standard_fonts/", "/assets/cmaps/",
    ))
    public = (path.startswith("/assets/") and not reader) or path in ("/", "/_stcore/health", "/health/live")
    if not public and site.state.retry_at and time.monotonic() >= site.state.retry_at:
        await run_in_threadpool(initialize_accounts, site)
    if not public and site.state.retry_at:
        response = Response(status_code=503, headers={"Retry-After": "60"})
    else:
        try:
            if reader:
                await run_in_threadpool(identity, request)
            response = await call_next(request)
        except HTTPException as exc:
            response = Response(status_code=exc.status_code)
        except connection_errors():
            site.state.retry_at = time.monotonic() + 60
            api.logger.warning("site_database_connection_lost")
            response = Response(status_code=503, headers={"Retry-After": "60"})
    if not site.state.retry_at and (request.method in ("POST", "PUT", "DELETE") or "/report." in request.url.path):
        route = getattr(request.scope.get("route"), "path", "")
        if route:
            try:
                await run_in_threadpool(audit.record, getattr(request.state, "owner", None),
                                        request.method, route, response.status_code, str(uuid4()))
            except Exception:
                api.logger.error("site_audit_unavailable")
    response.headers["Cache-Control"] = "public, max-age=3600" if public and path.startswith("/assets/") else "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; "
        "connect-src 'self' blob: data:; worker-src 'self' blob:; img-src 'self' blob: data:; "
        "font-src 'self' blob: data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    return response


@site.get("/_stcore/health")
@site.get("/health/live")
def live():
    if not all((DIST / path).is_file() for path in ("index.html", "assets/main.js", "assets/main.css")):
        raise HTTPException(503, "Web build missing.")
    return {"status": "live", "accounts": "unavailable" if site.state.retry_at else "initialized"}


@site.get("/health/ready")
def ready():
    live()
    return api.readiness()


@site.get("/")
def homepage():
    return FileResponse(DIST / "index.html")


@site.get("/web/example", dependencies=[Depends(identity)])
def sample():
    return {kind: (SAMPLES / f"sample_{kind}.txt").read_text(encoding="utf8") for kind in ("bill", "policy")}


def user_info(owner):
    # Random namespace also prevents a re-registered username opening old browser data.
    with store.connect() as db:
        row = db.execute("SELECT * FROM browser_keys WHERE owner=?", (owner,)).fetchone()
        if not row:
            db.execute("INSERT INTO browser_keys(owner,device_namespace,storage_key) VALUES(?,?,?) "
                       "ON CONFLICT(owner) DO NOTHING", (owner, str(uuid4()), secrets.token_hex(32)))
            row = db.execute("SELECT * FROM browser_keys WHERE owner=?", (owner,)).fetchone()
    return {**dict(row), **product.get_preferences(owner)}


@site.get("/web/session")
def session(request: Request):
    token = request.cookies.get(COOKIE)
    owner = store.session_owner(token) if token else None
    return user_info(owner) if owner else None


@site.post("/web/auth/{action}")
def authenticate(action: str, body: api.AuthRequest, request: Request, response: Response):
    if action not in ("register", "login"):
        raise HTTPException(404)
    with lock:
        now = time.monotonic()
        while attempts and attempts[0] <= now - 60:
            attempts.popleft()
        if len(attempts) >= 20:
            raise HTTPException(429)
        attempts.append(now)
    result = (api.register if action == "register" else api.login)(body)
    request.state.owner = result["username"]
    info = user_info(request.state.owner)
    response.set_cookie(COOKIE, result["access_token"], secure=SECURE, httponly=True, samesite="strict",
                        max_age=43200, path="/")
    return info


@site.post("/web/logout")
def logout(request: Request, response: Response):
    if token := request.cookies.get(COOKIE):
        store.delete_session(token)
    response.delete_cookie(COOKIE, secure=SECURE, httponly=True, samesite="strict", path="/")
    return {"signed_out": True}


@site.delete("/web/account")
def delete(response: Response, owner: str = Depends(identity)):
    result = api.delete_account(owner)
    response.delete_cookie(COOKIE, secure=SECURE, httponly=True, samesite="strict", path="/")
    return result


@site.post("/web/examples")
def create_example(owner: str = Depends(identity)):
    return api.load_sample_workspace(owner)


@site.get("/web/history")
def history(owner: str = Depends(identity)):
    docs = store.list_documents(owner)
    samples = [doc for doc in docs if doc["title"] in ("sample_bill.txt", "sample_policy.txt")]
    for doc in samples:
        doc["text"] = store.get_document(owner, doc["id"])["content"]
    return {"documents": samples, "reviews": store.list_analyses(owner),
            "claims": [product.get_claim(owner, c["id"]) for c in product.list_claims(owner)],
            "chats": assistant.list_conversations(owner)}


@site.post("/web/review/{document_id}")
def check(document_id: str, owner: str = Depends(identity)):
    return api.analyze_document(document_id, owner)


@site.put("/web/review/{analysis_id}")
def save(analysis_id: str, body: api.ReviewUpdate, owner: str = Depends(identity)):
    if not api.SYNTHETIC_ONLY:
        # The browser workspace never sends personal line descriptions to this endpoint.
        allowed = api.parse_bill_text(sample()["bill"]).items
        if any((item.description, item.category, item.review_reason) not in
               {(a.description, a.category, a.review_reason) for a in allowed} for item in body.items):
            raise HTTPException(403)
    return api.save_review(analysis_id, body, owner)


@site.get("/web/review/{analysis_id}/report.pdf")
def pdf(analysis_id: str, owner: str = Depends(identity)):
    return api.analysis_report(analysis_id, owner)


@site.get("/web/review/{analysis_id}/report.csv")
def csv(analysis_id: str, owner: str = Depends(identity)):
    return api.analysis_csv(analysis_id, owner)


@site.delete("/web/examples/{doc_id}")
def remove_sample(doc_id: str, owner: str = Depends(identity)):
    doc = store.get_document(owner, doc_id)
    if not doc or doc["title"] not in ("sample_bill.txt", "sample_policy.txt"):
        raise HTTPException(404)
    return api.delete_document(doc_id, owner)


for make_router in (account_routes, product_routes, comparison_routes, assistant_routes):
    site.include_router(make_router(identity, True), dependencies=[Depends(identity)])

site.mount("/assets", StaticFiles(directory=DIST / "assets", check_dir=False))
