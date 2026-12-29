"""Data structures and canonical serialization for the PoC-01 result."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Literal

from .constants import (
    ALGORITHM_VERSION,
    RESULT_SCHEMA_VERSION,
    RULE_VERSION,
    SOLAR_TERM_LIBRARY,
    TERM_GUARD_SECONDS,
    TZ_DATA_DISTRIBUTION,
)

PillarStatus = Literal["resolved", "uncertain", "unknown"]
ResultStatus = Literal["complete", "partial"]


class BaziInputError(ValueError):
    """Rejected input. ``code`` is stable and safe for an API error mapping."""

    def __init__(self, code: str, message: str, *, field: str | None = None):
        super().__init__(message)
        self.code = code
        self.field = field


@dataclass(frozen=True)
class BirthInput:
    """Minute-granular local civil birth data.

    A missing time is represented by BOTH ``hour is None`` and
    ``minute is None``. A supplied time is always interpreted in the named
    IANA timezone, not in the server's local timezone.
    """

    year: int
    month: int
    day: int
    timezone: str
    hour: int | None = None
    minute: int | None = None
    # Only needed for an otherwise ambiguous local time (a DST fall-back).
    utc_offset_minutes: int | None = None


@dataclass(frozen=True)
class PillarState:
    status: PillarStatus
    value: str | None
    candidates: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.status == "resolved":
            if not isinstance(self.value, str) or not self.value or self.candidates:
                raise ValueError("A resolved pillar needs a value and no candidates")
        elif self.status == "uncertain":
            if self.value is not None or len(self.candidates) < 2:
                raise ValueError("An uncertain pillar needs at least two candidates and no value")
        elif self.status == "unknown":
            if self.value is not None or self.candidates:
                raise ValueError("An unknown pillar has no value and no candidates")
        else:  # Defensive: dataclass type hints are not runtime validation.
            raise ValueError(f"Unsupported pillar status: {self.status!r}")

    def to_dict(self) -> dict[str, Any]:
        # Fields are uniform so an absent/empty string can never be mistaken
        # for an unknown pillar.
        return {
            "status": self.status,
            "value": self.value,
            "candidates": list(self.candidates),
        }


@dataclass(frozen=True)
class BaziWarning:
    code: str
    message: str
    affected: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "affected": list(self.affected)}


@dataclass(frozen=True)
class BaziResult:
    status: ResultStatus
    input: BirthInput
    pillars: dict[str, PillarState]
    warnings: tuple[BaziWarning, ...]
    result_hash: str
    versions: dict[str, Any] = field(
        default_factory=lambda: {
            "rule_version": RULE_VERSION,
            "algorithm_version": ALGORITHM_VERSION,
            "solar_term_backend": SOLAR_TERM_LIBRARY,
            "tzdata_version": TZ_DATA_DISTRIBUTION,
            "term_guard_seconds": TERM_GUARD_SECONDS,
        }
    )

    def to_dict(self, *, include_hash: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": RESULT_SCHEMA_VERSION,
            "status": self.status,
            "input": {
                "gregorian_date": f"{self.input.year:04d}-{self.input.month:02d}-{self.input.day:02d}",
                "local_time": (
                    None
                    if self.input.hour is None
                    else f"{self.input.hour:02d}:{self.input.minute:02d}"
                ),
                "timezone": self.input.timezone,
                "utc_offset_minutes": self.input.utc_offset_minutes,
            },
            "pillars": {name: self.pillars[name].to_dict() for name in ("year", "month", "day", "hour")},
            "warnings": [warning.to_dict() for warning in self.warnings],
            "versions": dict(self.versions),
        }
        if include_hash:
            payload["result_hash"] = self.result_hash
        return payload

    def canonical_json(self) -> str:
        """Byte-stable representation used for hashing and cross-run checks."""
        return canonical_json(self.to_dict())


def canonical_json(value: Any) -> str:
    """JSON with a fixed key order and no incidental whitespace."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compute_result_hash(payload_without_hash: dict[str, Any]) -> str:
    digest = hashlib.sha256(canonical_json(payload_without_hash).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"
