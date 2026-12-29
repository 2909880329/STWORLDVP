"""Property and boundary checks beyond the fixed oracle vectors."""

from __future__ import annotations

import socket
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

import reference_oracle as oracle
from taoistworld.domain.bazi import (
    BaziInputError,
    BirthInput,
    calculate_four_pillars,
    verify_result_hash,
)
from taoistworld.domain.bazi.constants import JIE_TERM_INDICES, TERM_GUARD_SECONDS
from taoistworld.domain.bazi.terms import BEIJING_FIXED, jie_terms_for_solar_year

SHANGHAI = ZoneInfo("Asia/Shanghai")


def complete_or_safe_pillars(result) -> dict:
    return {name: state.to_dict() for name, state in result.pillars.items()}


def test_all_twelve_jie_produce_month_uncertainty_only_where_applicable():
    for term in jie_terms_for_solar_year(2024):
        local = term.utc.astimezone(SHANGHAI)
        result = calculate_four_pillars(
            BirthInput(local.year, local.month, local.day, "Asia/Shanghai", local.hour, local.minute)
        )
        assert result.pillars["month"].status == "uncertain", term.name
        assert len(result.pillars["month"].candidates) == 2
        if term.name == "立春":
            assert result.pillars["year"].status == "uncertain"
        else:
            assert result.pillars["year"].status == "resolved", term.name
        assert "SOLAR_TERM_BOUNDARY_WINDOW" in {warning.code for warning in result.warnings}
        assert result.status == "partial"


def test_guarded_minutes_around_lichun_are_explicitly_uncertain():
    # lunar-python predicts 2024 LiChun at 16:27:06.83 UTC+8. With the approved
    # 120-second safety guard, minutes 16:25..16:29 overlap the credible window.
    before = calculate_four_pillars(BirthInput(2024, 2, 4, "Asia/Shanghai", 16, 24))
    assert before.pillars["year"].value == "癸卯"
    assert before.pillars["month"].value == "乙丑"
    assert before.status == "complete"
    for minute in range(25, 30):
        result = calculate_four_pillars(BirthInput(2024, 2, 4, "Asia/Shanghai", 16, minute))
        assert result.status == "partial", minute
        assert result.pillars["year"].candidates == ("癸卯", "甲辰")
        assert result.pillars["month"].candidates == ("乙丑", "丙寅")
        assert result.pillars["year"].value is None
        assert result.pillars["month"].value is None
        assert result.pillars["day"].value == "戊戌"
        assert result.pillars["hour"].value == "庚申"
        assert [warning.code for warning in result.warnings] == ["SOLAR_TERM_BOUNDARY_WINDOW"]
    after = calculate_four_pillars(BirthInput(2024, 2, 4, "Asia/Shanghai", 16, 30))
    assert after.status == "complete"
    assert after.pillars["year"].value == "甲辰"
    assert after.pillars["month"].value == "丙寅"


def test_guard_window_can_cross_midnight_without_choosing_a_year():
    # lunar-python predicts 2083 LiChun at 2083-02-03 23:58:22.43 UTC+8.
    before = calculate_four_pillars(BirthInput(2083, 2, 3, "Asia/Shanghai", 23, 55))
    assert before.status == "complete"
    assert before.pillars["year"].value == "壬寅"
    uncertain = [
        (2, 3, 23, 56), (2, 3, 23, 57), (2, 3, 23, 59),
        (2, 4, 0, 0),
    ]
    for month, day, hour, minute in uncertain:
        result = calculate_four_pillars(BirthInput(2083, month, day, "Asia/Shanghai", hour, minute))
        assert result.pillars["year"].status == "uncertain", (month, day, hour, minute)
        assert result.pillars["year"].candidates == ("壬寅", "癸卯")
        assert result.pillars["month"].candidates == ("癸丑", "甲寅")
    after = calculate_four_pillars(BirthInput(2083, 2, 4, "Asia/Shanghai", 0, 1))
    assert after.status == "complete"
    assert after.pillars["year"].value == "癸卯"
    assert after.pillars["month"].value == "甲寅"


def test_unknown_time_on_midnight_guard_date_is_not_falsely_resolved():
    result = calculate_four_pillars(BirthInput(2083, 2, 4, "Asia/Shanghai"))
    assert result.pillars["year"].status == "uncertain"
    assert result.pillars["month"].status == "uncertain"
    assert result.pillars["day"].status == "uncertain"
    assert result.pillars["hour"].status == "unknown"
    assert set(result.pillars["year"].candidates) == {"壬寅", "癸卯"}
    assert {warning.code for warning in result.warnings} == {
        "SOLAR_TERM_BOUNDARY_WINDOW", "DAY_PILLAR_UNCERTAIN", "HOUR_PILLAR_UNKNOWN"
    }


def test_all_23_hour_rollover_and_hour_stem_states_match_oracle():
    value_date = date(2024, 6, 15)
    for hour in range(24):
        result = calculate_four_pillars(BirthInput(2024, 6, 15, "Asia/Shanghai", hour, 30))
        assert result.pillars["day"].value == oracle.oracle_day_pillar(value_date, hour=hour), hour
        assert result.pillars["hour"].value == oracle.oracle_hour_pillar(value_date, hour), hour
    late_prev = calculate_four_pillars(BirthInput(2024, 6, 15, "Asia/Shanghai", 23, 0))
    early_next = calculate_four_pillars(BirthInput(2024, 6, 16, "Asia/Shanghai", 0, 0))
    assert late_prev.pillars["day"].value == early_next.pillars["day"].value
    assert late_prev.pillars["hour"].value == early_next.pillars["hour"].value


def test_calendar_and_hour_formula_over_the_supported_range():
    current = date(1900, 1, 1)
    last = date(2100, 12, 31)
    checked = 0
    while current <= last:
        result = calculate_four_pillars(
            BirthInput(current.year, current.month, current.day, "Asia/Shanghai", 12, 0)
        )
        assert result.pillars["day"].value == oracle.oracle_day_pillar(current, hour=12), current
        assert result.pillars["hour"].value == oracle.oracle_hour_pillar(current, 12), current
        checked += 1
        current += timedelta(days=53)
    assert checked > 1300


def test_quarterly_samples_across_1900_to_2100_match_oracle():
    checked = 0
    for year in range(1900, 2101):
        for month in (1, 4, 7, 10):
            inp = {"year": year, "month": month, "day": 15, "timezone": "Asia/Shanghai", "hour": 12, "minute": 0}
            result = calculate_four_pillars(BirthInput(**inp))
            expected = oracle.oracle_known(inp)
            assert result.status == expected["status"], inp
            assert {name: state.to_dict() for name, state in result.pillars.items()} == expected["pillars"], inp
            assert sorted(w.code for w in result.warnings) == sorted(expected["warning_codes"]), inp
            checked += 1
    assert checked == 201 * 4


def test_jie_instants_from_pinned_library_and_independent_oracle_agree_within_guard():
    checked = 0
    max_difference = 0.0
    for year in range(1900, 2101):
        oracle_terms = oracle.oracle_jie_for_gregorian_year(year)
        production_terms = jie_terms_for_solar_year(year)
        assert [term.name for term in production_terms] == [term.name for term in oracle_terms]
        for ours, theirs in zip(production_terms, oracle_terms, strict=True):
            difference = abs((ours.utc - theirs.utc).total_seconds())
            max_difference = max(max_difference, difference)
            assert difference < TERM_GUARD_SECONDS, (year, ours.name, difference)
            checked += 1
    assert checked == 201 * len(JIE_TERM_INDICES) == 2412
    assert max_difference < 60.0


def test_unknown_time_on_dst_skipped_or_repeated_dates_matches_independent_expectation():
    for timezone_name, year, month, day in (
        ("America/New_York", 2024, 3, 10),
        ("America/New_York", 2024, 11, 3),
        ("Pacific/Apia", 2011, 12, 31),
        ("Europe/London", 2024, 3, 31),
        ("Australia/Sydney", 2024, 4, 7),
    ):
        inp = {"year": year, "month": month, "day": day, "timezone": timezone_name}
        result = calculate_four_pillars(BirthInput(**inp))
        expected = oracle.oracle_unknown(inp)
        assert result.status == expected["status"]
        assert complete_or_safe_pillars(result) == expected["pillars"]
        assert sorted(w.code for w in result.warnings) == sorted(expected["warning_codes"])


def test_reproducible_hash_and_network_isolation():
    inp = BirthInput(2024, 4, 15, "Asia/Shanghai", 12, 0)
    first = calculate_four_pillars(inp)
    with patch.object(socket, "socket", side_effect=AssertionError("network access attempted")):
        second = calculate_four_pillars(inp)
    assert first == second
    assert first.canonical_json() == second.canonical_json()
    assert verify_result_hash(first)
    assert first.result_hash == second.result_hash
    # The hash covers canonical content but cannot include itself.
    without_hash = first.to_dict()
    saved = without_hash.pop("result_hash")
    from taoistworld.domain.bazi.models import compute_result_hash
    assert compute_result_hash(without_hash) == saved


def test_bad_or_noncanonical_timezone_inputs_are_rejected():
    for bad in ("../Asia/Shanghai", "Asia/NoSuchPlace", " "):
        with pytest.raises(BaziInputError) as caught:
            calculate_four_pillars(BirthInput(2024, 1, 1, bad, 12, 0))
        assert caught.value.code == "INVALID_TIMEZONE", bad


def test_offset_seconds_historical_zone_can_be_used_without_offset():
    # Asia/Shanghai had a +08:05:43 local-mean offset before standardisation.
    # An unambiguous input must remain usable without forcing a minute offset.
    result = calculate_four_pillars(BirthInput(1900, 1, 1, "Asia/Shanghai", 12, 0))
    assert result.status == "complete"
    local = datetime(1900, 1, 1, 12, 0, tzinfo=SHANGHAI)
    assert local.utcoffset() == timedelta(hours=8, minutes=5, seconds=43)
    oracle_result = oracle.oracle_known(
        {"year": 1900, "month": 1, "day": 1, "timezone": "Asia/Shanghai", "hour": 12, "minute": 0}
    )
    assert complete_or_safe_pillars(result) == oracle_result["pillars"]
