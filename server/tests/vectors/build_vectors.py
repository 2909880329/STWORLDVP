"""Build the reviewed PoC-01 fixture set from the independent sxtwl oracle.

This script is intentionally separate from the production package. It records
expected values; the production engine must never be used to generate its own
expected answers. Run from the repository root with the project venv:

    python server/tests/vectors/build_vectors.py
"""

from __future__ import annotations

import importlib.metadata
import json
import sys
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
TESTS_DIR = THIS_DIR.parent
sys.path.insert(0, str(TESTS_DIR))

import reference_oracle as oracle  # noqa: E402


def known(
    vector_id: str,
    category: str,
    description: str,
    year: int,
    month: int,
    day: int,
    timezone: str,
    hour: int,
    minute: int,
    utc_offset_minutes: int | None = None,
) -> dict:
    input_dict = {
        "year": year, "month": month, "day": day, "timezone": timezone,
        "hour": hour, "minute": minute,
    }
    if utc_offset_minutes is not None:
        input_dict["utc_offset_minutes"] = utc_offset_minutes
    expected = oracle.oracle_known(input_dict)
    expected["warning_codes"] = sorted(expected["warning_codes"])
    return {"id": vector_id, "category": category, "description": description, "input": input_dict, "expected": expected}


def unknown(vector_id: str, description: str, year: int, month: int, day: int, timezone: str) -> dict:
    input_dict = {"year": year, "month": month, "day": day, "timezone": timezone}
    expected = oracle.oracle_unknown(input_dict)
    expected["warning_codes"] = sorted(expected["warning_codes"])
    return {"id": vector_id, "category": "unknown_time", "description": description, "input": input_dict, "expected": expected}


def rejected(
    vector_id: str,
    category: str,
    description: str,
    error_code: str,
    input_dict: dict,
) -> dict:
    return {"id": vector_id, "category": category, "description": description, "input": input_dict, "expected": {"error_code": error_code}}


def build() -> dict:
    vectors: list[dict] = []

    # ---- Normal / seasonal / range / timezone cases -----------------------
    vectors += [
        known("N01", "normal", "上海春季普通日期", 2024, 4, 15, "Asia/Shanghai", 12, 0),
        known("N02", "normal", "上海夏季普通日期", 2024, 7, 1, "Asia/Shanghai", 8, 30),
        known("N03", "normal", "上海秋季普通日期", 2024, 10, 15, "Asia/Shanghai", 18, 45),
        known("N04", "normal", "上海冬季普通日期", 2025, 1, 15, "Asia/Shanghai", 6, 15),
        known("N05", "leap_year", "合法闰日 2024-02-29", 2024, 2, 29, "Asia/Shanghai", 12, 0),
        known("N06", "range_boundary", "支持范围起点 1900-01-01 00:00", 1900, 1, 1, "Asia/Shanghai", 0, 0),
        known("N07", "range_boundary", "支持范围终点 2100-12-31 23:59", 2100, 12, 31, "Asia/Shanghai", 23, 59),
        known("N08", "timezone", "同一 UTC 瞬间：上海 10:00 的当地民用时", 2024, 4, 15, "Asia/Shanghai", 10, 0),
        known("N09", "timezone", "同一 UTC 瞬间：纽约前一日 22:00 的当地民用时", 2024, 4, 14, "America/New_York", 22, 0),
        known("N10", "timezone", "半小时偏移时区 Asia/Kolkata", 2024, 4, 15, "Asia/Kolkata", 12, 0),
        known("N11", "timezone", "45 分钟偏移时区 Pacific/Chatham", 2024, 4, 15, "Pacific/Chatham", 12, 0),
        known("N12", "timezone", "中国历史夏令时年份 Asia/Shanghai 1988-07-15", 1988, 7, 15, "Asia/Shanghai", 12, 0),
    ]

    # ---- Solar-term guard boundaries: LiChun and JingZhe ------------------
    vectors += [
        known("B01", "solar_term_boundary", "2024 立春：两个实现的安全窗口之前 16:23", 2024, 2, 4, "Asia/Shanghai", 16, 23),
        known("B02", "solar_term_boundary", "2024 立春：安全窗口首分钟 16:25", 2024, 2, 4, "Asia/Shanghai", 16, 25),
        known("B03", "solar_term_boundary", "2024 立春：两种历法均落在该分钟的 16:27", 2024, 2, 4, "Asia/Shanghai", 16, 27),
        known("B04", "solar_term_boundary", "2024 立春：两个实现共同的临界区间 16:28", 2024, 2, 4, "Asia/Shanghai", 16, 28),
        known("B05", "solar_term_boundary", "2024 立春：安全窗口后 16:30", 2024, 2, 4, "Asia/Shanghai", 16, 30),
        known("B06", "solar_term_boundary", "2024 惊蛰：安全窗口前 10:19（仅月柱受影响）", 2024, 3, 5, "Asia/Shanghai", 10, 19),
        known("B07", "solar_term_boundary", "2024 惊蛰：安全窗口内 10:22（年柱仍确定）", 2024, 3, 5, "Asia/Shanghai", 10, 22),
        known("B08", "solar_term_boundary", "2024 惊蛰：安全窗口后 10:25", 2024, 3, 5, "Asia/Shanghai", 10, 25),
        known("B09", "solar_term_boundary_timezone", "纽约时区 2024 立春前 03:23 EST", 2024, 2, 4, "America/New_York", 3, 23, -300),
        known("B10", "solar_term_boundary_timezone", "纽约时区 2024 立春安全窗口内 03:27 EST", 2024, 2, 4, "America/New_York", 3, 27, -300),
        known("B11", "solar_term_boundary_timezone", "纽约时区 2024 立春后 03:30 EST", 2024, 2, 4, "America/New_York", 3, 30, -300),
        known("B12", "solar_term_near_midnight", "2083 立春跨午夜：两个实现的安全窗口之前 02-03 23:54", 2083, 2, 3, "Asia/Shanghai", 23, 54),
        known("B13", "solar_term_near_midnight", "2083 立春跨午夜：临界区间末段 02-03 23:59", 2083, 2, 3, "Asia/Shanghai", 23, 59),
        known("B14", "solar_term_near_midnight", "2083 立春跨午夜：次日 00:01 已出安全窗口", 2083, 2, 4, "Asia/Shanghai", 0, 1),
    ]

    # ---- 23:00 zi-chu day boundary and hour-stem rule ---------------------
    vectors += [
        known("Z01", "zi_boundary", "2024-02-04 22:59 日柱仍属当日", 2024, 2, 4, "Asia/Shanghai", 22, 59),
        known("Z02", "zi_boundary", "2024-02-04 23:00 日柱换到次日", 2024, 2, 4, "Asia/Shanghai", 23, 0),
        known("Z03", "zi_boundary", "2024-02-05 00:00 与前一晚 23:00 日/时柱一致", 2024, 2, 5, "Asia/Shanghai", 0, 0),
        known("Z04", "zi_boundary", "月末 2024-03-31 23:59 跨日", 2024, 3, 31, "Asia/Shanghai", 23, 59),
        known("Z05", "zi_boundary", "月初 2024-04-01 00:00 跨日", 2024, 4, 1, "Asia/Shanghai", 0, 0),
    ]

    # ---- Unknown-time semantics (D-07) ------------------------------------
    vectors += [
        unknown("U01", "普通日期未知时间：年月确定、日柱两候选、时柱 unknown", 2024, 4, 15, "Asia/Shanghai"),
        unknown("U02", "立春当日未知时间：年/月/日柱均有候选、时柱 unknown", 2024, 2, 4, "Asia/Shanghai"),
        unknown("U03", "惊蛰当日未知时间：年柱确定、月/日柱候选、时柱 unknown", 2024, 3, 5, "Asia/Shanghai"),
        unknown("U04", "纽约普通日期未知时间", 2024, 6, 15, "America/New_York"),
        unknown("U05", "纽约春季跳时日期未知时间：不产生不存在时刻", 2024, 3, 10, "America/New_York"),
        unknown("U06", "纽约秋季回拨日期未知时间", 2024, 11, 3, "America/New_York"),
        unknown("U07", "2083 立春跨午夜前一日未知时间：受安全窗口影响", 2083, 2, 3, "Asia/Shanghai"),
        unknown("U08", "冬至是气不是节令边界：未知时间不应误标年/月柱", 2024, 12, 21, "Asia/Shanghai"),
        unknown("U09", "支持范围终点未知时间：次日日柱候选仍可计算", 2100, 12, 31, "Asia/Shanghai"),
        unknown("U10", "支持范围起点未知时间", 1900, 1, 1, "Asia/Shanghai"),
        unknown("U11", "Pacific/Apia 跳过日之后的日期未知时间", 2011, 12, 31, "Pacific/Apia"),
    ]

    # ---- DST / offset handling ---------------------------------------------
    vectors += [
        known("T03", "dst", "纽约回拨日 01:30 指定 EDT（-240）", 2024, 11, 3, "America/New_York", 1, 30, -240),
        known("T04", "dst", "纽约回拨日 01:30 指定 EST（-300）", 2024, 11, 3, "America/New_York", 1, 30, -300),
    ]
    vectors += [
        rejected("T01", "dst_reject", "纽约春季跳时 02:30 不存在", "NON_EXISTENT_LOCAL_TIME",
                 {"year": 2024, "month": 3, "day": 10, "timezone": "America/New_York", "hour": 2, "minute": 30}),
        rejected("T02", "dst_reject", "纽约回拨日 01:30 未给 UTC 偏移，无法消歧", "AMBIGUOUS_LOCAL_TIME",
                 {"year": 2024, "month": 11, "day": 3, "timezone": "America/New_York", "hour": 1, "minute": 30}),
        rejected("T05", "offset_reject", "纽约回拨日 01:30 给出不存在的 UTC 偏移 -360", "UTC_OFFSET_MISMATCH",
                 {"year": 2024, "month": 11, "day": 3, "timezone": "America/New_York", "hour": 1, "minute": 30, "utc_offset_minutes": -360}),
        rejected("T06", "offset_reject", "上海普通时间错误给出 UTC 偏移 0", "UTC_OFFSET_MISMATCH",
                 {"year": 2024, "month": 4, "day": 15, "timezone": "Asia/Shanghai", "hour": 12, "minute": 0, "utc_offset_minutes": 0}),
        rejected("T07", "offset_reject", "未知时间时不应提供 UTC 偏移", "UTC_OFFSET_NOT_ALLOWED_WHEN_TIME_UNKNOWN",
                 {"year": 2024, "month": 4, "day": 15, "timezone": "Asia/Shanghai", "utc_offset_minutes": 480}),
    ]

    # ---- Input rejection cases ---------------------------------------------
    simple = lambda **kw: {"timezone": "Asia/Shanghai", **kw}
    invalid_cases = [
        ("I01", "非闰年 2023-02-29", "INVALID_DATE", simple(year=2023, month=2, day=29, hour=12, minute=0)),
        ("I02", "非法日期 2024-02-30", "INVALID_DATE", simple(year=2024, month=2, day=30, hour=12, minute=0)),
        ("I03", "非法月份 2024-13-01", "INVALID_DATE", simple(year=2024, month=13, day=1, hour=12, minute=0)),
        ("I04", "只给了小时而未给分钟", "INVALID_TIME", simple(year=2024, month=1, day=1, hour=12)),
        ("I05", "非法时间 24:00", "INVALID_TIME", simple(year=2024, month=1, day=1, hour=24, minute=0)),
        ("I06", "不存在的 IANA 时区", "INVALID_TIMEZONE", {"year": 2024, "month": 1, "day": 1, "timezone": "Not/AZone", "hour": 12, "minute": 0}),
        ("I07", "早于支持范围的 1899-12-31 23:59", "OUT_OF_SUPPORTED_RANGE", simple(year=1899, month=12, day=31, hour=23, minute=59)),
        ("I08", "晚于支持范围的 2101-01-01 00:00", "OUT_OF_SUPPORTED_RANGE", simple(year=2101, month=1, day=1, hour=0, minute=0)),
        ("I09", "Pacific/Apia 被跳过的本地日期未知时间", "NON_EXISTENT_LOCAL_DATE", {"year": 2011, "month": 12, "day": 30, "timezone": "Pacific/Apia"}),
        ("I10", "空白时区名", "INVALID_TIMEZONE", {"year": 2024, "month": 1, "day": 1, "timezone": "", "hour": 12, "minute": 0}),
        ("I11", "分钟为 -1", "INVALID_TIME", simple(year=2024, month=1, day=1, hour=12, minute=-1)),
    ]
    for vid, description, code, payload in invalid_cases:
        vectors.append(rejected(vid, "invalid_input", description, code, payload))

    ids = [item["id"] for item in vectors]
    if len(ids) != len(set(ids)):
        raise AssertionError("duplicate vector ids")
    return {
        "schema_version": "1.0",
        "generated_on": "2026-12-29",
        "purpose": "PoC-01 independent four-pillar expected vectors; never generated by the system under test.",
        "provenance": {
            "oracle": "sxtwl==2.0.7",
            "oracle_license_metadata": "BSD (metadata only; complete license text not found in sdist; dev/test oracle only, not shipped)",
            "generator": "server/tests/vectors/build_vectors.py + server/tests/reference_oracle.py",
            "production_library": "lunar-python==1.5.1",
            "rules": "year LiChun; month 12 Jie; day 23:00 zi-chu rollover; hour five-rat rule; guard window 120 seconds",
            "production_code_imported_by_generator": False,
        },
        "vectors": vectors,
    }


if __name__ == "__main__":
    output = THIS_DIR / "four_pillars_vectors.json"
    result = build()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {output} with {len(result['vectors'])} vectors using sxtwl {importlib.metadata.version('sxtwl')}")
