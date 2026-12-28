from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from shopping_assistant.db.customers import find_customer

# This route is temporary and unauthenticated. Phase 2 will remove it.

router = APIRouter(prefix="/customers", tags=["customers"])


class LookupRequest(BaseModel):
    name: str


class LookupResponse(BaseModel):
    customer_id: int
    customer_name: str


@router.post("/lookup", response_model=LookupResponse)
def lookup(body: LookupRequest):
    matches = find_customer(body.name) if body.name.strip() else []
    if not matches:
        raise HTTPException(status_code=404, detail="customer not found")
    if len(matches) > 1:
        raise HTTPException(status_code=409, detail="more than one customer with that name")
    customer_id, customer_name, _email = matches[0]
    return LookupResponse(customer_id=customer_id, customer_name=customer_name)
