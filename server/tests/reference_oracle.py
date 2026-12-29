"""Independent four-pillar oracle for PoC-01 tests (sxtwl 2.0.7).

This module deliberately does NOT import TaoistWorld production code. It is a
developmental verification oracle only and is not a runtime dependency. sxtwl
is built from a separate C++ implementation of the ShouXing astronomical
calendar; lunar-python is the production candidate being checked.

Oracle-specific handling:
* sxtwl's day-level getYearGZ()/getMonthGZ() switch at day boundaries, so they
  are NOT used at term minutes. We derive the year/month pillar from sxtwl's
  full-precision Jie JD instants and the standard sexagenary/month-stem rules.
* For 23:xx, sxtwl.getHourGZ(23) already uses the next day's stem for the 子 hour.
  Its getDayGZ() still names the civil date, so the 23:00 day rollover is
  applied explicitly when choosing the day pillar.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import sxtwl

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
BEIJING_FIXED = timezone(timedelta(hours=8))

JIE_NAME_BY_JQ_INDEX = {
    1: "小寒", 3: "立春", 5: "惊蛰", 7: "清明", 9: "立夏", 11: "芒种",
    13: "小暑", 15: "立秋", 17: "白露", 19: "寒露", 21: "立冬", 23: "大雪",
}
JIE_BRANCH = {
    "立春": 2, "惊蛰": 3, "清明": 4, "立夏": 5, "芒种": 6, "小暑": 7,
    "立秋": 8, "白露": 9, "寒露": 10, "立冬": 11, "大雪": 0, "小寒": 1,
}
_UNIX_EPOCH_JD = 2440587.5
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class OracleTerm:
    name: str
    utc: datetime


def _jd_to_utc(jd: float) -> datetime:
    # The JD from the ShouXing-derived implementations is a Beijing wall-clock
    # pseudo-JD. Attach fixed UTC+8, then convert to the actual UTC instant.
    wall = (_EPOCH.replace(tzinfo=None) + timedelta(days=jd - _UNIX_EPOCH_JD))
    return wall.replace(tzinfo=BEIJING_FIXED).astimezone(timezone.utc)


@lru_cache(maxsize=None)
def _terms_from_sxtwl_call(year: int) -> tuple[OracleTerm, ...]:
    result: list[OracleTerm] = []
    for item in sxtwl.getJieQiByYear(year):
        if item.jqIndex in JIE_NAME_BY_JQ_INDEX:
            result.append(OracleTerm(JIE_NAME_BY_JQ_INDEX[item.jqIndex], _jd_to_utc(item.jd)))
    return tuple(sorted(result, key=lambda item: item.utc))


@lru_cache(maxsize=None)
def all_oracle_jie(year: int) -> tuple[OracleTerm, ...]:
    """Every JIE around a Gregorian year, deduplicated by UTC instant."""
    combined = list(_terms_from_sxtwl_call(year - 1)) + list(_terms_from_sxtwl_call(year)) + list(_terms_from_sxtwl_call(year + 1))
    unique = {term.utc: term for term in combined}
    return tuple(unique[key] for key in sorted(unique))


@lru_cache(maxsize=None)
def oracle_jie_for_gregorian_year(year: int) -> tuple[OracleTerm, ...]:
    """The twelve JIE whose Beijing-local Gregorian dates fall in ``year``."""
    selected = [term for term in all_oracle_jie(year) if term.utc.astimezone(BEIJING_FIXED).year == year]
    unique = {term.utc: term for term in selected}
    ordered = tuple(unique[key] for key in sorted(unique))
    if len(ordered) != 12:
        raise AssertionError(f"Oracle expected 12 JIE in {year}, got {len(ordered)}")
    return ordered


def oracle_year_month(instant: datetime) -> tuple[str, str]:
    """Year/month pillars from sxtwl full-precision instants, independent code."""
    if instant.tzinfo is None:
        raise ValueError("instant must be timezone-aware")
    beijing = instant.astimezone(BEIJING_FIXED)
    terms = all_oracle_jie(beijing.year)
    past = [term for term in terms if term.utc <= instant]
    lichun_terms = [term for term in past if term.name == "立春"]
    if not lichun_terms:
        raise AssertionError("Oracle term history does not reach a preceding LiChun")
    lichun = lichun_terms[-1]
    solar_year = lichun.utc.astimezone(BEIJING_FIXED).year
    year_idx = (solar_year - 4) % 60
    year_pillar = GAN[year_idx % 10] + ZHI[year_idx % 12]
    latest_jie = past[-1]
    branch_index = JIE_BRANCH[latest_jie.name]
    offset_from_yin = (branch_index - 2) % 12
    year_stem = GAN.index(year_pillar[0])
    first_month_stem = ((year_stem % 5) * 2 + 2) % 10
    month_stem = (first_month_stem + offset_from_yin) % 10
    month_pillar = GAN[month_stem] + ZHI[branch_index]
    return year_pillar, month_pillar


def oracle_day_pillar(local_date: date, *, hour: int | None = None) -> str:
    day = sxtwl.fromSolar(local_date.year, local_date.month, local_date.day)
    if hour is not None and hour >= 23:
        day = day.after(1)
    gz = day.getDayGZ()
    return GAN[gz.tg] + ZHI[gz.dz]


def oracle_hour_pillar(local_date: date, hour: int) -> str:
    # sxtwl's default getHourGZ(hour) already supplies the next day's stem for
    # the late 子 hour at 23:xx, matching the approved 23:00 rollover rule.
    day = sxtwl.fromSolar(local_date.year, local_date.month, local_date.day)
    gz = day.getHourGZ(hour)
    return GAN[gz.tg] + ZHI[gz.dz]


def _valid_utc_occurrences_with_offsets(naive: datetime, tz: ZoneInfo) -> list[tuple[datetime, int]]:
    result: list[tuple[datetime, int]] = []
    for fold in (0, 1):
        local = naive.replace(tzinfo=tz, fold=fold)
        utc = local.astimezone(timezone.utc)
        if utc.astimezone(tz).replace(tzinfo=None) != naive:
            continue
        offset_seconds = int(local.utcoffset().total_seconds())
        if all(existing[0] != utc for existing in result):
            result.append((utc, offset_seconds))
    return result


def oracle_known(input_dict: dict, *, guard_seconds: int = 120) -> dict:
    """Resolve a known-minute input using the oracle or flag guard-window cases.

    This helper is used only to create/check test fixtures. For uncertain
    minutes it returns both before/after candidate values from sxtwl's instant.
    """
    year, month, day = input_dict["year"], input_dict["month"], input_dict["day"]
    hour, minute = input_dict["hour"], input_dict["minute"]
    tz = ZoneInfo(input_dict["timezone"])
    naive = datetime(year, month, day, hour, minute)
    candidates = _valid_utc_occurrences_with_offsets(naive, tz)
    if not candidates:
        raise ValueError("ORACLE_NON_EXISTENT_LOCAL_TIME")
    if input_dict.get("utc_offset_minutes") is not None:
        wanted = input_dict["utc_offset_minutes"] * 60
        candidates = [item for item in candidates if item[1] == wanted]
    if len(candidates) != 1:
        raise AssertionError("Oracle known helper expects one unambiguous/offset-selected instant")
    instant = candidates[0][0]
    minute_start, minute_end = instant, instant + timedelta(seconds=60)
    guard = timedelta(seconds=guard_seconds)
    boundary_terms = []
    for term in all_oracle_jie((instant.astimezone(BEIJING_FIXED)).year):
        if minute_start < term.utc + guard and minute_end > term.utc - guard:
            boundary_terms.append(term)
    local_date = date(year, month, day)
    day_value = oracle_day_pillar(local_date, hour=hour)
    hour_value = oracle_hour_pillar(local_date, hour)
    base_year, base_month = oracle_year_month(instant)
    expected: dict = {
        "status": "complete" if not boundary_terms else "partial",
        "pillars": {
            "year": {"status": "resolved", "value": base_year, "candidates": []},
            "month": {"status": "resolved", "value": base_month, "candidates": []},
            "day": {"status": "resolved", "value": day_value, "candidates": []},
            "hour": {"status": "resolved", "value": hour_value, "candidates": []},
        },
        "warning_codes": [],
    }
    if boundary_terms:
        year_values: list[str] = []
        month_values: list[str] = []
        for term in boundary_terms:
            before = oracle_year_month(term.utc - timedelta(seconds=60))
            after = oracle_year_month(term.utc + timedelta(seconds=60))
            if term.name == "立春":
                year_values.extend([before[0], after[0]])
            month_values.extend([before[1], after[1]])
        if year_values:
            expected["pillars"]["year"] = {"status": "uncertain", "value": None, "candidates": list(dict.fromkeys(year_values))}
        expected["pillars"]["month"] = {"status": "uncertain", "value": None, "candidates": list(dict.fromkeys(month_values))}
        expected["warning_codes"] = ["SOLAR_TERM_BOUNDARY_WINDOW"]
    return expected


def oracle_unknown(input_dict: dict, *, guard_seconds: int = 120) -> dict:
    """Independent D-07 expectation for a date with no supplied time."""
    local_date = date(input_dict["year"], input_dict["month"], input_dict["day"])
    tz = ZoneInfo(input_dict["timezone"])
    guard = timedelta(seconds=guard_seconds)
    representative = None
    has_late_zi = False
    for minute_of_day in range(24 * 60):
        naive = datetime(local_date.year, local_date.month, local_date.day) + timedelta(minutes=minute_of_day)
        occurrences = _valid_utc_occurrences_with_offsets(naive, tz)
        if occurrences and representative is None:
            representative = occurrences[0][0]
        if minute_of_day >= 23 * 60 and occurrences:
            has_late_zi = True
    if representative is None:
        raise ValueError("NON_EXISTENT_LOCAL_DATE")
    assert representative is not None
    nearby_years = range(local_date.year - 2, local_date.year + 3)
    all_terms = []
    for candidate_year in nearby_years:
        all_terms.extend(all_oracle_jie(candidate_year))
    unique_terms = {term.utc: term for term in all_terms}
    critical_terms = []
    for term in sorted(unique_terms.values(), key=lambda item: item.utc):
        first = (term.utc - guard).astimezone(tz).date()
        last = (term.utc + guard).astimezone(tz).date()
        if first <= local_date <= last:
            critical_terms.append(term)
    base_year, base_month = oracle_year_month(representative)
    pillars: dict[str, dict] = {
        "year": {"status": "resolved", "value": base_year, "candidates": []},
        "month": {"status": "resolved", "value": base_month, "candidates": []},
        "day": {"status": "resolved", "value": oracle_day_pillar(local_date), "candidates": []},
        "hour": {"status": "unknown", "value": None, "candidates": []},
    }
    warning_codes = ["HOUR_PILLAR_UNKNOWN"]
    if has_late_zi:
        next_day = oracle_day_pillar(local_date + timedelta(days=1))
        if next_day != oracle_day_pillar(local_date):
            pillars["day"] = {
                "status": "uncertain", "value": None,
                "candidates": [oracle_day_pillar(local_date), next_day],
            }
            warning_codes.append("DAY_PILLAR_UNCERTAIN")
    if critical_terms:
        year_values: list[str] = []
        month_values: list[str] = []
        for term in critical_terms:
            before = oracle_year_month(term.utc - timedelta(seconds=60))
            after = oracle_year_month(term.utc + timedelta(seconds=60))
            if term.name == "立春":
                year_values.extend([before[0], after[0]])
            month_values.extend([before[1], after[1]])
        if year_values:
            pillars["year"] = {"status": "uncertain", "value": None, "candidates": list(dict.fromkeys(year_values))}
        pillars["month"] = {"status": "uncertain", "value": None, "candidates": list(dict.fromkeys(month_values))}
        warning_codes.append("SOLAR_TERM_BOUNDARY_WINDOW")
    status = "complete" if all(item["status"] == "resolved" for item in pillars.values()) else "partial"
    return {"status": status, "pillars": pillars, "warning_codes": warning_codes}
