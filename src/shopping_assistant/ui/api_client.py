import google.auth.transport.requests
import httpx
from google.oauth2 import id_token

from shopping_assistant.config import get_settings


def _auth_headers() -> dict[str, str]:
    aud = get_settings().api_audience
    if not aud:
        return {}
    token = id_token.fetch_id_token(google.auth.transport.requests.Request(), aud)
    return {"X-Serverless-Authorization": f"Bearer {token}"}


class AmbiguousCustomer(Exception):
    pass


def lookup_customer(name: str) -> dict | None:
    """Returns {"customer_id", "customer_name"}, None if not found. Raises AmbiguousCustomer."""
    r = httpx.post(
        f"{get_settings().api_url}/customers/lookup",
        json={"name": name},
        headers=_auth_headers(),
        timeout=10.0,
    )
    if r.status_code == 404:
        return None
    if r.status_code == 409:
        raise AmbiguousCustomer
    r.raise_for_status()
    return r.json()


def post_chat(
    messages: list[dict],
    customer_id: int,
    customer_name: str,
    image_b64: str | None = None,
    image_ext: str | None = None,
) -> str:
    payload = {
        "messages": messages,
        "customer_id": customer_id,
        "customer_name": customer_name,
        "image_b64": image_b64,
        "image_ext": image_ext,
    }
    r = httpx.post(
        f"{get_settings().api_url}/chat",
        json=payload,
        headers=_auth_headers(),
        timeout=httpx.Timeout(90.0, connect=5.0),
    )  # LLM turns are slow
    r.raise_for_status()
    return r.json()["reply"]
