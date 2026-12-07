from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.db import database
from app.routes.alerts import create_alert_router
from app.routes.devices import create_device_router
from app.routes.health import router as health_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Import the row mappings before creating their tables.
    from app.db.models import Base

    Base.metadata.create_all(bind=database.engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="NetPulse", lifespan=lifespan)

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

    app.include_router(create_device_router())
    app.include_router(create_alert_router())
    app.include_router(health_router)
    return app


app = create_app()
