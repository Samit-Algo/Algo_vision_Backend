from typing import Dict, Any, List, Optional
import secrets
from datetime import datetime, timezone
import os
import httpx
from ..database.mongodb_connection import get_device_collection
from ..repositories.device_repository import DeviceRepository
from ..repositories.camera_repository import CameraRepository
from ..database.mongodb_connection import get_camera_collection
from ..schemas.agent_schemas import AgentCreateRequest, AgentResponse, AgentRule


class DeviceService:
    def __init__(self) -> None:
        self.device_repository = DeviceRepository(get_device_collection())
        self.camera_repository = CameraRepository(get_camera_collection())
        self.video_processor_notify_url = (os.getenv("VIDEO_PROCESSOR_NOTIFY_URL") or "").rstrip("/")

    def _generate_device_id(self) -> str:
        # Short, readable device id
        return f"DEV-{secrets.token_hex(6).upper()}"

    def _generate_device_token(self) -> str:
        # Long random token
        return secrets.token_urlsafe(32)

    async def create_register_request(self, owner_user_id: str, device_name: Optional[str]) -> Dict[str, str]:
        device_id = self._generate_device_id()
        device_token = self._generate_device_token()
        now_iso = datetime.now(timezone.utc).isoformat()

        device_document: Dict[str, Any] = {
            "id": device_id,
            "owner_user_id": owner_user_id,
            "name": device_name or "My Device",
            "status": "registered",  # not yet activated
            "device_token": device_token,
            "created_at": now_iso,
            "activated": False,
            "activated_at": None,
            "last_seen": None,
        }
        await self.device_repository.insert_new_device(device_document)
        return {"device_id": device_id, "device_token": device_token}

    async def activate_device(self, device_id: str, device_token: str) -> bool:
        device = await self.device_repository.find_device_by_id(device_id)
        if device is None:
            return False
        if device.get("device_token") != device_token:
            return False
        now_iso = datetime.now(timezone.utc).isoformat()
        await self.device_repository.update_device_fields(
            device_id,
            {
                "status": "active",
                "activated": True,
                "activated_at": now_iso,
                "last_seen": now_iso,
            },
        )
        return True

    async def heartbeat(self, device_id: str, device_token: str) -> bool:
        device = await self.device_repository.find_device_by_id(device_id)
        if device is None:
            return False
        if device.get("device_token") != device_token:
            return False
        now_iso = datetime.now(timezone.utc).isoformat()
        await self.device_repository.update_device_fields(
            device_id,
            {
                "last_seen": now_iso,
                "status": "online",
            },
        )
        return True

    async def list_devices_for_user(self, owner_user_id: str) -> List[Dict[str, Any]]:
        return await self.device_repository.list_devices_by_owner(owner_user_id)

    async def get_device_by_id(self, device_id: str) -> Optional[Dict[str, Any]]:
        return await self.device_repository.find_device_by_id(device_id)

    async def build_device_configuration(self, device_id: str) -> Dict[str, Any]:
        # Cameras assigned to this device
        cameras = await self.camera_repository.list_cameras_by_device(device_id)
        assigned_cameras = [
            {
                "camera_id": c["id"],
                "name": c.get("name", c["id"]),
                "stream_url": c.get("stream_url", ""),
            }
            for c in cameras
        ]
        # Assigned agents on the device document (if any)
        device_doc = await self.device_repository.find_device_by_id(device_id)
        assigned_agents = list(device_doc.get("assigned_agents") or []) if device_doc else []
        # Processing settings defaults
        return {
            "device_id": device_id,
            "assigned_cameras": assigned_cameras,
            "assigned_agents": assigned_agents,
            "processing_settings": {
                "default_fps": 15,
                "resolution": "720p",
                "cloud_fallback_enabled": True,
            },
        }

    def _generate_agent_id(self) -> str:
        return f"AG-{secrets.token_hex(4).upper()}"

    async def add_agent_to_device(self, owner_user_id: str, device_id: str, request: AgentCreateRequest) -> Optional[AgentResponse]:
        # Validate device ownership
        device = await self.device_repository.find_device_by_id(device_id)
        if device is None or device.get("owner_user_id") != owner_user_id:
            return None

        # Validate camera belongs to same owner and device (if provided device_id on camera)
        camera_id = request.camera_id.strip()
        camera = await self.camera_repository.find_camera_by_id(camera_id)
        if camera is None or camera.get("owner_user_id") != owner_user_id:
            return None
        if camera.get("device_id") not in (None, "", device_id):
            # Camera is bound to a different device
            return None

        agent_id = self._generate_agent_id()
        agent_payload: Dict[str, Any] = {
            "agent_id": agent_id,
            "name": request.name.strip(),
            "camera_id": camera_id,
            "fps": int(request.fps),
            "model": (request.model or "").strip() or None,
            "rules": [r.model_dump() for r in (request.rules or [])],
            # Scheduling/mode fields (optional)
            "run_mode": (request.run_mode or "continuous").strip().lower() if request.run_mode else "continuous",
            "interval_minutes": int(request.interval_minutes) if request.interval_minutes is not None else None,
            "check_duration_seconds": int(request.check_duration_seconds) if request.check_duration_seconds is not None else None,
            "start_at": request.start_at,
            "end_at": request.end_at,
        }
        ok = await self.device_repository.push_assigned_agent(device_id=device_id, agent_payload=agent_payload)
        if not ok:
            return None
        # Attempt to notify video processor that configuration changed (best-effort)
        await self._notify_video_processor_config_changed(device_id=device_id, device_token=str(device.get("device_token", "")))
        return AgentResponse(**agent_payload)

    async def _notify_video_processor_config_changed(self, device_id: str, device_token: str) -> None:
        """
        Optional best-effort HTTP notify to a running Cloud-AI/Jetson control channel.
        If VIDEO_PROCESSOR_NOTIFY_URL is unset, this is a no-op.
        Expected endpoint (if implemented): POST {base}/devices/{device_id}/config_changed?device_token=...
        """
        if not self.video_processor_notify_url:
            return
        try:
            url = f"{self.video_processor_notify_url}/devices/{device_id}/config_changed"
            params = {"device_token": device_token}
            async with httpx.AsyncClient(timeout=5) as client:
                await client.post(url, params=params, json={"device_id": device_id})
        except Exception:
            # Silent best-effort
            pass

    async def list_agents_for_device(self, owner_user_id: str, device_id: str) -> Optional[List[AgentResponse]]:
        device = await self.device_repository.find_device_by_id(device_id)
        if device is None or device.get("owner_user_id") != owner_user_id:
            return None
        agents = await self.device_repository.list_assigned_agents(device_id=device_id)
        return [AgentResponse(**a) for a in agents]


