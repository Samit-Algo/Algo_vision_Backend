from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from typing import Optional
from ..core.jwt_manager import decode_jwt_token
from ..repositories.user_repository import UserRepository
from ..database.mongodb_connection import get_user_collection
from ..schemas.user_schemas import UserResponse


security_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> UserResponse:
    token: str = credentials.credentials
    try:
        payload = decode_jwt_token(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    user_id: Optional[str] = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication payload",
        )

    user_repository = UserRepository(get_user_collection())
    user_document = await user_repository.find_user_by_id(user_id)
    if not user_document:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return UserResponse(
        id=str(user_document["_id"]),
        full_name=user_document["full_name"],
        email=user_document["email"],
    )


