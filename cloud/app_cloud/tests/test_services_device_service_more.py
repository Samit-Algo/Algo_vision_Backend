import pytest
from cloud.app_cloud.services.device_service import DeviceService


class FakeDeviceRepository:
    def __init__(self):
        self.by_id = {"DEV-1": {"id": "DEV-1", "owner_user_id": "U1"}}

    async def list_devices_by_owner(self, owner_user_id: str):
        return [d for d in self.by_id.values() if d.get("owner_user_id") == owner_user_id]

    async def find_device_by_id(self, device_id: str):
        return self.by_id.get(device_id)


def _mk_service():
    svc = DeviceService()
    svc.device_repository = FakeDeviceRepository()
    return svc


@pytest.mark.asyncio
async def test_device_service_list_and_get():
    svc = _mk_service()
    lst = await svc.list_devices_for_user("U1")
    assert isinstance(lst, list) and lst[0]["id"] == "DEV-1"
    dev = await svc.get_device_by_id("DEV-1")
    assert dev and dev["id"] == "DEV-1"



