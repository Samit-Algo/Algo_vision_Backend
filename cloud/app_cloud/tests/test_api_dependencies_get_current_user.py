import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from cloud.app_cloud.api.dependencies import get_current_user


class FakeCreds(HTTPAuthorizationCredentials):
    def __init__(self, token: str):
        super().__init__(scheme="Bearer", credentials=token)


class FakeRepo:
    def __init__(self, user_doc):
        self.user_doc = user_doc

    async def find_user_by_id(self, user_id: str):
        return self.user_doc


@pytest.mark.asyncio
async def test_get_current_user_success(monkeypatch):
    # create a real token using our jwt manager
    from cloud.app_cloud.core.jwt_manager import create_jwt_token
    token = create_jwt_token({"sub": "U1", "email": "u@example.com"})
    # monkeypatch repo and collection
    import cloud.app_cloud.api.dependencies as deps
    monkeypatch.setattr(deps, "UserRepository", lambda _coll: FakeRepo({"_id": "U1", "full_name": "User", "email": "u@example.com"}))
    monkeypatch.setattr(deps, "get_user_collection", lambda: None)

    user = await get_current_user(FakeCreds(token))
    assert user.id == "U1" and user.email == "u@example.com"


@pytest.mark.asyncio
async def test_get_current_user_invalid_token(monkeypatch):
    import cloud.app_cloud.api.dependencies as deps
    token = "bad.token"
    with pytest.raises(HTTPException):
        await get_current_user(FakeCreds(token))



