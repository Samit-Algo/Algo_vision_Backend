import pytest
from fastapi.testclient import TestClient
from cloud.app_cloud.api.main import create_application


class FakeUserResponse:
    def __init__(self, id: str):
        self.id = id
        self.full_name = "User"
        self.email = "u@example.com"


class FakeCameraService:
    def __init__(self):
        self._cameras = {}

    async def create_camera(self, owner_user_id: str, name: str, stream_url: str, device_id: str | None):
        cam = {"id": "CAM-1", "owner_user_id": owner_user_id, "name": name, "stream_url": stream_url, "device_id": device_id}
        self._cameras["CAM-1"] = cam
        return cam

    async def list_cameras_for_user(self, owner_user_id: str):
        return [c for c in self._cameras.values() if c["owner_user_id"] == owner_user_id]

    async def get_camera_by_id(self, camera_id: str):
        return self._cameras.get(camera_id)


@pytest.fixture
def test_client(monkeypatch):
    from cloud.app_cloud.api.routers import camera_router as router_mod
    from cloud.app_cloud.api import dependencies as deps_mod
    # shared fake instance so state persists across calls
    shared_camera_service = FakeCameraService()
    monkeypatch.setattr(router_mod, "CameraService", lambda: shared_camera_service)
    app = create_application()
    async def fake_get_current_user():
        return FakeUserResponse("U1")
    app.dependency_overrides[deps_mod.get_current_user] = fake_get_current_user
    return TestClient(app)


def test_camera_create_list_get(test_client: TestClient):
    # create
    r = test_client.post("/cameras", json={"name": "Front", "stream_url": "rtsp://x", "device_id": "DEV-1"})
    assert r.status_code == 201
    cam_id = r.json()["id"]

    # list
    r2 = test_client.get("/cameras")
    assert r2.status_code == 200 and isinstance(r2.json(), list)

    # get
    r3 = test_client.get(f"/cameras/{cam_id}")
    assert r3.status_code == 200 and r3.json()["name"] == "Front"



