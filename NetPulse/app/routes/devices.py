from uuid import UUID

from fastapi import APIRouter, status

from app.models import DeviceCreate, DeviceResponse, DeviceSummaryResponse, ErrorResponse, StatusUpdate
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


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
        return service.register(data)

    @router.get("/summary")
    async def get_device_summary() -> DeviceSummaryResponse:
        return service.get_device_summary()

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
        return service.get_device(device_id)

    @router.get(
        "/{device_id}/probe",
        responses={
            status.HTTP_404_NOT_FOUND: {
                "model": ErrorResponse,
                "description": "Device not found",
            }
        },
    )
    async def probe_device(device_id: UUID) -> dict[str, str | bool]:
        service.get_device(device_id)
        return await simulate_device_probe(str(device_id))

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
        return service.update_status(device_id, data.status)

    return router
