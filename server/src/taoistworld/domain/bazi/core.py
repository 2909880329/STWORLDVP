"""PoC-01: deterministic four-pillar calculation from local civil input.

Scope: year/month/day/hour pillars, keyword uncertainty states, timezone/DST
wrong-input rejection, versioning and reproducibility. No hidden stems, ten
gods, five-element counts, luck cycles or LLM calls are implemented here.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .constants import (
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    PILLAR_NAMES,
    SUPPORTED_YEAR_MAX,
    SUPPORTED_YEAR_MIN,
    TERM_GUARD_SECONDS,
)
from .models import (
    BaziInputError,
    BaziResult,
    BaziWarning,
    BirthInput,
    PillarState,
    compute_result_hash,
)
from .terms import JieTerm, nearby_jie_terms, pillar_before_after, year_month_at_utc

_ONE_MINUTE = timedelta(seconds=60)
_GUARD = timedelta(seconds=TERM_GUARD_SECONDS)


def _validate_and_resolve(inp: BirthInput) -> tuple[date, ZoneInfo, tuple[datetime, ...]]:
    """Validate shape/range and return the possible UTC instants for a time."""
    if not isinstance(inp.year, int) or not isinstance(inp.month, int) or not isinstance(inp.day, int):
        raise BaziInputError("INVALID_DATE", "year, month and day must be integers", field="date")
    if not (SUPPORTED_YEAR_MIN <= inp.year <= SUPPORTED_YEAR_MAX):
        raise BaziInputError(
            "OUT_OF_SUPPORTED_RANGE",
            f"supported Gregorian years are {SUPPORTED_YEAR_MIN}..{SUPPORTED_YEAR_MAX}",
            field="year",
        )
    try:
        local_date = date(inp.year, inp.month, inp.day)
    except ValueError as exc:
        raise BaziInputError("INVALID_DATE", f"invalid Gregorian date: {exc}", field="date") from exc

    if not isinstance(inp.timezone, str) or not inp.timezone.strip():
        raise BaziInputError("INVALID_TIMEZONE", "timezone must be a non-empty IANA name", field="timezone")
    try:
        zone = ZoneInfo(inp.timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise BaziInputError("INVALID_TIMEZONE", f"unknown IANA timezone: {inp.timezone!r}", field="timezone") from exc

    unknown_time = inp.hour is None and inp.minute is None
    if not unknown_time:
        if inp.hour is None or inp.minute is None:
            raise BaziInputError("INVALID_TIME", "hour and minute must both be given, or both be omitted", field="time")
        if (
            not isinstance(inp.hour, int)
            or not isinstance(inp.minute, int)
            or not (0 <= inp.hour <= 23)
            or not (0 <= inp.minute <= 59)
        ):
            raise BaziInputError("INVALID_TIME", "time must be a valid local HH:MM minute", field="time")

    if inp.utc_offset_minutes is not None and unknown_time:
        raise BaziInputError(
            "UTC_OFFSET_NOT_ALLOWED_WHEN_TIME_UNKNOWN",
            "utc_offset_minutes is only meaningful when a local time is supplied",
            field="utc_offset_minutes",
        )
    if inp.utc_offset_minutes is not None and (
        not isinstance(inp.utc_offset_minutes, int) or not (-24 * 60 <= inp.utc_offset_minutes <= 24 * 60)
    ):
        raise BaziInputError("INVALID_UTC_OFFSET", "utc_offset_minutes must be an integer between -1440 and 1440", field="utc_offset_minutes")

    if unknown_time:
        return local_date, zone, ()

    naive = datetime(local_date.year, local_date.month, local_date.day, inp.hour, inp.minute)
    candidates = _local_minute_candidates(naive, zone)
    if not candidates:
        raise BaziInputError(
            "NON_EXISTENT_LOCAL_TIME",
            "this local civil time does not exist in the timezone (DST gap)",
            field="time",
        )
    if inp.utc_offset_minutes is not None:
        wanted_seconds = inp.utc_offset_minutes * 60
        matching = [item for item in candidates if item[1] == wanted_seconds]
        if not matching:
            valid = ", ".join(str(offset // 60) for _, offset in candidates)
            raise BaziInputError(
                "UTC_OFFSET_MISMATCH",
                f"utc_offset_minutes does not match a valid occurrence; valid offset minutes: {valid}",
                field="utc_offset_minutes",
            )
        candidates = matching
    if len(candidates) > 1:
        valid = ", ".join(str(offset // 60) for _, offset in candidates)
        raise BaziInputError(
            "AMBIGUOUS_LOCAL_TIME",
            f"this local civil time occurs twice (DST fall-back); supply utc_offset_minutes from: {valid}",
            field="time",
        )
    return local_date, zone, (candidates[0][0],)


def _local_minute_candidates(naive: datetime, zone: ZoneInfo) -> tuple[tuple[datetime, int], ...]:
    """Valid UTC occurrences and offsets for a local wall-clock minute.

    Invalid fold results that do not round-trip to the same wall clock are
    discarded. This is how spring-forward gaps are rejected rather than shifted.
    """
    found: list[tuple[datetime, int]] = []
    for fold in (0, 1):
        local = naive.replace(tzinfo=zone, fold=fold)
        utc = local.astimezone(timezone.utc)
        back = utc.astimezone(zone)
        if back.replace(tzinfo=None) != naive:
            continue
        offset_seconds = int(local.utcoffset().total_seconds())
        if all(existing[0] != utc for existing in found):
            found.append((utc, offset_seconds))
    return tuple(found)


def _gregorian_jdn(value: date) -> int:
    """Gregorian civil date to integer Julian Day Number at noon."""
    a = (14 - value.month) // 12
    y = value.year + 4800 - a
    m = value.month + 12 * a - 3
    return value.day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def _day_pillar(value: date) -> str:
    """Sexagenary day: (JDN + 49) mod 60.

    Cross-checked against the independent sxtwl implementation in the vector
    tests. This is a deterministic calendrical index, not a prediction.
    """
    index = (_gregorian_jdn(value) + 49) % 60
    return HEAVENLY_STEMS[index % 10] + EARTHLY_BRANCHES[index % 12]


def _hour_pillar(day_pillar_value: str, hour: int) -> str:
    """Hour branch plus the five-rat (五鼠遁) hour-stem rule."""
    branch_index = ((hour + 1) // 2) % 12
    day_stem_index = HEAVENLY_STEMS.index(day_pillar_value[0])
    stem_index = ((day_stem_index % 5) * 2 + branch_index) % 10
    return HEAVENLY_STEMS[stem_index] + EARTHLY_BRANCHES[branch_index]


def _resolved(value: str) -> PillarState:
    return PillarState("resolved", value)


def _candidate_state(values: list[str]) -> PillarState:
    unique = list(dict.fromkeys(values))
    if len(unique) == 1:
        return _resolved(unique[0])
    return PillarState("uncertain", None, tuple(unique))


def _guarded_dates(term: JieTerm, zone: ZoneInfo) -> set[date]:
    """Local dates whose instants overlap the term's credible interval."""
    first = (term.utc - _GUARD).astimezone(zone).date()
    last = (term.utc + _GUARD).astimezone(zone).date()
    span = (last - first).days
    return {first + timedelta(days=offset) for offset in range(span + 1)}


def _first_valid_utc_on_date(value: date, zone: ZoneInfo) -> datetime | None:
    """Find a real occurrence on a local civil date (handles skipped dates)."""
    for minutes in range(24 * 60):
        naive = datetime(value.year, value.month, value.day) + timedelta(minutes=minutes)
        candidates = _local_minute_candidates(naive, zone)
        if candidates:
            return candidates[0][0]
    return None


def _has_reachable_late_zi(value: date, zone: ZoneInfo) -> bool:
    """Whether any local wall time in 23:00..23:59 exists on this date."""
    base = datetime(value.year, value.month, value.day, 23, 0)
    return any(_local_minute_candidates(base + timedelta(minutes=m), zone) for m in range(60))


def _term_warning(terms: list[JieTerm], *, unknown_time: bool) -> BaziWarning | None:
    if not terms:
        return None
    names = "、".join(term.name for term in terms)
    affected: list[str] = []
    for term in terms:
        if term.name == "立春":
            affected.append("year")
        affected.append("month")
    ordered_affected = tuple(name for name in PILLAR_NAMES if name in affected)
    if unknown_time:
        message = (
            f"未知具体时刻的出生日期与「{names}」交节安全窗口重叠；"
            "年/月柱按受影响的柱返回候选，不擅自选定。"
        )
    else:
        message = (
            f"输入的分钟与「{names}」交节安全窗口重叠（±{TERM_GUARD_SECONDS} 秒）；"
            "相关年/月柱返回候选，不擅自选定。"
        )
    return BaziWarning("SOLAR_TERM_BOUNDARY_WINDOW", message, ordered_affected)


def _year_month_states(
    base_ym: tuple[str, str],
    critical_terms: list[JieTerm],
) -> tuple[PillarState, PillarState]:
    year_values: list[str] = []
    month_values: list[str] = []
    for term in critical_terms:
        before, after = pillar_before_after(term)
        if term.name == "立春":
            year_values.extend([before[0], after[0]])
        month_values.extend([before[1], after[1]])

    year_state = _candidate_state(year_values) if year_values else _resolved(base_ym[0])
    month_state = _candidate_state(month_values) if month_values else _resolved(base_ym[1])
    return year_state, month_state


def calculate_four_pillars(inp: BirthInput) -> BaziResult:
    """Calculate the four pillars or raise ``BaziInputError``.

    Deterministic and side-effect free: no clock, randomness, network, file
    writes, database or model call occurs. All ambiguous output is explicit.
    """
    local_date, zone, utc_candidates = _validate_and_resolve(inp)
    warnings: list[BaziWarning] = []
    unknown_time = inp.hour is None
    nearby = nearby_jie_terms(local_date.year)

    if unknown_time:
        # D-07: consider every possible civil time on this local date.
        critical_terms = sorted(
            [term for term in nearby if local_date in _guarded_dates(term, zone)],
            key=lambda item: item.utc,
        )
        if critical_terms:
            # Both sides of the predicted boundary occur on the same local
            # date, so year/month candidates are genuinely possible values.
            base_ym = pillar_before_after(critical_terms[0])[0]
        else:
            representative = _first_valid_utc_on_date(local_date, zone)
            if representative is None:
                raise BaziInputError(
                    "NON_EXISTENT_LOCAL_DATE",
                    "this local civil date does not exist in the timezone (skipped date)",
                    field="date",
                )
            base_ym = year_month_at_utc(representative)
        year_state, month_state = _year_month_states(base_ym, critical_terms)
        boundary_warning = _term_warning(critical_terms, unknown_time=True)
        if boundary_warning is not None:
            warnings.append(boundary_warning)

        # Under the approved 23:00 zi-chu day change, an unknown time may lie
        # before or after 23:00 on *every* ordinary date. Do not invent noon.
        day_values = [_day_pillar(local_date)]
        if _has_reachable_late_zi(local_date, zone):
            day_values.append(_day_pillar(local_date + timedelta(days=1)))
        day_state = _candidate_state(day_values)
        if day_state.status == "uncertain":
            warnings.append(
                BaziWarning(
                    "DAY_PILLAR_UNCERTAIN",
                    "时辰未知且采用默认子初 23:00 换日；日柱可能为当日或次日，故不擅自选定。",
                    ("day",),
                )
            )
        hour_state = PillarState("unknown", None)
        warnings.append(
            BaziWarning(
                "HOUR_PILLAR_UNKNOWN",
                "时辰未知，不生成时柱。",
                ("hour",),
            )
        )
    else:
        utc = utc_candidates[0]
        minute_start = utc
        minute_end = utc + _ONE_MINUTE
        critical_terms = sorted(
            [
                term
                for term in nearby
                # The actual birth minute interval and the credible term
                # interval overlap => order cannot be determined safely.
                if minute_start < term.utc + _GUARD and minute_end > term.utc - _GUARD
            ],
            key=lambda item: item.utc,
        )
        base_ym = year_month_at_utc(utc)
        year_state, month_state = _year_month_states(base_ym, critical_terms)
        boundary_warning = _term_warning(critical_terms, unknown_time=False)
        if boundary_warning is not None:
            warnings.append(boundary_warning)

        effective_day_date = local_date + timedelta(days=1) if inp.hour >= 23 else local_date
        day_value = _day_pillar(effective_day_date)
        day_state = _resolved(day_value)
        hour_state = _resolved(_hour_pillar(day_value, inp.hour))

    pillars = {"year": year_state, "month": month_state, "day": day_state, "hour": hour_state}
    status = "complete" if all(state.status == "resolved" for state in pillars.values()) else "partial"
    result = BaziResult(
        status=status,
        input=inp,
        pillars=pillars,
        warnings=tuple(warnings),
        result_hash="",
    )
    payload_without_hash = result.to_dict(include_hash=False)
    return replace(result, result_hash=compute_result_hash(payload_without_hash))


def verify_result_hash(result: BaziResult) -> bool:
    """Recompute the canonical hash; used by tests and future persistence."""
    payload = result.to_dict(include_hash=False)
    return compute_result_hash(payload) == result.result_hash
