from fastapi import APIRouter, HTTPException, Query

from shopping_assistant.reviews.service import get_product_rating, get_ratings_for_products

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("")
def ratings(product_ids: str = Query(description="comma-separated ids, e.g. 1,2,3")):
    try:
        ids = [int(x) for x in product_ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(status_code=422, detail="product_ids must be integers") from None
    return get_ratings_for_products(ids)


@router.get("/{product_id}")
def rating(product_id: int):
    return get_product_rating(product_id)
