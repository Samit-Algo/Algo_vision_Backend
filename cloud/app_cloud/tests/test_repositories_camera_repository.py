import pytest
from cloud.app_cloud.repositories.camera_repository import CameraRepository


class FakeCursor:
    def __init__(self, docs):
        self._docs = docs

    async def to_list(self, length=None):
        return list(self._docs)


class FakeCameraCollection:
    def __init__(self):
        self._by_id = {}

    async def find_one(self, query, projection=None):
        return self._by_id.get(query.get("id"))

    async def insert_one(self, doc):
        self._by_id[doc["id"]] = dict(doc)

    def find(self, query):
        if "owner_user_id" in query:
            owner = query["owner_user_id"]
            return FakeCursor([d for d in self._by_id.values() if d.get("owner_user_id") == owner])
        if "device_id" in query:
            device_id = query["device_id"]
            return FakeCursor([d for d in self._by_id.values() if d.get("device_id") == device_id])
        return FakeCursor([])


@pytest.mark.asyncio
async def test_camera_repository_crud_and_lists():
    coll = FakeCameraCollection()
    repo = CameraRepository(coll)  # type: ignore[arg-type]

    cam = {"id": "CAM-1", "owner_user_id": "U1", "name": "Front", "stream_url": "rtsp://x", "device_id": "DEV-1"}
    await repo.insert_new_camera(cam)

    got = await repo.find_camera_by_id("CAM-1")
    assert got and got["name"] == "Front"

    owners = await repo.list_cameras_by_owner("U1")
    assert owners and owners[0]["id"] == "CAM-1"

    dev = await repo.list_cameras_by_device("DEV-1")
    assert dev and dev[0]["id"] == "CAM-1"



