import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


class FakeUserResponse:
    def __init__(self, id: str):
        self.id = id
        self.full_name = "User"
        self.email = "u@example.com"


class FakeCameraService:
    async def create_camera(self, *args, **kwargs):
        raise ValueError("Invalid device_id")


@pytest.fixture
def test_client(monkeypatch):
    from cloud.app_cloud.api.routers import camera_router as router_mod
    from cloud.app_cloud.api import dependencies as deps_mod
    monkeypatch.setattr(router_mod, "CameraService", lambda: FakeCameraService())
    app = create_application()
    async def fake_get_current_user():
        return FakeUserResponse("U1")
    app.dependency_overrides[deps_mod.get_current_user] = fake_get_current_user
    return TestClient(app)


def test_create_camera_invalid_returns_400(test_client: TestClient):
    r = test_client.post("/cameras", json={"name": "Front", "stream_url": "rtsp://x", "device_id": "DEV-BAD"})
    assert r.status_code == 400



