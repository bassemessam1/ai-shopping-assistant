from sqlalchemy import text

from shopping_assistant.db.session import get_engine


def find_customer(name: str) -> list[tuple[int, str, str]]:
    """Return (id, name, email) for customers whose name matches (case-insensitive, trimmed)."""
    with get_engine().begin() as conn:
        rows = conn.execute(
            text(
                "SELECT id, name, email FROM customers "
                "WHERE LOWER(TRIM(name)) = LOWER(TRIM(:name))"
            ),
            {"name": name},
        ).all()
    return [(r.id, r.name, r.email) for r in rows]
