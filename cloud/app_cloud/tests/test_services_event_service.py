import pytest
from cloud.app_cloud.services.event_service import EventService
from cloud.app_cloud.schemas.event_schemas import EventIngestRequest


class FakeEventRepository:
    def __init__(self):
        self.inserted = []

    async def insert_event(self, doc):
        self.inserted.append(doc)
        return "EV-1"

    async def list_events_for_agent(self, device_id: str, agent_id: str, limit: int = 100):
        return [{"_id": "mongo1", "device_id": device_id, "agent_id": agent_id}]


class FakeDeviceRepository:
    def __init__(self):
        self.by_id = {}

    async def find_device_by_id(self, device_id: str):
        return self.by_id.get(device_id)


def _mk_service():
    svc = EventService()
    svc.event_repository = FakeEventRepository()
    svc.device_repository = FakeDeviceRepository()
    return svc


@pytest.mark.asyncio
async def test_ingest_event_validates_device_and_agent_and_inserts():
    svc = _mk_service()
    svc.device_repository.by_id["DEV-1"] = {"id": "DEV-1", "device_token": "tok", "assigned_agents": [{"agent_id": "AG-1"}]}
    req = EventIngestRequest(camera_id="CAM-1", label="person")
    ev = await svc.ingest_event(device_id="DEV-1", agent_id="AG-1", device_token="tok", request=req)
    assert ev is not None and ev.label == "person" and ev.camera_id == "CAM-1"


@pytest.mark.asyncio
async def test_ingest_event_invalid_returns_none():
    svc = _mk_service()
    req = EventIngestRequest(camera_id="CAM-1", label="person")
    assert await svc.ingest_event(device_id="DEV-1", agent_id="AG-1", device_token="tok", request=req) is None


@pytest.mark.asyncio
async def test_list_events_validates_ownership():
    svc = _mk_service()
    svc.device_repository.by_id["DEV-1"] = {"id": "DEV-1", "owner_user_id": "U1"}
    events = await svc.list_events(device_id="DEV-1", agent_id="AG-1", owner_user_id="U1", limit=10)
    assert isinstance(events, list) and events
    assert await svc.list_events(device_id="DEV-1", agent_id="AG-1", owner_user_id="U2", limit=10) is None



