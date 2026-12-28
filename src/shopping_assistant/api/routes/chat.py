import base64
import binascii
import os
import tempfile
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from shopping_assistant.agent.context import CustomerContext
from shopping_assistant.agent.graph import agent

router = APIRouter(tags=["chat"])
MAX_IMAGE_B64 = 10_000_000   # ~7 MB of image

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str

class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    customer_id: int            # TEMPORARY: comes from the JWT in Phase 2
    customer_name: str          # TEMPORARY
    image_b64: str | None = None
    image_ext: Literal["jpg", "jpeg", "png", "webp"] | None = None

class ChatResponse(BaseModel):
    reply: str

@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):          # plain def: FastAPI runs it in a thread pool
    if not req.messages or req.messages[-1].role != "user":
        raise HTTPException(422, "last message must come from the user")
    messages = [m.model_dump() for m in req.messages]
    image_path = None
    try:
        if req.image_b64:
            if not req.image_ext:
                raise HTTPException(422, "image_ext is required with image_b64")
            if len(req.image_b64) > MAX_IMAGE_B64:
                raise HTTPException(413, "image too large")
            try:
                data = base64.b64decode(req.image_b64, validate=True)
            except (binascii.Error, ValueError):
                raise HTTPException(422, "image_b64 is not valid base64")
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{req.image_ext}") as tmp:
                tmp.write(data)
                image_path = tmp.name
            messages[-1]["content"] += f" Image path: {image_path}"

        result = agent.invoke(
            {"messages": messages},
            context=CustomerContext(customer_id=req.customer_id, customer_name=req.customer_name),
        )
        return ChatResponse(reply=result["messages"][-1].content)
    finally:
        if image_path:
            os.unlink(image_path)