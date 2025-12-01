import asyncio
import pytest
from cloud.app_cloud.services.auth_service import AuthService
from cloud.app_cloud.schemas.auth_schemas import UserRegistrationRequest, UserLoginRequest


class FakeUserService:
    def __init__(self):
        self._users_by_email = {}
        self._users_by_id = {}
        self._id_counter = 0

    async def get_user_by_email_address(self, email: str):
        return self._users_by_email.get(email)

    async def create_user(self, full_name: str, email: str, hashed_password: str) -> str:
        self._id_counter += 1
        user_id = str(self._id_counter)
        doc = {"_id": user_id, "full_name": full_name, "email": email, "hashed_password": hashed_password}
        self._users_by_email[email] = doc
        self._users_by_id[user_id] = doc
        return user_id


@pytest.mark.asyncio
async def test_register_new_user_and_login_success():
    svc = AuthService(user_service=FakeUserService())
    req = UserRegistrationRequest(full_name="John Doe", email="john@example.com", password="verysecure")
    user = await svc.register_new_user(req)
    assert user.email == "john@example.com"

    login = UserLoginRequest(email="john@example.com", password="verysecure")
    token_response = await svc.authenticate_user_credentials(login)
    assert token_response is not None and isinstance(token_response.access_token, str) and token_response.access_token


@pytest.mark.asyncio
async def test_register_duplicate_email_raises_value_error():
    svc = AuthService(user_service=FakeUserService())
    req = UserRegistrationRequest(full_name="John Doe", email="john@example.com", password="verysecure")
    await svc.register_new_user(req)
    with pytest.raises(ValueError):
        await svc.register_new_user(req)


@pytest.mark.asyncio
async def test_login_wrong_password_returns_none():
    svc = AuthService(user_service=FakeUserService())
    req = UserRegistrationRequest(full_name="John Doe", email="john@example.com", password="verysecure")
    await svc.register_new_user(req)
    login = UserLoginRequest(email="john@example.com", password="wrongpass123")
    assert await svc.authenticate_user_credentials(login) is None



