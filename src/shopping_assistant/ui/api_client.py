import google.auth.transport.requests
from google.oauth2 import id_token

from shopping_assistant.config import get_settings

def _auth_headers() -> dict[str, str]:
    aud = get_settings().api_audience
    if not aud:
        return {}
    token = id_token.fetch_id_token(google.auth.transport.requests.Request(), aud)
    return {"X-Serverless-Authorization": f"Bearer {token}"}