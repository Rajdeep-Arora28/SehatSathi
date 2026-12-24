"""Owner-scoped claim preparation, preferences and reporting endpoints."""
import csv
import io
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app import product

ClaimType = Literal["cashless", "reimbursement"]
ClaimStatus = Literal["draft", "preparing", "submitted", "completed", "closed"]
Language = Literal["English", "Hindi"]


class ClaimCreate(BaseModel):
    claim_type: ClaimType
    bill_id: str | None = None
    policy_id: str | None = None


class ItemUpdate(BaseModel):
    id: str
    completed: bool


class ClaimUpdate(BaseModel):
    status: ClaimStatus
    notes: str = Field(default="", max_length=2000)
    items: list[ItemUpdate] = Field(default_factory=list, max_length=20)


class Preferences(BaseModel):
    language: Language


def make_router(current_owner, synthetic_only):
    router = APIRouter(prefix="/api")

    def claim_or_404(owner, claim_id):
        claim = product.get_claim(owner, claim_id)
        if not claim:
            raise HTTPException(404, "Claim not found.")
        return claim

    @router.get("/claims")
    def claims(owner: str = Depends(current_owner)):
        return product.list_claims(owner)

    @router.post("/claims", status_code=201)
    def create(request: ClaimCreate, owner: str = Depends(current_owner)):
        try:
            return product.create_claim(owner, request.claim_type, request.bill_id, request.policy_id)
        except ValueError as exc:
            raise HTTPException(404, str(exc)) from exc

    @router.get("/claims/{claim_id}")
    def detail(claim_id: str, owner: str = Depends(current_owner)):
        return claim_or_404(owner, claim_id)

    @router.put("/claims/{claim_id}")
    def update(claim_id: str, request: ClaimUpdate, owner: str = Depends(current_owner)):
        if synthetic_only and request.notes.strip():
            raise HTTPException(403, "Free text notes are disabled on the public service.")
        try:
            saved = product.update_claim(owner, claim_id, request.status, request.notes,
                                         [item.model_dump() for item in request.items])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if not saved:
            raise HTTPException(404, "Claim not found.")
        return claim_or_404(owner, claim_id)

    @router.delete("/claims/{claim_id}")
    def delete(claim_id: str, owner: str = Depends(current_owner)):
        if not product.delete_claim(owner, claim_id):
            raise HTTPException(404, "Claim not found.")
        return {"deleted": True}

    @router.get("/claims/{claim_id}/report.csv")
    def claim_report(claim_id: str, owner: str = Depends(current_owner)):
        claim = claim_or_404(owner, claim_id)
        output = io.StringIO()
        writer = csv.writer(output)
        def safe(value):
            text = str(value)
            return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text
        writer.writerow(["Claim type", claim["claim_type"]])
        writer.writerow(["User reported status", claim["status"]])
        writer.writerow(["Notes", safe(claim["notes"])])
        writer.writerow(["Item", "Completed", "Source"])
        for item in claim["items"]:
            writer.writerow([safe(item["label"]), item["completed"], safe(item["source"])])
        return Response(output.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": "attachment; filename=sehatsathi-claim.csv"})

    @router.get("/analytics")
    def analytics(owner: str = Depends(current_owner)):
        return product.expense_summary(owner)

    @router.get("/preferences")
    def preferences(owner: str = Depends(current_owner)):
        return product.get_preferences(owner)

    @router.put("/preferences")
    def preferences_update(request: Preferences, owner: str = Depends(current_owner)):
        return product.set_preferences(owner, request.language)

    return router
