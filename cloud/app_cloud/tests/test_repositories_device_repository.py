import pytest

from cloud.app_cloud.repositories.device_repository import DeviceRepository


class FakeUpdateResult:
    def __init__(self, matched_count: int):
        self.matched_count = matched_count


class FakeCursor:
    def __init__(self, docs):
        self._docs = docs

    async def to_list(self, length=None):
        return list(self._docs)


class FakeDeviceCollection:
    def __init__(self):
        self._by_id = {}

    async def find_one(self, query, projection=None):
        did = query.get("id")
        doc = self._by_id.get(did)
        if not doc:
            return None
        if projection and "assigned_agents" in projection:
            return {"assigned_agents": doc.get("assigned_agents")}
        return doc

    async def insert_one(self, doc):
        self._by_id[doc["id"]] = dict(doc)

    async def update_one(self, query, update, upsert=False):
        did = query.get("id")
        target = self._by_id.get(did)
        if not target:
            return FakeUpdateResult(0)
        if "$set" in update:
            target.update(update["$set"])
        if "$push" in update:
            for k, v in update["$push"].items():
                target.setdefault(k, []).append(v)
        return FakeUpdateResult(1)

    def find(self, query):
        owner_id = query.get("owner_user_id")
        return FakeCursor([d for d in self._by_id.values() if d.get("owner_user_id") == owner_id])


@pytest.mark.asyncio
async def test_device_repository_crud_and_agents():
    coll = FakeDeviceCollection()
    repo = DeviceRepository(coll)  # type: ignore[arg-type]

    # insert device
    did = "DEV-1"
    await repo.insert_new_device({"id": did, "owner_user_id": "U1", "assigned_agents": []})
    assert (await repo.find_device_by_id(did))["id"] == did

    # update fields
    ok = await repo.update_device_fields(did, {"status": "active"})
    assert ok is True
    assert (await repo.find_device_by_id(did))["status"] == "active"

    # list by owner
    results = await repo.list_devices_by_owner("U1")
    assert isinstance(results, list) and results and results[0]["id"] == did

    # push/list assigned agents
    pushed = await repo.push_assigned_agent(did, {"agent_id": "AG-1"})
    assert pushed is True
    agents = await repo.list_assigned_agents(did)
    assert agents and agents[0]["agent_id"] == "AG-1"



