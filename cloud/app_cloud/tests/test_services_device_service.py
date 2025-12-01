import pytest
from datetime import datetime, timezone
from cloud.app_cloud.services.device_service import DeviceService


class FakeDeviceRepository:
    def __init__(self):
        self.by_id = {}

    async def find_device_by_id(self, device_id: str):
        return self.by_id.get(device_id)

    async def insert_new_device(self, doc):
        self.by_id[doc["id"]] = dict(doc)

    async def update_device_fields(self, device_id: str, updates):
        if device_id not in self.by_id:
            return False
        self.by_id[device_id].update(updates)
        return True

    async def list_devices_by_owner(self, owner_user_id: str):
        return [d for d in self.by_id.values() if d.get("owner_user_id") == owner_user_id]

    async def push_assigned_agent(self, device_id: str, agent_payload):
        if device_id not in self.by_id:
            return False
        self.by_id[device_id].setdefault("assigned_agents", []).append(agent_payload)
        return True

    async def list_assigned_agents(self, device_id: str):
        return list(self.by_id.get(device_id, {}).get("assigned_agents") or [])


class FakeCameraRepository:
    def __init__(self):
        self.by_id = {}

    async def list_cameras_by_device(self, device_id: str):
        return [c for c in self.by_id.values() if c.get("device_id") == device_id]

    async def find_camera_by_id(self, camera_id: str):
        return self.by_id.get(camera_id)


def _mk_service():
    svc = DeviceService()
    # overwrite repositories with fakes
    svc.device_repository = FakeDeviceRepository()
    svc.camera_repository = FakeCameraRepository()
    return svc


@pytest.mark.asyncio
async def test_create_register_and_activate_and_heartbeat():
    svc = _mk_service()
    res = await svc.create_register_request(owner_user_id="U1", device_name="Edge")
    did, tok = res["device_id"], res["device_token"]

    # Device inserted
    dev = await svc.device_repository.find_device_by_id(did)
    assert dev["name"] == "Edge" and dev["activated"] is False

    # Activate
    assert await svc.activate_device(did, tok) is True
    assert (await svc.device_repository.find_device_by_id(did))["activated"] is True

    # Heartbeat
    assert await svc.heartbeat(did, tok) is True
    assert (await svc.device_repository.find_device_by_id(did))["status"] == "online"


@pytest.mark.asyncio
async def test_build_device_configuration_and_agents():
    svc = _mk_service()
    # seed device and cameras
    did = "DEV-1"
    svc.device_repository.by_id[did] = {"id": did, "owner_user_id": "U1", "assigned_agents": [{"agent_id": "AG-1"}]}
    svc.camera_repository.by_id["CAM-1"] = {"id": "CAM-1", "owner_user_id": "U1", "name": "Front", "stream_url": "rtsp://x", "device_id": did}

    cfg = await svc.build_device_configuration(did)
    assert cfg["device_id"] == did
    assert cfg["assigned_cameras"][0]["camera_id"] == "CAM-1"
    assert cfg["assigned_agents"][0]["agent_id"] == "AG-1"


@pytest.mark.asyncio
async def test_add_agent_to_device_validates_and_adds():
    svc = _mk_service()
    did, cam_id = "DEV-1", "CAM-1"
    svc.device_repository.by_id[did] = {"id": did, "owner_user_id": "U1", "assigned_agents": []}
    svc.camera_repository.by_id[cam_id] = {"id": cam_id, "owner_user_id": "U1", "device_id": did}

    from cloud.app_cloud.schemas.agent_schemas import AgentCreateRequest, AgentRule

    req = AgentCreateRequest(name="A", camera_id=cam_id, fps=10, model=None, rules=[AgentRule(type="class_presence", params={"class": "person"})])
    agent = await svc.add_agent_to_device(owner_user_id="U1", device_id=did, request=req)
    assert agent is not None and agent.camera_id == cam_id

    # wrong owner
    bad = await svc.add_agent_to_device(owner_user_id="U2", device_id=did, request=req)
    assert bad is None


