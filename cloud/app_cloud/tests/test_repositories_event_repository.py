import pytest

from cloud.app_cloud.repositories.event_repository import EventRepository


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, *args, **kwargs):
        return self

    def limit(self, _n):
        return self

    async def to_list(self, length=None):
        return list(self._docs)


class FakeEventCollection:
    def __init__(self):
        self._docs = []

    async def insert_one(self, doc):
        self._docs.append(doc)
        return FakeInsertResult("mongo1")

    def find(self, query):
        device_id = query.get("device_id")
        agent_id = query.get("agent_id")
        return FakeCursor([d for d in self._docs if d.get("device_id") == device_id and d.get("agent_id") == agent_id])


@pytest.mark.asyncio
async def test_event_repository_insert_and_list():
    coll = FakeEventCollection()
    repo = EventRepository(coll)  # type: ignore[arg-type]
    event_id = await repo.insert_event({"device_id": "DEV-1", "agent_id": "AG-1"})
    assert isinstance(event_id, str)
    listed = await repo.list_events_for_agent("DEV-1", "AG-1", limit=10)
    assert listed and listed[0]["device_id"] == "DEV-1"



