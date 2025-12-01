from typing import Optional
from pydantic import BaseModel


class CameraResponse(BaseModel):
    id: str
    name: str
    stream_url: str
    device_id: Optional[str] = None


class CameraCreateRequest(BaseModel):
    name: str
    stream_url: str
    device_id: Optional[str] = None


