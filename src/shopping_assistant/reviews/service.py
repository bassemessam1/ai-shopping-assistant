"""
Reviews service: reads the `reviews` table and returns aggregated rating
information for products.
"""

from sqlalchemy import text

from shopping_assistant.db.session import get_engine


def get_product_rating(product_id: int) -> dict:
    """Return average rating and review count for a single product."""
    with get_engine().begin() as conn:
        row = conn.execute(
            text("SELECT AVG(rating) AS avg, COUNT(*) AS n FROM reviews WHERE product_id = :p"),
            {"p": product_id},
        ).one()

    # AVG over Numeric returns Decimal, or None when the product has no reviews
    avg = round(float(row.avg), 2) if row.avg is not None else 0.0
    return {"product_id": product_id, "average_rating": avg, "review_count": row.n}


def get_ratings_for_products(product_ids: list[int]) -> list[dict]:
    """Return ratings for a list of product IDs."""
    if not product_ids:
        return []

    with get_engine().begin() as conn:
        rows = conn.execute(
            text(
                "SELECT product_id, AVG(rating) AS avg, COUNT(*) AS n "
                "FROM reviews WHERE product_id = ANY(:ids) GROUP BY product_id"
            ),
            {"ids": product_ids},
        ).all()

    ratings_map = {
        r.product_id: {"average_rating": round(float(r.avg), 2), "review_count": r.n} for r in rows
    }
    return [
        {
            "product_id": pid,
            "average_rating": ratings_map.get(pid, {}).get("average_rating", 0.0),
            "review_count": ratings_map.get(pid, {}).get("review_count", 0),
        }
        for pid in product_ids
    ]


if __name__ == "__main__":
    # Single product
    result = get_product_rating(1)
    print("Single product rating:")
    print(
        f"  Product {result['product_id']}: {result['average_rating']} stars ({result['review_count']} reviews)"
    )

    # Multiple products
    print("\nBatch ratings:")
    for r in get_ratings_for_products([1, 3, 5, 7]):
        print(
            f"  Product {r['product_id']}: {r['average_rating']} stars ({r['review_count']} reviews)"
        )
