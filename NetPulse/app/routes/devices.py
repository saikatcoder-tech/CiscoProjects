from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.models import DeviceCreate, DeviceResponse, ErrorResponse, StatusUpdate
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def create_device_router(service: DeviceService) -> APIRouter:
    router = APIRouter(prefix="/devices", tags=["devices"])

    @router.get("")
    async def list_devices() -> list[DeviceResponse]:
        return service.list()

    @router.post(
        "",
        status_code=status.HTTP_201_CREATED,
        responses={
            status.HTTP_409_CONFLICT: {
                "model": ErrorResponse,
                "description": "Device already exists",
            }
        },
    )
    async def create_device(data: DeviceCreate) -> DeviceResponse:
        try:
            return service.register(data)
        except DeviceAlreadyExistsError as error:
            raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error

    @router.get(
        "/{device_id}",
        responses={
            status.HTTP_404_NOT_FOUND: {
                "model": ErrorResponse,
                "description": "Device not found",
            }
        },
    )
    async def get_device(device_id: UUID) -> DeviceResponse:
        try:
            return service.get(device_id)
        except DeviceNotFoundError as error:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error

    @router.patch(
        "/{device_id}/status",
        responses={
            status.HTTP_404_NOT_FOUND: {
                "model": ErrorResponse,
                "description": "Device not found",
            }
        },
    )
    async def update_device_status(device_id: UUID, data: StatusUpdate) -> DeviceResponse:
        try:
            return service.update_status(device_id, data.status)
        except DeviceNotFoundError as error:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error)) from error

    return router
