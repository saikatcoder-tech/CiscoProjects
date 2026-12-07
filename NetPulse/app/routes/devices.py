from typing import Annotated
from uuid import UUID

import structlog
from fastapi import APIRouter, Query, status
from starlette.concurrency import run_in_threadpool

from app.dependencies import DeviceServiceDependency
from app.models import (
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
    ErrorResponse,
    StatusUpdate,
)
from app.services.probe import simulate_device_probe

logger = structlog.get_logger(__name__)


def create_device_router() -> APIRouter:
    router = APIRouter(prefix="/devices", tags=["devices"])

    @router.get("")
    def list_devices(
        service: DeviceServiceDependency,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: Annotated[int | None, Query(ge=1, le=100)] = None,
        offset: Annotated[int | None, Query(ge=0)] = None,
    ) -> list[DeviceResponse]:
        return service.list(
            status=status, device_type=device_type, search=search, limit=limit, offset=offset
        )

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
    def create_device(data: DeviceCreate, service: DeviceServiceDependency) -> DeviceResponse:
        logger.info("device_registration_requested")
        return service.register(data)

    @router.get("/summary")
    def get_device_summary(service: DeviceServiceDependency) -> DeviceSummaryResponse:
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
    def get_device(device_id: UUID, service: DeviceServiceDependency) -> DeviceResponse:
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
    async def probe_device(device_id: UUID, service: DeviceServiceDependency) -> dict[str, str | bool]:
        await run_in_threadpool(service.get_device, device_id)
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
    def update_device_status(
        device_id: UUID, data: StatusUpdate, service: DeviceServiceDependency
    ) -> DeviceResponse:
        return service.update_status(device_id, data.status)

    return router
