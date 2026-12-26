from sqlalchemy import text

from shopping_assistant.db.session import get_engine


def create_order(customer_id: int, product_id: int) -> dict | None:
    """Create an order for a product. Returns the order summary, or None if the product doesn't exist."""
    with get_engine().begin() as conn:
        product = conn.execute(
            text("SELECT name, price FROM products WHERE id = :id"),
            {"id": product_id},
        ).one_or_none()
        if product is None:
            return None

        order_id = conn.execute(
            text(
                "INSERT INTO orders (customer_id, product_id, product_name, price) "
                "VALUES (:c, :p, :n, :pr) RETURNING id"
            ),
            {"c": customer_id, "p": product_id, "n": product.name, "pr": product.price},
        ).scalar_one()

    return {
        "order_id": order_id,
        "product_id": product_id,
        "product_name": product.name,
        "price": float(product.price),
    }


def list_orders(customer_id: int) -> list[dict]:
    """All orders of a customer, newest first."""
    with get_engine().begin() as conn:
        rows = conn.execute(
            text(
                "SELECT id, product_id, product_name, price, ordered_at FROM orders "
                "WHERE customer_id = :c ORDER BY ordered_at DESC, id DESC"
            ),
            {"c": customer_id},
        ).all()

    return [
        {
            "order_id": r.id,
            "product_id": r.product_id,
            "product_name": r.product_name,
            "price": float(r.price),
            "order_date": r.ordered_at.isoformat(),  # datetime -> str for json.dumps
        }
        for r in rows
    ]
