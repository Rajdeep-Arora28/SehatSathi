"""Local document extraction and conservative, source-linked field detection."""
from __future__ import annotations

import io
import re
from decimal import Decimal, InvalidOperation

MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 30
MAX_PIXELS = 25_000_000
FIELD_LABELS = {
    "bill": {
        "patient_name": ("patient name", "patient"), "hospital_name": ("hospital name", "hospital"),
        "hospital_address": ("hospital address",), "bill_number": ("bill number", "invoice number", "bill no"),
        "invoice_date": ("invoice date", "bill date"), "admission_date": ("admission date",),
        "discharge_date": ("discharge date",), "doctor_name": ("doctor name", "consultant"),
        "department": ("department",), "treatment_category": ("treatment category",),
        "subtotal": ("subtotal", "sub total"), "tax": ("tax", "gst"), "discount": ("discount",),
        "total": ("grand total", "total bill amount", "total amount", "net payable"),
        "amount_paid": ("amount paid",), "outstanding": ("outstanding amount", "balance due"),
        "patient_paid": ("patient paid", "patient payment"), "insurer_paid": ("insurer paid", "insurance payment"),
    },
    "policy": {
        "insurer": ("insurer name", "insurance company", "insurer"), "policy_name": ("policy name", "plan name"),
        "policy_number": ("policy number", "policy no"), "policyholder": ("policyholder", "policy holder"),
        "insured_members": ("insured members",), "sum_insured": ("sum insured",),
        "start_date": ("policy start date", "start date"), "expiry_date": ("policy expiry date", "expiry date"),
        "premium": ("premium",), "room_limit": ("room rent limit", "room limit"),
        "icu_limit": ("icu limit",), "copayment": ("co-payment", "copayment", "co pay"),
        "deductible": ("deductible",), "waiting_period": ("waiting period",),
        "pre_existing": ("pre-existing disease",), "exclusions": ("exclusions",),
        "sublimits": ("sub-limits", "sublimits"), "restoration": ("restoration benefit",),
        "no_claim_bonus": ("no claim bonus",), "network_hospitals": ("network hospitals",),
        "claim_procedure": ("claim procedure",), "required_documents": ("required documents",),
    },
}
TOTAL_WORDS = re.compile(r"\b(sub\s*total|grand\s*total|total|balance\s*due|amount\s*paid|tax|gst|discount|outstanding|net\s*payable)\b", re.I)


def media_type(filename: str, content: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    signatures = {"pdf": (b"%PDF-", "application/pdf"), "png": (b"\x89PNG\r\n\x1a\n", "image/png"),
                  "jpg": (b"\xff\xd8\xff", "image/jpeg"), "jpeg": (b"\xff\xd8\xff", "image/jpeg")}
    if ext not in signatures or not content.startswith(signatures[ext][0]):
        raise ValueError("unsupported_file")
    if not content or len(content) > MAX_BYTES:
        raise ValueError("file_size")
    return signatures[ext][1]


def extract_pages(content: bytes, mime: str) -> list[dict]:
    """Run in the isolated worker process. OCR models run on the local CPU."""
    pages = []
    engine = None

    def ocr(image):
        nonlocal engine
        from PIL import ImageOps
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("image_dimensions")
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        gray = ImageOps.grayscale(image)
        if gray.getextrema()[1] - gray.getextrema()[0] < 150:
            image = ImageOps.autocontrast(gray)
        if engine is None:
            from rapidocr import RapidOCR
            engine = RapidOCR()
        import numpy as np
        result = engine(np.asarray(image))
        return "\n".join(result.txts or []), min(result.scores or [0.0])

    if mime == "application/pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content), strict=False)
        if reader.is_encrypted or len(reader.pages) > MAX_PAGES:
            raise ValueError("unsupported_pdf")
        rendered = None
        for index, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            score = None
            if len(re.findall(r"\w", text)) < 20:
                import pypdfium2 as pdfium
                if rendered is None:
                    rendered = pdfium.PdfDocument(content)
                pdf_page = rendered[index]
                width, height = pdf_page.get_size()
                scale = min(2.0, (MAX_PIXELS / max(width * height, 1)) ** 0.5)
                image = pdf_page.render(scale=scale).to_pil()
                text, score = ocr(image)
                pdf_page.close()
            pages.append({"page": index + 1, "text": text[:100000], "ocr_min_score": score})
        if rendered is not None:
            rendered.close()
    else:
        from PIL import Image
        with Image.open(io.BytesIO(content)) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("image_dimensions")
            text, score = ocr(image)
            pages.append({"page": 1, "text": text[:100000], "ocr_min_score": score})
    if not any(p["text"].strip() for p in pages):
        raise ValueError("no_text")
    return pages


def structured(pages: list[dict], kind: str) -> dict:
    """Extract only explicitly labelled values; absent fields remain unknown."""
    fields = {key: None for key in FIELD_LABELS[kind]}
    lines = []
    for page in pages:
        for raw in page["text"].splitlines():
            line = raw.strip()
            if not line:
                continue
            for key, labels in FIELD_LABELS[kind].items():
                if fields[key] is not None:
                    continue
                for label in labels:
                    match = re.match(r"^" + re.escape(label) + r"\s*[:#]\s*(.{1,180})$", line, re.I)
                    if match:
                        fields[key] = {"value": match.group(1).strip(), "page": page["page"],
                                       "source": line[:220], "verified": False}
                        break
            if kind != "bill" or TOTAL_WORDS.search(line):
                continue
            match = re.match(r"^(.{2,150}?)\s*(?:\||\s{2,}|₹|INR\s*)\s*₹?\s*([\d,]+(?:\.\d{1,2})?)\s*$", line, re.I)
            if match:
                try:
                    amount = Decimal(match.group(2).replace(",", ""))
                except InvalidOperation:
                    continue
                if amount <= Decimal("9999999999") and len(lines) < 500:
                    lines.append({"description": match.group(1).strip(), "amount": str(amount),
                                  "page": page["page"], "source": line[:220], "verified": False})
    return {"fields": fields, "lines": lines, "pages": [
        {"page": p["page"], "ocr_min_score": p["ocr_min_score"]} for p in pages]}


def page_text(pages: list[dict]) -> str:
    return "\n\n".join(f"[PAGE {p['page']}]\n{p['text']}" for p in pages)[:100000]
