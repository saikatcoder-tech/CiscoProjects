from fastapi import FastAPI

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.alerts import create_alert_router
from app.routes.devices import create_device_router
from app.routes.health import router as health_router
from app.services.device_service import DeviceService


def create_app() -> FastAPI:
    app = FastAPI(title="NetPulse")
    service = DeviceService(InMemoryDeviceRepository())
    app.include_router(create_device_router(service))
    app.include_router(create_alert_router(service))
    app.include_router(health_router)
    return app


app = create_app()
