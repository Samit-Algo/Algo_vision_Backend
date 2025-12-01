from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
from ..database.mongodb_connection import get_event_collection
from ..repositories.event_repository import EventRepository
from ..repositories.device_repository import DeviceRepository
from ..database.mongodb_connection import get_device_collection
from ..schemas.event_schemas import EventIngestRequest, EventResponse


class EventService:
    def __init__(self) -> None:
        self.event_repository = EventRepository(get_event_collection())
        self.device_repository = DeviceRepository(get_device_collection())

    async def ingest_event(
        self,
        device_id: str,
        agent_id: str,
        device_token: str,
        request: EventIngestRequest,
    ) -> Optional[EventResponse]:
        # Validate device and token
        device = await self.device_repository.find_device_by_id(device_id)
        if device is None or device.get("device_token") != device_token:
            return None
        # Validate agent belongs to device
        assigned_agents = list(device.get("assigned_agents") or [])
        if not any(a.get("agent_id") == agent_id for a in assigned_agents):
            return None

        now_iso = datetime.now(timezone.utc).isoformat()
        event_doc: Dict[str, Any] = {
            "device_id": device_id,
            "agent_id": agent_id,
            "camera_id": request.camera_id,
            "label": request.label,
            "rule_index": request.rule_index,
            "video_time": request.video_time,
            "ts_iso": request.ts_iso or now_iso,
            "details": request.details or {},
            "received_at": now_iso,
            "frame_jpeg_b64": request.frame_jpeg_b64,
        }
        event_id = await self.event_repository.insert_event(event_doc)
        return EventResponse(
            id=event_id,
            device_id=device_id,
            agent_id=agent_id,
            camera_id=request.camera_id,
            label=request.label,
            rule_index=request.rule_index,
            video_time=request.video_time,
            ts_iso=event_doc["ts_iso"],
            details=request.details or {},
            frame_jpeg_b64=request.frame_jpeg_b64,
        )

    async def list_events(
        self,
        device_id: str,
        agent_id: str,
        owner_user_id: str,
        limit: int = 100,
    ) -> Optional[List[Dict[str, Any]]]:
        # Validate ownership
        device = await self.device_repository.find_device_by_id(device_id)
        if device is None or device.get("owner_user_id") != owner_user_id:
            return None
        events = await self.event_repository.list_events_for_agent(device_id, agent_id, limit=limit)
        return events


