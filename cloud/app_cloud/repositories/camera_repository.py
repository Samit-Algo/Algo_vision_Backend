from typing import Optional, Dict, Any, List
from motor.motor_asyncio import AsyncIOMotorCollection


class CameraRepository:
    def __init__(self, camera_collection: AsyncIOMotorCollection) -> None:
        self.camera_collection = camera_collection

    async def find_camera_by_id(self, camera_id: str) -> Optional[Dict[str, Any]]:
        return await self.camera_collection.find_one({"id": camera_id})

    async def insert_new_camera(self, camera_document: Dict[str, Any]) -> str:
        await self.camera_collection.insert_one(camera_document)
        return camera_document["id"]

    async def list_cameras_by_owner(self, owner_user_id: str) -> List[Dict[str, Any]]:
        cursor = self.camera_collection.find({"owner_user_id": owner_user_id})
        return await cursor.to_list(length=None)

    async def list_cameras_by_device(self, device_id: str) -> List[Dict[str, Any]]:
        cursor = self.camera_collection.find({"device_id": device_id})
        return await cursor.to_list(length=None)


