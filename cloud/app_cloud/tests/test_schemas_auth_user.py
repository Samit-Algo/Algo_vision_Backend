import pytest
from pydantic import ValidationError
from cloud.app_cloud.schemas.auth_schemas import UserRegistrationRequest, UserLoginRequest, TokenResponse
from cloud.app_cloud.schemas.user_schemas import UserResponse


def test_user_registration_request_validates():
    req = UserRegistrationRequest(full_name="John Doe", email="john@example.com", password="verysecure")
    assert req.full_name == "John Doe"


def test_user_registration_request_invalid_password_short():
    with pytest.raises(ValidationError):
        UserRegistrationRequest(full_name="John Doe", email="john@example.com", password="short")


def test_user_login_request_validates():
    req = UserLoginRequest(email="john@example.com", password="verysecure")
    assert req.email == "john@example.com"


def test_user_response_and_token_response_models():
    u = UserResponse(id="abc123", full_name="Alice", email="alice@example.com")
    t = TokenResponse(access_token="token123")
    assert u.id == "abc123"
    assert t.token_type == "bearer"



