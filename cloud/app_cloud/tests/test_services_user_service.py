import pytest
from cloud.app_cloud.services.user_service import UserService


class FakeUserRepository:
    def __init__(self):
        self.by_id = {}
        self.by_email = {}
        self.counter = 0

    async def find_user_by_email(self, email: str):
        return self.by_email.get(email)

    async def insert_new_user(self, doc):
        self.counter += 1
        _id = str(self.counter)
        saved = {"_id": _id, **doc}
        self.by_id[_id] = saved
        self.by_email[doc["email"]] = saved
        return _id

    async def find_user_by_id(self, user_id: str):
        return self.by_id.get(user_id)


def _mk_service():
    svc = UserService()
    svc.user_repository = FakeUserRepository()
    return svc


@pytest.mark.asyncio
async def test_user_service_crud():
    svc = _mk_service()
    uid = await svc.create_user(full_name="U", email="u@example.com", hashed_password="h")
    by_email = await svc.get_user_by_email_address("u@example.com")
    assert by_email and by_email["_id"] == uid
    by_id = await svc.get_user_by_id(uid)
    assert by_id and by_id["_id"] == uid



