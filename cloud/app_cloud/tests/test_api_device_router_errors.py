import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


class FakeUserResponse:
    def __init__(self, id: str):
        self.id = id
        self.full_name = "User"
        self.email = "u@example.com"


class FakeDeviceService:
    async def activate_device(self, device_id: str, device_token: str) -> bool:
        return False

    async def get_device_by_id(self, device_id: str):
        return {"id": device_id, "device_token": "tok-real"}

    async def build_device_configuration(self, device_id: str):
        return {}

    async def add_agent_to_device(self, owner_user_id: str, device_id: str, request):
        return None

    async def list_agents_for_device(self, owner_user_id: str, device_id: str):
        return None

    async def heartbeat(self, device_id: str, device_token: str) -> bool:
        return False


class FakeEventService:
    async def ingest_event(self, *args, **kwargs):
        return None


@pytest.fixture
def test_client(monkeypatch):
    from cloud.app_cloud.api.routers import device_router as router_mod
    from cloud.app_cloud.api import dependencies as deps_mod
    monkeypatch.setattr(router_mod, "DeviceService", lambda: FakeDeviceService())
    monkeypatch.setattr(router_mod, "EventService", lambda: FakeEventService())
    app = create_application()
    async def fake_get_current_user():
        return FakeUserResponse("U1")
    app.dependency_overrides[deps_mod.get_current_user] = fake_get_current_user
    return TestClient(app)


def test_activate_device_invalid_401(test_client: TestClient):
    r = test_client.post("/devices/activate", json={"device_id": "DEV-1", "device_token": "bad"})
    assert r.status_code == 401


def test_get_device_configuration_invalid_token_401(test_client: TestClient):
    r = test_client.get("/devices/DEV-1/configuration", params={"device_token": "bad"})
    assert r.status_code == 401


def test_add_agent_invalid_returns_400(test_client: TestClient):
    r = test_client.post("/devices/DEV-1/agents", json={"name": "A", "camera_id": "CAM-1", "fps": 10, "model": None, "rules": []})
    assert r.status_code == 400


def test_list_agents_404_when_device_not_found(test_client: TestClient):
    r = test_client.get("/devices/DEV-1/agents")
    assert r.status_code == 404


def test_ingest_event_invalid_401(test_client: TestClient):
    r = test_client.post("/devices/DEV-1/agents/AG-1/events", params={"device_token": "tok"}, json={"camera_id": "CAM-1", "label": "person"})
    assert r.status_code == 401


def test_heartbeat_invalid_401(test_client: TestClient):
    r = test_client.post("/devices/heartbeat", json={"device_id": "DEV-1", "device_token": "bad"})
    assert r.status_code == 401



