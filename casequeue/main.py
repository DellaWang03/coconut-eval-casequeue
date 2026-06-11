from datetime import date
from itertools import count
from typing import Literal

from fastapi import FastAPI, HTTPException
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
