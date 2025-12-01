from typing import Optional, Dict, Any
from pydantic import BaseModel


class EventIngestRequest(BaseModel):
    camera_id: str
    label: str
    rule_index: Optional[int] = None
    video_time: Optional[str] = None  # e.g., "0:00:12.345"
    ts_iso: Optional[str] = None      # ISO-8601 timestamp of detection
    details: Dict[str, Any] = {}
    frame_jpeg_b64: Optional[str] = None  # optional: base64-encoded JPEG of the triggering frame


class EventResponse(BaseModel):
    id: str
    device_id: str
    agent_id: str
    camera_id: str
    label: str
    rule_index: Optional[int] = None
    video_time: Optional[str] = None
    ts_iso: Optional[str] = None
    details: Dict[str, Any] = {}
    frame_jpeg_b64: Optional[str] = None


