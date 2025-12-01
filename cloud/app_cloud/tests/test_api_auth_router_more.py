import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


class FakeUserResponse:
    def __init__(self, id: str):
        self.id = id
        self.full_name = "User"
        self.email = "u@example.com"


class FakeAuthService:
    def __init__(self, user_service=None):
        self.user_service = user_service

    async def register_new_user(self, request):
        raise ValueError("exists")

    async def authenticate_user_credentials(self, request):
        return None


class FakeUserService:
    pass


@pytest.fixture
def test_client(monkeypatch):
    from cloud.app_cloud.api.routers import auth_router as router_mod
    from cloud.app_cloud.api import dependencies as deps_mod
    monkeypatch.setattr(router_mod, "AuthService", FakeAuthService)
    monkeypatch.setattr(router_mod, "UserService", FakeUserService)
    app = create_application()
    async def fake_get_current_user():
        return FakeUserResponse("U1")
    app.dependency_overrides[deps_mod.get_current_user] = fake_get_current_user
    return TestClient(app)


def test_register_user_existing_returns_400(test_client: TestClient):
    r = test_client.post("/auth/register", json={"full_name": "Alice", "email": "a@x.com", "password": "verysecure"})
    assert r.status_code == 400


def test_get_me_returns_current_user(test_client: TestClient):
    r = test_client.get("/auth/me")
    assert r.status_code == 200
    assert r.json()["id"] == "U1"



