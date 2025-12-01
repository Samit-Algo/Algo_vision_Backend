import pytest
from bson import ObjectId
from cloud.app_cloud.repositories.user_repository import UserRepository


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeUserCollection:
    def __init__(self):
        self._docs = {}

    async def find_one(self, query):
        if "_id" in query:
            oid = query["_id"]
            for doc in self._docs.values():
                if doc["_id"] == oid:
                    return doc
            return None
        if "email" in query:
            email = query["email"]
            for doc in self._docs.values():
                if doc["email"] == email:
                    return doc
            return None
        return None

    async def insert_one(self, doc):
        if "_id" not in doc:
            doc["_id"] = ObjectId()
        self._docs[str(doc["_id"])] = doc
        return FakeInsertResult(doc["_id"])


@pytest.mark.asyncio
async def test_user_repository_basic_find_and_insert():
    coll = FakeUserCollection()
    repo = UserRepository(coll)  # type: ignore[arg-type]

    # Insert
    new_id = await repo.insert_new_user({"full_name": "A", "email": "a@x.com", "hashed_password": "h"})
    assert ObjectId.is_valid(new_id)

    # Find by email
    found = await repo.find_user_by_email("a@x.com")
    assert found is not None
    assert found["email"] == "a@x.com"

    # Find by id (valid)
    found2 = await repo.find_user_by_id(new_id)
    assert found2 is not None
    assert str(found2["_id"]) == new_id

    # Find by id (invalid)
    assert await repo.find_user_by_id("not-an-objectid") is None



