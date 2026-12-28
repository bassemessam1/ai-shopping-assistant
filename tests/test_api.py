from fastapi.testclient import TestClient

from shopping_assistant.api.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").status_code == 200


def test_ready_ok():
    assert client.get("/ready").json() == {"status": "ready"}


def test_ready_503_when_db_down(monkeypatch):
    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr("shopping_assistant.api.main.get_engine", boom)
    assert client.get("/ready").status_code == 503


def test_reviews_for_product():
    body = client.get("/reviews/1").json()
    assert body["product_id"] == 1 and "average_rating" in body
