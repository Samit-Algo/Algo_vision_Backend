import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application
from cloud.app_cloud.schemas.agent_schemas import AgentResponse


class FakeUserResponse:
    def __init__(self, id: str):
        self.id = id
        self.full_name = "User"
        self.email = "u@example.com"


class FakeDeviceService:
    def __init__(self):
        self._devices = {}
        self._agents = {}

    async def create_register_request(self, owner_user_id: str, device_name: str | None):
        did = "DEV-1"
        tok = "tok1"
        self._devices[did] = {"id": did, "owner_user_id": owner_user_id, "device_token": tok, "status": "registered", "assigned_agents": []}
        return {"device_id": did, "device_token": tok}

    async def activate_device(self, device_id: str, device_token: str) -> bool:
        d = self._devices.get(device_id)
        return bool(d and d["device_token"] == device_token)

    async def list_devices_for_user(self, owner_user_id: str):
        return [d for d in self._devices.values() if d["owner_user_id"] == owner_user_id]

    async def get_device_by_id(self, device_id: str):
        return self._devices.get(device_id)

    async def build_device_configuration(self, device_id: str):
        return {"device_id": device_id, "assigned_cameras": [], "assigned_agents": [], "processing_settings": {"default_fps": 15, "resolution": "720p", "cloud_fallback_enabled": True}}

    async def add_agent_to_device(self, owner_user_id: str, device_id: str, request):
        if device_id not in self._devices:
            return None
        agent = AgentResponse(agent_id="AG-1", name=request.name, camera_id=request.camera_id, fps=request.fps, model=request.model, rules=[r.model_dump() for r in (request.rules or [])])  # type: ignore[arg-type]
        self._agents.setdefault(device_id, []).append(agent)
        return agent

    async def list_agents_for_device(self, owner_user_id: str, device_id: str):
        if device_id not in self._devices:
            return None
        return self._agents.get(device_id, [])

    async def heartbeat(self, device_id: str, device_token: str) -> bool:
        d = self._devices.get(device_id)
        if not d or d.get("device_token") != device_token:
            return False
        d["status"] = "online"
        return True

class FakeEventService:
    async def ingest_event(self, device_id: str, agent_id: str, device_token: str, request):
        if device_token != "tok1":
            return None
        return {"id": "EV-1", "device_id": device_id, "agent_id": agent_id, "camera_id": "CAM-1", "label": "person", "rule_index": 0, "video_time": None, "ts_iso": "2024-01-01T00:00:00Z", "details": {}, "frame_jpeg_b64": None}

    async def list_events(self, device_id: str, agent_id: str, owner_user_id: str, limit: int):
        return [{"_id": "evmongo", "device_id": device_id, "agent_id": agent_id, "camera_id": "CAM-1", "label": "person", "rule_index": 0, "video_time": None, "ts_iso": "2024-01-01T00:00:00Z", "details": {}, "frame_jpeg_b64": None}]


@pytest.fixture
def test_client(monkeypatch):
    from cloud.app_cloud.api.routers import device_router as router_mod
    from cloud.app_cloud.api import dependencies as deps_mod
    # shared fake instances so state persists across endpoint calls
    shared_device_service = FakeDeviceService()
    shared_event_service = FakeEventService()
    monkeypatch.setattr(router_mod, "DeviceService", lambda: shared_device_service)
    monkeypatch.setattr(router_mod, "EventService", lambda: shared_event_service)
    app = create_application()
    # dependency override to bypass HTTPBearer
    async def fake_get_current_user():
        return FakeUserResponse("U1")
    app.dependency_overrides[deps_mod.get_current_user] = fake_get_current_user
    return TestClient(app)


def test_device_register_and_activate_flow(test_client: TestClient):
    # register
    r = test_client.post("/devices/register_request", json={"device_name": "Edge"})
    assert r.status_code == 201
    payload = r.json()
    assert payload["device_id"] == "DEV-1"
    # activate
    r2 = test_client.post("/devices/activate", json={"device_id": payload["device_id"], "device_token": payload["device_token"]})
    assert r2.status_code == 200


def test_device_configuration_and_agents_flow(test_client: TestClient):
    # create register to seed device
    reg = test_client.post("/devices/register_request", json={"device_name": "Edge"}).json()
    did = reg["device_id"]
    # config
    r_cfg = test_client.get(f"/devices/{did}/configuration", params={"device_token": reg["device_token"]})
    assert r_cfg.status_code == 200 and r_cfg.json()["device_id"] == did
    # add agent
    agent_req = {"name": "A", "camera_id": "CAM-1", "fps": 10, "model": None, "rules": [{"type": "class_presence", "params": {"class": "person"}}]}
    r_add = test_client.post(f"/devices/{did}/agents", json=agent_req)
    assert r_add.status_code == 201
    # list agents (auth-protected, but dependency patched)
    r_list = test_client.get(f"/devices/{did}/agents")
    assert r_list.status_code == 200 and isinstance(r_list.json(), list)


def test_device_heartbeat_and_event_ingest_and_list(test_client: TestClient):
    reg = test_client.post("/devices/register_request", json={"device_name": "Edge"}).json()
    did, tok = reg["device_id"], reg["device_token"]
    # heartbeat
    r_hb = test_client.post("/devices/heartbeat", json={"device_id": did, "device_token": tok})
    assert r_hb.status_code == 200
    # ingest event (token checked by FakeEventService)
    r_ing = test_client.post(
        f"/devices/{did}/agents/AG-1/events",
        params={"device_token": tok},
        json={"camera_id": "CAM-1", "label": "person"}
    )
    assert r_ing.status_code == 201
    # list events (auth patched)
    r_list = test_client.get(f"/devices/{did}/agents/AG-1/events")
    assert r_list.status_code == 200 and len(r_list.json()) >= 1



