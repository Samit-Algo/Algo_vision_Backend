from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorCollection
from bson import ObjectId


class UserRepository:
    def __init__(self, user_collection: AsyncIOMotorCollection) -> None:
        self.user_collection = user_collection

    async def find_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        return await self.user_collection.find_one({"email": email})

    async def insert_new_user(self, user_document: Dict[str, Any]) -> str:
        result = await self.user_collection.insert_one(user_document)
        return str(result.inserted_id)

    async def find_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        try:
            object_id = ObjectId(user_id)
        except Exception:
            return None
        return await self.user_collection.find_one({"_id": object_id})


