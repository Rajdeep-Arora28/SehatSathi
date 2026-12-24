"""Private document upload, processing status and extraction review."""
from decimal import Decimal
from pathlib import PurePosixPath
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app import jobs, store
from app.document_processing import FIELD_LABELS, MAX_BYTES, media_type


class ExtractedLine(BaseModel):
    description: str = Field(min_length=1, max_length=150)
    amount: Decimal = Field(ge=0, le=9999999999, max_digits=12, decimal_places=2)


class ExtractionReview(BaseModel):
    fields: dict[str, str | None] = Field(default_factory=dict, max_length=40)
    lines: list[ExtractedLine] = Field(default_factory=list, max_length=500)


def make_router(current_owner, synthetic_only):
    router = APIRouter(prefix="/api/processing")

    @router.get("")
    def jobs_list(owner: str = Depends(current_owner)):
        with store.connect() as db:
            rows = db.execute("SELECT j.document_id,j.status,j.error_code FROM document_jobs j "
                              "JOIN documents d ON d.id=j.document_id WHERE d.owner=?", (owner,)).fetchall()
        return [dict(row) for row in rows]

    @router.post("/upload", status_code=202)
    async def upload(kind: str = Form(...), file: UploadFile = File(...), owner: str = Depends(current_owner)):
        if synthetic_only:
            raise HTTPException(403, "Uploads are disabled on the public service.")
        if kind not in FIELD_LABELS:
            raise HTTPException(422, "Kind must be bill or policy.")
        title = PurePosixPath((file.filename or "").replace("\\", "/")).name.replace("\x00", "")[:160]
        content = await file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "Maximum upload size is 8 MB.")
        try:
            mime = media_type(title, content)
        except ValueError as exc:
            raise HTTPException(415, "Upload a valid PDF, JPG or PNG file.") from exc
        from app.workspace import require_mode
        try:
            require_mode(owner, "custom")
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        try:
            doc_id = jobs.enqueue(owner, kind, title, mime, content)
        except jobs.DuplicateUpload:
            raise HTTPException(409, "This file is already in your workspace.") from None
        return {"document_id": doc_id, "status": "queued", "title": title}

    @router.get("/{doc_id}")
    def status(doc_id: str, owner: str = Depends(current_owner)):
        job = jobs.get_job(owner, doc_id)
        if not job:
            raise HTTPException(404, "Processing job not found.")
        return job

    @router.post("/{doc_id}/retry", status_code=202)
    def retry(doc_id: str, owner: str = Depends(current_owner)):
        if not jobs.get_job(owner, doc_id):
            raise HTTPException(404, "Processing job not found.")
        if not jobs.retry(owner, doc_id):
            raise HTTPException(409, "Only failed jobs can be retried.")
        return {"status": "queued"}

    @router.put("/{doc_id}/review")
    def review(doc_id: str, request: ExtractionReview, owner: str = Depends(current_owner)):
        if synthetic_only:
            raise HTTPException(403, "Custom extraction edits are disabled on the public service.")
        doc = store.get_document(owner, doc_id)
        if not doc or not jobs.get_job(owner, doc_id):
            raise HTTPException(404, "Processing job not found.")
        if not set(request.fields) <= set(FIELD_LABELS[doc["kind"]]):
            raise HTTPException(422, "Unknown field.")
        if any(value is not None and len(value) > 180 for value in request.fields.values()):
            raise HTTPException(422, "Field values are limited to 180 characters.")
        if doc["kind"] == "policy" and request.lines:
            raise HTTPException(422, "Policy documents do not have bill lines.")
        lines = [line.model_dump(mode="json") for line in request.lines]
        if not jobs.save_facts(owner, doc_id, request.fields, lines):
            raise HTTPException(409, "Extraction is not ready.")
        return jobs.get_job(owner, doc_id)

    @router.get("/{doc_id}/original")
    def original(doc_id: str, owner: str = Depends(current_owner)):
        asset = jobs.asset(owner, doc_id)
        if not asset:
            raise HTTPException(404, "Original file not found.")
        return Response(bytes(asset["content_bytes"]), media_type=asset["media_type"],
                        headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(asset["title"], safe="")})

    return router
