"""Pinned solar-term and year/month adapter around lunar-python 1.5.1.

Only this adapter knows library-specific details. It returns timezone-aware UTC
instants and never reads the server's local clock or timezone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from lunar_python import LunarYear, Solar

from .constants import JIE_TERM_INDICES

# lunar-python's ShouXing helper expresses term instants in fixed Beijing
# standard time (UTC+08:00), including when Beijing observed DST historically.
# Do not replace this with ZoneInfo("Asia/Shanghai"): that would shift the
# declared instant during China's 1986-1991 DST years.
BEIJING_FIXED = timezone(timedelta(hours=8), name="UTC+08:00")

_JD_UNIX_EPOCH = 2440587.5
_UNIX_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class JieTerm:
    """One of the twelve JIE in a Gregorian year, as an absolute instant."""

    name: str
    solar_year: int
    utc: datetime


def _jd_to_utc(jd: float) -> datetime:
    """Convert lunar-python's Beijing-wall-clock pseudo-JD to a UTC instant."""
    wall_clock = _UNIX_EPOCH.replace(tzinfo=None) + timedelta(days=jd - _JD_UNIX_EPOCH)
    return wall_clock.replace(tzinfo=BEIJING_FIXED).astimezone(timezone.utc)


@lru_cache(maxsize=None)
def jie_terms_for_solar_year(year: int) -> tuple[JieTerm, ...]:
    """Return the twelve JIE of a solar year in chronological order.

    The adapter uses the pinned library's public table accessor. The raw JD
    table keeps sub-second precision; its display helper rounds to seconds.
    """
    raw = LunarYear.fromYear(year).getJieQiJulianDays()
    result = tuple(JieTerm(name, year, _jd_to_utc(raw[index])) for name, index in JIE_TERM_INDICES)
    ordered = tuple(sorted(result, key=lambda item: item.utc))
    if len(ordered) != 12 or len({item.name for item in ordered}) != 12:
        raise RuntimeError(f"Unexpected JIE table shape for {year}")
    return ordered


def nearby_jie_terms(year: int) -> tuple[JieTerm, ...]:
    """All JIE for adjacent solar years, so timezone edges find their boundary."""
    return (
        jie_terms_for_solar_year(year - 1)
        + jie_terms_for_solar_year(year)
        + jie_terms_for_solar_year(year + 1)
    )


def year_month_at_utc(instant: datetime) -> tuple[str, str]:
    """Return (year pillar, month pillar) at an absolute UTC instant.

    Year/month are determined by the absolute solar-term instant. The library
    is fed the corresponding fixed-UTC+8 wall clock, while day/hour are handled
    elsewhere from the user's actual local civil clock.
    """
    if instant.tzinfo is None:
        raise ValueError("instant must be timezone-aware")
    beijing = instant.astimezone(BEIJING_FIXED)
    solar = Solar.fromYmdHms(
        beijing.year,
        beijing.month,
        beijing.day,
        beijing.hour,
        beijing.minute,
        beijing.second,
    )
    eight_char = solar.getLunar().getEightChar()
    # Year/month are unaffected by sect, but setting it explicitly avoids
    # silently relying on the EightChar day-rollover default.
    eight_char.setSect(1)
    return eight_char.getYear(), eight_char.getMonth()


def pillar_before_after(term: JieTerm) -> tuple[tuple[str, str], tuple[str, str]]:
    """Values safely on either side of the predicted term instant."""
    one_minute = timedelta(seconds=60)
    return year_month_at_utc(term.utc - one_minute), year_month_at_utc(term.utc + one_minute)
