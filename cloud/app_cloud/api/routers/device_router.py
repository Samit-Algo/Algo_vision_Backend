from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from ...schemas.device_schemas import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    DeviceActivateRequest,
    DeviceHeartbeatRequest,
    DeviceResponse,
)
from ...schemas.user_schemas import UserResponse
from ..dependencies import get_current_user
from ...services.device_service import DeviceService
from ...services.event_service import EventService
from ...schemas.agent_schemas import AgentCreateRequest, AgentResponse, AgentStatusUpdateRequest, AgentStatusUpdateResponse
from ...schemas.event_schemas import EventIngestRequest, EventResponse
from datetime import datetime, timezone


router = APIRouter()


@router.post("/register_request", response_model=DeviceRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_request(
    request: DeviceRegisterRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> DeviceRegisterResponse:
    service = DeviceService()
    result = await service.create_register_request(owner_user_id=current_user.id, device_name=request.device_name)
    return DeviceRegisterResponse(device_id=result["device_id"], device_token=result["device_token"])


@router.post("/activate", status_code=status.HTTP_200_OK)
async def activate_device(request: DeviceActivateRequest) -> dict:
    service = DeviceService()
    ok = await service.activate_device(device_id=request.device_id, device_token=request.device_token)
    if not ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid device credentials")
    return {"status": "activated"}


@router.get("", response_model=List[DeviceResponse])
async def list_devices(current_user: UserResponse = Depends(get_current_user)) -> List[DeviceResponse]:
    service = DeviceService()
    devices = await service.list_devices_for_user(owner_user_id=current_user.id)
    response: List[DeviceResponse] = []
    for d in devices:
        response.append(
            DeviceResponse(
                id=d["id"],
                name=d.get("name", d["id"]),
                status=d.get("status", "unknown"),
                last_seen=d.get("last_seen"),
            )
        )
    return response


@router.post("/heartbeat", status_code=status.HTTP_200_OK)
async def heartbeat(request: DeviceHeartbeatRequest) -> dict:
    service = DeviceService()
    ok = await service.heartbeat(device_id=request.device_id, device_token=request.device_token)
    if not ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid device credentials")
    return {"status": "ok"}


@router.get("/{device_id}/configuration")
async def get_device_configuration(device_id: str, device_token: str) -> dict:
    service = DeviceService()
    device = await service.get_device_by_id(device_id)
    if device is None or device.get("device_token") != device_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid device credentials")
    config = await service.build_device_configuration(device_id=device_id)
    return config


@router.post("/{device_id}/agents", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def add_agent_to_device(
    device_id: str,
    request: AgentCreateRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> AgentResponse:
    service = DeviceService()
    agent = await service.add_agent_to_device(owner_user_id=current_user.id, device_id=device_id, request=request)
    if agent is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unable to add agent (invalid device or camera)")
    return agent


@router.get("/{device_id}/agents", response_model=list[AgentResponse])
async def list_agents_for_device(
    device_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> list[AgentResponse]:
    service = DeviceService()
    agents = await service.list_agents_for_device(owner_user_id=current_user.id, device_id=device_id)
    if agents is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return agents


@router.post("/{device_id}/agents/{agent_id}/events", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def ingest_agent_event(
    device_id: str,
    agent_id: str,
    request: EventIngestRequest,
    device_token: str,
) -> EventResponse:
    service = EventService()
    event = await service.ingest_event(device_id=device_id, agent_id=agent_id, device_token=device_token, request=request)
    if event is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid device credentials or agent")
    return event


@router.get("/{device_id}/agents/{agent_id}/events", response_model=list[EventResponse])
async def list_agent_events(
    device_id: str,
    agent_id: str,
    limit: int = 20,
    current_user: UserResponse = Depends(get_current_user),
) -> list[EventResponse]:
    service = EventService()
    events = await service.list_events(device_id=device_id, agent_id=agent_id, owner_user_id=current_user.id, limit=limit)
    if events is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    responses: list[EventResponse] = []
    for ev in events:
        responses.append(
            EventResponse(
                id=str(ev.get("_id")),
                device_id=str(ev.get("device_id", "")),
                agent_id=str(ev.get("agent_id", "")),
                camera_id=str(ev.get("camera_id", "")),
                label=str(ev.get("label", "")),
                rule_index=ev.get("rule_index"),
                video_time=ev.get("video_time"),
                ts_iso=str(ev.get("ts_iso", "")),
                details=ev.get("details") or {},
                frame_jpeg_b64=ev.get("frame_jpeg_b64"),
            )
        )
    return responses


@router.post("/{device_id}/agents/{agent_id}/status", response_model=AgentStatusUpdateResponse, status_code=status.HTTP_200_OK)
async def update_agent_status(
    device_id: str,
    agent_id: str,
    request: AgentStatusUpdateRequest,
    device_token: str,
) -> AgentStatusUpdateResponse:
    service = DeviceService()
    device = await service.get_device_by_id(device_id)
    if device is None or device.get("device_token") != device_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid device credentials")
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    ok = await service.device_repository.update_assigned_agent_fields(
        device_id=device_id,
        agent_id=agent_id,
        updates={
            "status": request.status,
            "status_details": request.details or {},
            "last_status_at": now_iso,
        },
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found on device")
    return AgentStatusUpdateResponse(agent_id=agent_id, status=request.status, updated_at=now_iso)

