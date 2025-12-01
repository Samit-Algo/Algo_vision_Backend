import pytest
from cloud.app_cloud.services.auth_service import AuthService
from cloud.app_cloud.schemas.auth_schemas import UserLoginRequest


class FakeUserService:
    async def get_user_by_email_address(self, email: str):
        return None


@pytest.mark.asyncio
async def test_authenticate_user_not_found_returns_none():
    svc = AuthService(user_service=FakeUserService())  # type: ignore[arg-type]
    login = UserLoginRequest(email="none@example.com", password="verysecure")
    assert await svc.authenticate_user_credentials(login) is None



