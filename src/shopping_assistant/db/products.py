from sqlalchemy import text

from shopping_assistant.db.session import get_engine


def search_products(
    query: str | None = None,
    max_price: float | None = None,
    is_organic: bool | None = None,
) -> list[dict]:
    """Keyword search over name, description and category, with optional filters."""
    clauses = ["TRUE"]
    params: dict = {}

    if query:
        clauses.append("(name ILIKE :q OR description ILIKE :q OR category ILIKE :q)")
        params["q"] = f"%{query}%"
    if max_price is not None:
        clauses.append("price <= :max_price")
        params["max_price"] = max_price
    if is_organic is not None:
        clauses.append("is_organic = :organic")
        params["organic"] = is_organic  # a real bool, not 1/0

    # Only fixed strings are joined into the SQL; every user value is a bound parameter.
    sql = (
        "SELECT id, name, category, price, description, is_organic FROM products "
        f"WHERE {' AND '.join(clauses)} ORDER BY id"
    )
    with get_engine().begin() as conn:
        rows = conn.execute(text(sql), params).all()

    return [
        {
            "id": r.id,
            "name": r.name,
            "category": r.category,
            "price": float(r.price),  # Numeric -> Decimal -> float for json.dumps
            "description": r.description,
            "is_organic": r.is_organic,
        }
        for r in rows
    ]
