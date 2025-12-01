from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from ..core.configuration import get_settings


mongo_client: Optional[AsyncIOMotorClient] = None
mongo_database: Optional[AsyncIOMotorDatabase] = None


def get_database() -> AsyncIOMotorDatabase:
    global mongo_client, mongo_database
    if mongo_database is not None:
        return mongo_database

    settings = get_settings()
    mongo_client = AsyncIOMotorClient(settings.mongo_uri)
    mongo_database = mongo_client[settings.mongo_database_name]
    return mongo_database


def get_user_collection() -> AsyncIOMotorCollection:
    return get_database()["users"]


def get_organization_collection() -> AsyncIOMotorCollection:
    return get_database()["organizations"]


def get_device_collection() -> AsyncIOMotorCollection:
    return get_database()["devices"]


def get_camera_collection() -> AsyncIOMotorCollection:
    return get_database()["cameras"]


def get_event_collection() -> AsyncIOMotorCollection:
    return get_database()["events"]

