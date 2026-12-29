"""M0 configuration: built-in defaults plus validated environment overrides."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

APP_NAME = "taoistworld-api"
APP_VERSION = "0.1.0"
ENV_PREFIX = "TAOISTWORLD_"
ALLOWED_ENVIRONMENTS = frozenset({"development", "test", "production"})
ALLOWED_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
KNOWN_KEYS = frozenset(
    {
        "TAOISTWORLD_ENV",
        "TAOISTWORLD_HOST",
        "TAOISTWORLD_PORT",
        "TAOISTWORLD_LOG_LEVEL",
        "TAOISTWORLD_DOCS_ENABLED",
    }
)


class ConfigError(ValueError):
    """Invalid deployment/application configuration (fail fast, never guess)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Settings:
    app_name: str = APP_NAME
    app_version: str = APP_VERSION
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"
    docs_enabled: bool = True

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        """Layer explicit environment variables over safe local defaults.

        Only documented TAOISTWORLD_* keys are accepted. Unknown prefixed keys
        (usually a typo or misplaced secret) fail fast instead of being ignored.
        No .env file is loaded implicitly; no API keys belong in these settings.
        """
        env = os.environ if environ is None else environ
        unknown = sorted(key for key in env if key.startswith(ENV_PREFIX) and key not in KNOWN_KEYS)
        if unknown:
            raise ConfigError("UNKNOWN_CONFIG_KEY", f"unknown configuration keys: {', '.join(unknown)}")

        environment = env.get("TAOISTWORLD_ENV", "development").strip().lower()
        if environment not in ALLOWED_ENVIRONMENTS:
            raise ConfigError(
                "INVALID_ENVIRONMENT",
                f"TAOISTWORLD_ENV must be one of {sorted(ALLOWED_ENVIRONMENTS)}",
            )

        host = env.get("TAOISTWORLD_HOST", "127.0.0.1").strip()
        if not host:
            raise ConfigError("INVALID_HOST", "TAOISTWORLD_HOST must not be empty")

        raw_port = env.get("TAOISTWORLD_PORT", "8000").strip()
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ConfigError("INVALID_PORT", "TAOISTWORLD_PORT must be an integer") from exc
        if not 1 <= port <= 65535:
            raise ConfigError("INVALID_PORT", "TAOISTWORLD_PORT must be in 1..65535")

        log_level = env.get("TAOISTWORLD_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in ALLOWED_LOG_LEVELS:
            raise ConfigError(
                "INVALID_LOG_LEVEL",
                f"TAOISTWORLD_LOG_LEVEL must be one of {sorted(ALLOWED_LOG_LEVELS)}",
            )

        docs_enabled = _parse_bool("TAOISTWORLD_DOCS_ENABLED", env.get("TAOISTWORLD_DOCS_ENABLED", "true"))
        return cls(
            environment=environment,
            host=host,
            port=port,
            log_level=log_level,
            docs_enabled=docs_enabled,
        )


def _parse_bool(name: str, raw: str) -> bool:
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ConfigError("INVALID_BOOLEAN", f"{name} must be true/false, yes/no, on/off or 1/0")
