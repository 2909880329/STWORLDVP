"""FastAPI M0 baseline. Only GET /health is business functionality."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from .api.health import router as health_router
from .config import Settings
from .errors import install_exception_handlers
from .logging_setup import configure_logging
from .middleware import install_request_middleware


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging(settings)
    logging.getLogger("taoistworld").info(
        "application_created",
        extra={"event": "application_created", "environment": settings.environment},
    )

    docs_enabled = settings.docs_enabled
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.settings = settings
    install_request_middleware(app)
    install_exception_handlers(app)
    app.include_router(health_router)
    return app


app = create_app()


def run() -> None:
    """Start local loopback service; production deployment is not an M0 task."""
    import uvicorn

    settings: Settings = app.state.settings
    uvicorn.run(app, host=settings.host, port=settings.port, access_log=False, log_level=settings.log_level.lower())


if __name__ == "__main__":
    run()
