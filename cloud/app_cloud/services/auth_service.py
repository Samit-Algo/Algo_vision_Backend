from typing import Optional
from ..schemas.auth_schemas import UserRegistrationRequest, UserLoginRequest, TokenResponse
from ..schemas.user_schemas import UserResponse
from ..core.password_manager import hash_password, verify_password
from ..core.jwt_manager import create_jwt_token
from .user_service import UserService


class AuthService:
    def __init__(self, user_service: UserService) -> None:
        self.user_service = user_service

    async def register_new_user(self, request: UserRegistrationRequest) -> UserResponse:
        existing = await self.user_service.get_user_by_email_address(request.email)
        if existing is not None:
            raise ValueError("User with this email already exists")
        hashed = hash_password(request.password)
        user_id = await self.user_service.create_user(
            full_name=request.full_name,
            email=request.email,
            hashed_password=hashed,
        )
        return UserResponse(id=user_id, full_name=request.full_name, email=request.email)

    async def authenticate_user_credentials(self, request: UserLoginRequest) -> Optional[TokenResponse]:
        user_document = await self.user_service.get_user_by_email_address(request.email)
        if user_document is None:
            return None
        if not verify_password(request.password, user_document.get("hashed_password", "")):
            return None
        token = self.create_access_token_for_user(str(user_document["_id"]), user_document["email"])
        return TokenResponse(access_token=token)

    def create_access_token_for_user(self, user_id: str, email: str) -> str:
        payload = {"sub": user_id, "email": email}
        return create_jwt_token(payload)


