"""Versioned constants for the PoC-01 four-pillar calculation."""

from __future__ import annotations

SUPPORTED_YEAR_MIN = 1900
SUPPORTED_YEAR_MAX = 2100

# These versions are part of every result and must be bumped when rules change.
RULE_VERSION = "bazi-four-pillars-rule-v1.0.0"
ALGORITHM_VERSION = "taoistworld-bazi-poc-1.0.0"
RESULT_SCHEMA_VERSION = "taoistworld.bazi.poc.result.v1"

SOLAR_TERM_LIBRARY = "lunar-python==1.5.1"
TZ_DATA_DISTRIBUTION = "tzdata==2026.6"

# D-08 safety margin. The bound is calibrated against the independent oracle:
# max observed Jie instant difference over 1900..2100 is about 54.2 seconds.
# 120 seconds is more than twice that observed bound and keeps minute-level
# classifications on the safe side rather than silently choosing a side.
TERM_GUARD_SECONDS = 120

# Only the twelve JIE (month-commencing solar terms) affect year/month pillars.
# Each tuple is (name, index in LunarYear.getJieQiJulianDays()).
JIE_TERM_INDICES: tuple[tuple[str, int], ...] = (
    ("小寒", 2),
    ("立春", 4),
    ("惊蛰", 6),
    ("清明", 8),
    ("立夏", 10),
    ("芒种", 12),
    ("小暑", 14),
    ("立秋", 16),
    ("白露", 18),
    ("寒露", 20),
    ("立冬", 22),
    ("大雪", 24),
)

HEAVENLY_STEMS = "甲乙丙丁戊己庚辛壬癸"
EARTHLY_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
PILLAR_NAMES = ("year", "month", "day", "hour")
