"""Structured, allow-listed JSON logging for the M0 API skeleton.

Only an explicit set of extra fields is serialized. Request bodies, query
strings, headers, tokens and raw birth data are never passed to this formatter.
"""

from __future__ import annotations

import json
import logging
import sys
import traceback
from datetime import datetime, timezone
from typing import IO, Any

ALLOWED_EXTRA_FIELDS = (
    "event",
    "request_id",
    "method",
    "path",
    "status_code",
    "duration_ms",
    "error_type",
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in ALLOWED_EXTRA_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            payload["exception"] = "".join(traceback.format_exception(*record.exc_info)).rstrip()
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=str)


def configure_logging(settings, stream: IO[str] | None = None) -> logging.Logger:
    """Install one JSON stdout handler on the isolated ``taoistworld`` logger."""
    logger = logging.getLogger("taoistworld")
    logger.handlers.clear()
    logger.setLevel(settings.log_level)
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    # Keep pytest/third-party handlers from also receiving our structured events.
    logger.propagate = False
    return logger
