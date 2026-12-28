from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from shopping_assistant.api.routes import chat, customers, reviews
from shopping_assistant.db.session import get_engine

app = FastAPI(title="Shopping Assistant API")
# app.include_router(...) for chat, reviews, customers


app.include_router(reviews.router)
app.include_router(customers.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable") from None
    return {"status": "ready"}
