"""Request correlation and structured request logging without payload capture."""

from __future__ import annotations

import logging
import re
import time
import uuid

from fastapi import FastAPI, Request

from .errors import REQUEST_ID_HEADER, error_response

_logger = logging.getLogger("taoistworld.http")
_ALLOWED_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def _request_id(incoming: str | None) -> str:
    if incoming and _ALLOWED_REQUEST_ID.fullmatch(incoming):
        return incoming
    return uuid.uuid4().hex


def install_request_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = _request_id(request.headers.get(REQUEST_ID_HEADER))
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            # Starlette's outermost error middleware is outside this user
            # middleware, so handle the unexpected exception here to preserve
            # the same JSON envelope and request id on a 500.
            _logger.exception(
                "request_failed",
                extra={
                    "event": "request_failed",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "error_type": type(exc).__name__,
                },
            )
            response = error_response(
                request=request,
                status_code=500,
                code="INTERNAL_ERROR",
                message="An unexpected error occurred.",
            )
        duration_ms = round((time.perf_counter() - started) * 1000, 3)
        response.headers[REQUEST_ID_HEADER] = request_id
        _logger.info(
            "request_completed",
            extra={
                "event": "request_completed",
                "request_id": request_id,
                "method": request.method,
                # path only: never query string, headers, cookies or body.
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response
