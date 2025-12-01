import time
from typing import Any, Dict
import jwt
from .configuration import get_settings


def create_jwt_token(payload: Dict[str, Any]) -> str:
    settings = get_settings()
    issued_at = int(time.time())
    expires_at = issued_at + settings.access_token_expire_minutes * 60
    token_payload = {
        **payload,
        "iat": issued_at,
        "exp": expires_at,
    }
    token = jwt.encode(token_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token


def decode_jwt_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    decoded = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    return decoded


