from typing import Optional, Dict, Any, List
from motor.motor_asyncio import AsyncIOMotorCollection


class DeviceRepository:
    def __init__(self, device_collection: AsyncIOMotorCollection) -> None:
        self.device_collection = device_collection

    async def find_device_by_id(self, device_id: str) -> Optional[Dict[str, Any]]:
        return await self.device_collection.find_one({"id": device_id})

    async def insert_new_device(self, device_document: Dict[str, Any]) -> str:
        await self.device_collection.insert_one(device_document)
        return device_document["id"]

    async def update_device_fields(self, device_id: str, updates: Dict[str, Any]) -> bool:
        result = await self.device_collection.update_one({"id": device_id}, {"$set": updates})
        return result.matched_count > 0

    async def list_devices_by_owner(self, owner_user_id: str) -> List[Dict[str, Any]]:
        cursor = self.device_collection.find({"owner_user_id": owner_user_id})
        return await cursor.to_list(length=None)

    async def push_assigned_agent(self, device_id: str, agent_payload: Dict[str, Any]) -> bool:
        result = await self.device_collection.update_one(
            {"id": device_id},
            {"$push": {"assigned_agents": agent_payload}},
            upsert=False,
        )
        return result.matched_count > 0

    async def list_assigned_agents(self, device_id: str) -> List[Dict[str, Any]]:
        doc = await self.device_collection.find_one({"id": device_id}, projection={"assigned_agents": 1})
        if not doc:
            return []
        return list(doc.get("assigned_agents") or [])

    async def update_assigned_agent_fields(self, device_id: str, agent_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update fields on an assigned agent embedded document by agent_id.
        Uses positional operator to set fields on the matching element.
        """
        set_fields = {f"assigned_agents.$.{k}": v for k, v in updates.items()}
        result = await self.device_collection.update_one(
            {"id": device_id, "assigned_agents.agent_id": agent_id},
            {"$set": set_fields},
        )
        return result.matched_count > 0


