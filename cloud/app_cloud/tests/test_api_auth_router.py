import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


class FakeAuthService:
    def __init__(self, user_service=None):
        self.user_service = user_service

    async def register_new_user(self, request):
        return {"id": "1", "full_name": request.full_name, "email": request.email}

    async def authenticate_user_credentials(self, request):
        if request.password == "okpass123":
            return type("Token", (), {"access_token": "tok"})()
        return None


class FakeUserService:
    pass


@pytest.fixture
def test_client(monkeypatch):
    # Patch router to use fake services
    from cloud.app_cloud.api.routers import auth_router as router_mod
    monkeypatch.setattr(router_mod, "AuthService", FakeAuthService)
    monkeypatch.setattr(router_mod, "UserService", FakeUserService)
    app = create_application()
    return TestClient(app)


def test_register_returns_201(test_client: TestClient):
    resp = test_client.post("/auth/register", json={"full_name": "Alice", "email": "alice@example.com", "password": "verysecure"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "alice@example.com"


def test_login_ok_returns_token(test_client: TestClient):
    # password must satisfy schema min_length=8
    resp = test_client.post("/auth/login", json={"email": "alice@example.com", "password": "okpass123"})
    assert resp.status_code == 200
    assert resp.json()["access_token"] == "tok"


def test_login_bad_credentials_returns_401(test_client: TestClient):
    # still meets schema but should fail auth
    resp = test_client.post("/auth/login", json={"email": "alice@example.com", "password": "badpass12"})
    assert resp.status_code == 401



