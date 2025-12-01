from fastapi import APIRouter, Depends, HTTPException, status
from ...schemas.auth_schemas import (
    UserRegistrationRequest,
    UserLoginRequest,
    TokenResponse,
)
from ...schemas.user_schemas import UserResponse
from ...services.auth_service import AuthService
from ...services.user_service import UserService
from ..dependencies import get_current_user


router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(request: UserRegistrationRequest) -> UserResponse:
    user_service = UserService()
    auth_service = AuthService(user_service=user_service)
    try:
        user = await auth_service.register_new_user(request)
        return user
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/login", response_model=TokenResponse)
async def login_user(request: UserLoginRequest) -> TokenResponse:
    user_service = UserService()
    auth_service = AuthService(user_service=user_service)
    token_response = await auth_service.authenticate_user_credentials(request)
    if token_response is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return token_response


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    return current_user


