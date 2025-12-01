from typing import Optional, List
from pydantic import BaseModel


class DeviceResponse(BaseModel):
    id: str
    name: str
    status: str
    last_seen: Optional[str] = None


class DeviceRegisterRequest(BaseModel):
    device_name: Optional[str] = None


class DeviceRegisterResponse(BaseModel):
    device_id: str
    device_token: str


class DeviceActivateRequest(BaseModel):
    device_id: str
    device_token: str


class DeviceHeartbeatRequest(BaseModel):
    device_id: str
    device_token: str


