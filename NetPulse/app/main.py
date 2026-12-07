from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse

from app.db import database
from app.logging_config import configure_logging
from app.request_tracing import RequestTracingMiddleware
from app.routes.alerts import create_alert_router
from app.routes.analytics import router as analytics_router
from app.routes.devices import create_device_router
from app.routes.health import router as health_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Import the row mappings before creating their tables.
    from app.db.models import Base

    configure_logging()
    Base.metadata.create_all(bind=database.engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="NetPulse", lifespan=lifespan)
    app.add_middleware(RequestTracingMiddleware)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, _error: Exception) -> PlainTextResponse:
        return PlainTextResponse(
            "Internal Server Error",
            status_code=500,
            headers={"X-Request-ID": request.state.request_id},
        )

    @app.exception_handler(DeviceAlreadyExistsError)
    async def handle_device_already_exists(
        _request: Request, error: DeviceAlreadyExistsError
    ) -> JSONResponse:
        logger.warning(
            "device_registration_conflict",
            error_type=type(error).__name__,
            device_id=str(error.device_id),
        )
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)}
        )

    @app.exception_handler(DeviceNotFoundError)
    async def handle_device_not_found(
        _request: Request, error: DeviceNotFoundError
    ) -> JSONResponse:
        logger.warning(
            "device_not_found", error_type=type(error).__name__, device_id=str(error.device_id)
        )
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)}
        )

    app.include_router(create_device_router())
    app.include_router(create_alert_router())
    app.include_router(analytics_router)
    app.include_router(health_router)
    return app


app = create_app()
