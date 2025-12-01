import time
from cloud.app_cloud.core.jwt_manager import create_jwt_token, decode_jwt_token


def test_create_and_decode_jwt_token_contains_expected_claims(monkeypatch):
    # Set short expiry to keep tests fast
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1")

    payload = {"sub": "user123", "email": "u@example.com"}
    token = create_jwt_token(payload)
    decoded = decode_jwt_token(token)

    assert decoded["sub"] == "user123"
    assert decoded["email"] == "u@example.com"
    assert "iat" in decoded and "exp" in decoded
    assert decoded["exp"] >= decoded["iat"]



