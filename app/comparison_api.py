from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import comparison


class Compare(BaseModel):
    bill_id: str
    policy_id: str


class Estimate(Compare):
    eligible_indices: list[int] = Field(min_length=1, max_length=500)
    deductible: Decimal = Field(ge=0, le=9999999999, max_digits=12, decimal_places=2)
    remaining_limit: Decimal = Field(ge=0, le=9999999999, max_digits=12, decimal_places=2)
    confirm_assumptions: Literal[True]


def make_router(current_owner, synthetic_only):
    router = APIRouter(prefix="/api/comparison")

    @router.post("")
    def compare(request: Compare, owner: str = Depends(current_owner)):
        try:
            return comparison.compare(owner, request.bill_id, request.policy_id)
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @router.post("/estimate")
    def estimate(request: Estimate, owner: str = Depends(current_owner)):
        if synthetic_only:
            raise HTTPException(403, "Custom estimates are disabled on the public service.")
        try:
            return comparison.estimate(owner, request.bill_id, request.policy_id, request.eligible_indices,
                                       request.deductible, request.remaining_limit)
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    return router
