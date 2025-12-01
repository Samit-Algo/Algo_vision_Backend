from typing import Dict, Any, List, Optional
from ..database.mongodb_connection import get_camera_collection, get_device_collection
from ..repositories.camera_repository import CameraRepository
from ..repositories.device_repository import DeviceRepository
import secrets


class CameraService:
    def __init__(self) -> None:
        self.camera_repository = CameraRepository(get_camera_collection())
        self.device_repository = DeviceRepository(get_device_collection())

    def _generate_camera_id(self) -> str:
        return f"CAM-{secrets.token_hex(6).upper()}"

    async def create_camera(
        self,
        owner_user_id: str,
        name: str,
        stream_url: str,
        device_id: Optional[str],
    ) -> Dict[str, Any]:
        if device_id:
            device = await self.device_repository.find_device_by_id(device_id)
            if device is None or device.get("owner_user_id") != owner_user_id:
                raise ValueError("Invalid device_id")

        camera_document: Dict[str, Any] = {
            "id": self._generate_camera_id(),
            "owner_user_id": owner_user_id,
            "name": name,
            "stream_url": stream_url,
            "device_id": device_id,
        }
        await self.camera_repository.insert_new_camera(camera_document)
        return camera_document

    async def list_cameras_for_user(self, owner_user_id: str) -> List[Dict[str, Any]]:
        return await self.camera_repository.list_cameras_by_owner(owner_user_id)

    async def get_camera_by_id(self, camera_id: str) -> Optional[Dict[str, Any]]:
        return await self.camera_repository.find_camera_by_id(camera_id)

    async def list_cameras_for_device(self, device_id: str) -> List[Dict[str, Any]]:
        return await self.camera_repository.list_cameras_by_device(device_id)


