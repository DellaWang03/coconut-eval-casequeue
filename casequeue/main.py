from collections import defaultdict
from datetime import date
from itertools import count
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field


ClaimStatus = Literal["new", "needs_info", "approved", "rejected"]


class ClaimIn(BaseModel):
    customer_name: str = Field(min_length=1)
    claim_type: str = Field(min_length=1)
    amount: float = Field(gt=0)
    received_on: date


class Claim(ClaimIn):
    id: int
    status: ClaimStatus = "new"
    reviewer: str | None = None
    note: str | None = None


class ReviewUpdate(BaseModel):
    status: ClaimStatus | None = None
    reviewer: str | None = None
    note: str | None = None


class StatusSummary(BaseModel):
    status: str
    count: int
    total_amount: float


app = FastAPI(title="CaseQueue")
_ids = count(3)
_claims: dict[int, Claim] = {
    1: Claim(
        id=1,
        customer_name="Lin Chen",
        claim_type="travel",
        amount=420.0,
        received_on=date(2026, 6, 1),
    ),
    2: Claim(
        id=2,
        customer_name="Maya Patel",
        claim_type="device",
        amount=1299.0,
        received_on=date(2026, 6, 3),
        status="needs_info",
        reviewer="Nora",
        note="Missing purchase receipt.",
    ),
}


@app.get("/claims", response_model=list[Claim])
def list_claims() -> list[Claim]:
    return list(_claims.values())


@app.post("/claims", response_model=Claim, status_code=201)
def create_claim(payload: ClaimIn) -> Claim:
    claim = Claim(id=next(_ids), **payload.model_dump())
    _claims[claim.id] = claim
    return claim


@app.get("/claims/{claim_id}", response_model=Claim)
def get_claim(claim_id: int) -> Claim:
    claim = _claims.get(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


@app.get("/review-queue", response_model=list[Claim])
def review_queue(
    status: ClaimStatus | None = Query(default=None),
    reviewer: str | None = Query(default=None),
    claim_type: str | None = Query(default=None),
) -> list[Claim]:
    results = _claims.values()
    if status is not None:
        results = [c for c in results if c.status == status]
    if reviewer is not None:
        results = [c for c in results if c.reviewer == reviewer]
    if claim_type is not None:
        results = [c for c in results if c.claim_type == claim_type]
    if not isinstance(results, list):
        results = list(results)
    return results


@app.patch("/claims/{claim_id}/review", response_model=Claim)
def review_claim(claim_id: int, payload: ReviewUpdate) -> Claim:
    claim = _claims.get(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")

    new_status = payload.status if payload.status is not None else claim.status

    if new_status in ("approved", "rejected"):
        note_to_check = payload.note if payload.note is not None else claim.note
        if note_to_check is None or note_to_check.strip() == "":
            raise HTTPException(
                status_code=422,
                detail="A non-empty note is required when status is approved or rejected",
            )

    if payload.status is not None:
        claim.status = payload.status
    if payload.reviewer is not None:
        claim.reviewer = payload.reviewer
    if payload.note is not None:
        claim.note = payload.note.strip()

    return claim


@app.get("/summary", response_model=list[StatusSummary])
def summary() -> list[StatusSummary]:
    counts: dict[str, int] = defaultdict(int)
    amounts: dict[str, float] = defaultdict(float)
    for claim in _claims.values():
        counts[claim.status] += 1
        amounts[claim.status] += claim.amount
    return [
        StatusSummary(status=s, count=counts[s], total_amount=amounts[s])
        for s in sorted(counts)
    ]
