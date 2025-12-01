from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorCollection


class OrganizationRepository:
    def __init__(self, organization_collection: AsyncIOMotorCollection) -> None:
        self.organization_collection = organization_collection

    async def find_organization_by_id(self, organization_id: str) -> Optional[Dict[str, Any]]:
        return await self.organization_collection.find_one({"id": organization_id})


