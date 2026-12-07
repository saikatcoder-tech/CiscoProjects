from fastapi import APIRouter

from app.dependencies import DeviceServiceDependency
from app.models import AlertResponse


def create_alert_router() -> APIRouter:
    router = APIRouter(tags=["alerts"])

    @router.get("/alerts")
    def list_alerts(service: DeviceServiceDependency) -> list[AlertResponse]:
        return service.list_alerts()

    return router
