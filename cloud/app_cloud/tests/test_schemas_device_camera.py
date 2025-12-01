from cloud.app_cloud.schemas.device_schemas import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    DeviceActivateRequest,
    DeviceHeartbeatRequest,
    DeviceResponse,
)
from cloud.app_cloud.schemas.camera_schemas import CameraCreateRequest, CameraResponse


def test_device_and_camera_schema_models():
    dr = DeviceRegisterRequest(device_name="Edge Box")
    da = DeviceActivateRequest(device_id="DEV-123", device_token="tok")
    dh = DeviceHeartbeatRequest(device_id="DEV-123", device_token="tok")
    dresp = DeviceResponse(id="DEV-123", name="Edge Box", status="online")

    cr = CameraCreateRequest(name="Front", stream_url="rtsp://x", device_id="DEV-123")
    cresp = CameraResponse(id="CAM-1", name="Front", stream_url="rtsp://x", device_id="DEV-123")

    assert dr.device_name == "Edge Box"
    assert da.device_id == "DEV-123"
    assert dh.device_token == "tok"
    assert dresp.status == "online"
    assert cr.stream_url.startswith("rtsp://")
    assert cresp.id == "CAM-1"



