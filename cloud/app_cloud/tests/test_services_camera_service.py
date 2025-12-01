import pytest
from cloud.app_cloud.services.camera_service import CameraService


class FakeDeviceRepository:
    def __init__(self):
        self.by_id = {}

    async def find_device_by_id(self, device_id: str):
        return self.by_id.get(device_id)


class FakeCameraRepository:
    def __init__(self):
        self.by_id = {}

    async def insert_new_camera(self, doc):
        self.by_id[doc["id"]] = dict(doc)

    async def list_cameras_by_owner(self, owner_user_id: str):
        return [c for c in self.by_id.values() if c.get("owner_user_id") == owner_user_id]

    async def find_camera_by_id(self, camera_id: str):
        return self.by_id.get(camera_id)

    async def list_cameras_by_device(self, device_id: str):
        return [c for c in self.by_id.values() if c.get("device_id") == device_id]


def _mk_service():
    svc = CameraService()
    svc.device_repository = FakeDeviceRepository()
    svc.camera_repository = FakeCameraRepository()
    return svc


@pytest.mark.asyncio
async def test_create_camera_validates_owner_device():
    svc = _mk_service()
    # valid device ownership
    svc.device_repository.by_id["DEV-1"] = {"id": "DEV-1", "owner_user_id": "U1"}
    cam = await svc.create_camera(owner_user_id="U1", name="Front", stream_url="rtsp://x", device_id="DEV-1")
    assert cam["id"].startswith("CAM-") and cam["owner_user_id"] == "U1"

    # invalid device ownership
    svc.device_repository.by_id["DEV-2"] = {"id": "DEV-2", "owner_user_id": "U2"}
    with pytest.raises(ValueError):
        await svc.create_camera(owner_user_id="U1", name="Back", stream_url="rtsp://y", device_id="DEV-2")


@pytest.mark.asyncio
async def test_camera_list_and_get():
    svc = _mk_service()
    svc.camera_repository.by_id["CAM-1"] = {"id": "CAM-1", "owner_user_id": "U1", "name": "Front", "stream_url": "rtsp://x", "device_id": "DEV-1"}
    assert (await svc.get_camera_by_id("CAM-1"))["name"] == "Front"
    lst = await svc.list_cameras_for_user("U1")
    assert lst and lst[0]["id"] == "CAM-1"
    by_dev = await svc.list_cameras_for_device("DEV-1")
    assert by_dev and by_dev[0]["id"] == "CAM-1"



