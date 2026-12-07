from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.alerts import create_alert_router
from app.routes.devices import create_device_router
from app.routes.health import router as health_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def create_app() -> FastAPI:
    app = FastAPI(title="NetPulse")

    @app.exception_handler(DeviceAlreadyExistsError)
    async def handle_device_already_exists(
        _request: Request, error: DeviceAlreadyExistsError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)}
        )

    @app.exception_handler(DeviceNotFoundError)
    async def handle_device_not_found(
        _request: Request, error: DeviceNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)}
        )

    service = DeviceService(InMemoryDeviceRepository())
    app.include_router(create_device_router(service))
    app.include_router(create_alert_router(service))
    app.include_router(health_router)
    return app


app = create_app()
