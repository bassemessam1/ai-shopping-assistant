from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from shopping_assistant.db.session import get_engine

app = FastAPI(title="Shopping Assistant API")
# app.include_router(...) for chat, reviews, customers

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ready")
def ready():
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}