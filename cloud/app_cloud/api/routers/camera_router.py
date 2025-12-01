from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from ...schemas.camera_schemas import CameraCreateRequest, CameraResponse
from ...schemas.user_schemas import UserResponse
from ..dependencies import get_current_user
from ...services.camera_service import CameraService


router = APIRouter()


@router.post("", response_model=CameraResponse, status_code=status.HTTP_201_CREATED)
async def create_camera(
    request: CameraCreateRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> CameraResponse:
    service = CameraService()
    try:
        camera = await service.create_camera(
            owner_user_id=current_user.id,
            name=request.name,
            stream_url=request.stream_url,
            device_id=request.device_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return CameraResponse(
        id=camera["id"],
        name=camera["name"],
        stream_url=camera["stream_url"],
        device_id=camera.get("device_id"),
    )


@router.get("", response_model=List[CameraResponse])
async def list_cameras(current_user: UserResponse = Depends(get_current_user)) -> List[CameraResponse]:
    service = CameraService()
    cameras = await service.list_cameras_for_user(owner_user_id=current_user.id)
    return [
        CameraResponse(
            id=c["id"],
            name=c["name"],
            stream_url=c["stream_url"],
            device_id=c.get("device_id"),
        )
        for c in cameras
    ]


@router.get("/{camera_id}", response_model=CameraResponse)
async def get_camera(camera_id: str, current_user: UserResponse = Depends(get_current_user)) -> CameraResponse:
    service = CameraService()
    camera = await service.get_camera_by_id(camera_id)
    if camera is None or camera.get("owner_user_id") != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")
    return CameraResponse(
        id=camera["id"],
        name=camera["name"],
        stream_url=camera["stream_url"],
        device_id=camera.get("device_id"),
    )


