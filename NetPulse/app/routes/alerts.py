from fastapi import APIRouter

from app.models import AlertResponse
from app.services.device_service import DeviceService


def create_alert_router(service: DeviceService) -> APIRouter:
    router = APIRouter(tags=["alerts"])

    @router.get("/alerts")
    async def list_alerts() -> list[AlertResponse]:
        return service.list_alerts()

    return router
