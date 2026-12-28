from types import SimpleNamespace

from sqlalchemy import text

from shopping_assistant.agent.context import CustomerContext
from shopping_assistant.agent.tools import checkout
from shopping_assistant.db.customers import find_customer
from shopping_assistant.db.orders import create_order, list_orders
from shopping_assistant.db.products import search_products
from shopping_assistant.db.session import get_engine
from shopping_assistant.reviews.service import get_product_rating, get_ratings_for_products


def execute(sql: str, **params):
    with get_engine().begin() as conn:
        conn.execute(text(sql), params)


def scalar(sql: str, **params):
    with get_engine().begin() as conn:
        return conn.execute(text(sql), params).scalar_one()


# ---------- products ----------


def test_search_by_keyword():
    results = search_products("honey")
    assert results
    assert all(
        "honey" in f"{p['name']} {p['description']} {p['category']}".lower() for p in results
    )


def test_search_max_price():
    everything = search_products("")  # empty query = no keyword filter
    cheap = search_products("", max_price=10)
    assert 0 < len(cheap) < len(everything)
    assert all(p["price"] <= 10 for p in cheap)


def test_search_organic_flag():
    organic = search_products("", is_organic=True)
    non_organic = search_products("", is_organic=False)
    assert organic and non_organic
    assert all(p["is_organic"] is True for p in organic)
    assert all(p["is_organic"] is False for p in non_organic)


# ---------- orders ----------


def test_create_order_inserts_row():
    order = create_order(customer_id=1, product_id=1)
    assert order["order_id"] > 0
    assert order["product_name"] == "Organic Raw Honey"
    assert order["price"] == 14.99
    assert [o["order_id"] for o in list_orders(1)] == [order["order_id"]]


def test_create_order_unknown_product_returns_none():
    assert create_order(customer_id=1, product_id=999999) is None


def test_checkout_tool_returns_error_text_for_unknown_product():
    fake_runtime = SimpleNamespace(context=CustomerContext(customer_id=1, customer_name="John Doe"))
    message = checkout.func(
        product_id=999999, runtime=fake_runtime
    )  # .func = the original function
    assert message.startswith("Error:")


def test_order_history_only_contains_own_orders():
    mine = create_order(customer_id=1, product_id=1)
    theirs = create_order(customer_id=2, product_id=2)
    assert [o["order_id"] for o in list_orders(1)] == [mine["order_id"]]
    assert [o["order_id"] for o in list_orders(2)] == [theirs["order_id"]]


# ---------- reviews ----------


def _new_product_id() -> int:
    # No explicit id: this also proves the sequence was advanced by the seed (the A7 setval).
    return scalar(
        "INSERT INTO products (name, category, price, description, is_organic) "
        "VALUES ('Test Item', 'test', 1.00, 'for tests', false) RETURNING id"
    )


def test_rating_for_product_without_reviews():
    pid = _new_product_id()
    assert get_product_rating(pid) == {"product_id": pid, "average_rating": 0.0, "review_count": 0}


def test_rating_average_and_count():
    pid = _new_product_id()
    for rating in (4.0, 5.0):
        execute(
            "INSERT INTO reviews (product_id, rating, reviewer_name, review_text) "
            "VALUES (:p, :r, 'Tester', 'ok')",
            p=pid,
            r=rating,
        )
    result = get_product_rating(pid)
    assert result["average_rating"] == 4.5
    assert result["review_count"] == 2


def test_ratings_for_several_products_keeps_order():
    empty = _new_product_id()
    result = get_ratings_for_products([empty, 1])
    assert [r["product_id"] for r in result] == [empty, 1]
    assert result[0]["review_count"] == 0
    assert result[1]["review_count"] > 0


# ---------- customers ----------


def test_find_customer_ignores_case_and_spaces():
    matches = find_customer("  jOhN dOe ")
    assert len(matches) == 1
    assert matches[0][1] == "John Doe"


def test_find_customer_reports_duplicates():
    execute(
        "INSERT INTO customers (name, email, credit_card_number, location, age) "
        "VALUES ('John Doe', 'duplicate@example.com', '0000', 'London', 30)"
    )
    assert len(find_customer("John Doe")) == 2
