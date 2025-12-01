from typing import Optional, Dict, Any
from ..database.mongodb_connection import get_user_collection
from ..repositories.user_repository import UserRepository


class UserService:
    def __init__(self) -> None:
        self.user_repository = UserRepository(get_user_collection())

    async def get_user_by_email_address(self, email: str) -> Optional[Dict[str, Any]]:
        return await self.user_repository.find_user_by_email(email)

    async def create_user(self, full_name: str, email: str, hashed_password: str) -> str:
        new_user: Dict[str, Any] = {
            "full_name": full_name,
            "email": email,
            "hashed_password": hashed_password,
        }
        return await self.user_repository.insert_new_user(new_user)

    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        return await self.user_repository.find_user_by_id(user_id)


