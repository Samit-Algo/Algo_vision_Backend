from typing import Dict, Any, List
from motor.motor_asyncio import AsyncIOMotorCollection
from bson import ObjectId


class EventRepository:
    def __init__(self, event_collection: AsyncIOMotorCollection) -> None:
        self.event_collection = event_collection

    async def insert_event(self, event_document: Dict[str, Any]) -> str:
        result = await self.event_collection.insert_one(event_document)
        return str(result.inserted_id)

    async def list_events_for_agent(self, device_id: str, agent_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        cursor = self.event_collection.find(
            {"device_id": device_id, "agent_id": agent_id}
        ).sort([("_id", -1)]).limit(limit)
        return await cursor.to_list(length=limit)


