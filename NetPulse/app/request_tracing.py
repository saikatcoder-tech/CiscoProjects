import re
from time import perf_counter
from uuid import uuid4

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from structlog.contextvars import bind_contextvars, clear_contextvars

logger = structlog.get_logger(__name__)
_SAFE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


class RequestTracingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        clear_contextvars()
        supplied = Headers(scope=scope).get("X-Request-ID", "")
        request_id = supplied if _SAFE_ID.fullmatch(supplied) else uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        bind_contextvars(request_id=request_id)
        start = perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception as error:
            logger.error(
                "request_failed", error_type=type(error).__name__, exc_info=error
            )
            raise
        finally:
            try:
                logger.info(
                    "request_completed",
                    method=scope["method"],
                    path=getattr(scope.get("route"), "path", scope["path"]),
                    status_code=status_code,
                    duration_ms=round((perf_counter() - start) * 1000, 3),
                )
            finally:
                clear_contextvars()
