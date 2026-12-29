"""Produce a machine-readable PoC-01 audit of Jie times across 1900..2100.

Run from the project virtual environment, e.g.:
    python server/tests/audit_term_agreement.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
SERVER_DIR = THIS_DIR.parent
ROOT = SERVER_DIR.parent
sys.path.insert(0, str(SERVER_DIR / "src"))
sys.path.insert(0, str(THIS_DIR))

import reference_oracle as oracle  # noqa: E402
from taoistworld.domain.bazi.constants import TERM_GUARD_SECONDS  # noqa: E402
from taoistworld.domain.bazi.terms import jie_terms_for_solar_year  # noqa: E402

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def minute_bin(value) -> int:
    return int((value - EPOCH).total_seconds() // 60)


def main() -> None:
    differences = []
    largest = []
    minute_bin_differences = 0
    total = 0
    missing = 0
    by_year = {}
    for year in range(1900, 2101):
        ours = jie_terms_for_solar_year(year)
        theirs = oracle.oracle_jie_for_gregorian_year(year)
        if len(ours) != 12 or len(theirs) != 12:
            missing += 1
            continue
        for a, b in zip(ours, theirs):
            if a.name != b.name:
                raise AssertionError(f"name mismatch {year}: {a.name} != {b.name}")
            diff = abs((a.utc - b.utc).total_seconds())
            differences.append(diff)
            by_year[year] = max(by_year.get(year, 0.0), diff)
            if minute_bin(a.utc) != minute_bin(b.utc):
                minute_bin_differences += 1
            largest.append(
                {
                    "year": year,
                    "term": a.name,
                    "lunar_python_utc": a.utc.isoformat(timespec="seconds"),
                    "sxtwl_utc": b.utc.isoformat(timespec="seconds"),
                    "abs_diff_seconds": round(diff, 6),
                }
            )
            total += 1
    largest.sort(key=lambda item: item["abs_diff_seconds"], reverse=True)
    output = {
        "generated_on": "2026-12-29",
        "purpose": "PoC-01 public term-adapter vs independent sxtwl oracle; not a product-acceptance result.",
        "range_years_inclusive": [1900, 2100],
        "years_checked": 201,
        "expected_terms": 201 * 12,
        "compared_terms": total,
        "missing_or_malformed_years": missing,
        "max_abs_difference_seconds": round(max(differences), 6),
        "mean_abs_difference_seconds": round(sum(differences) / len(differences), 6),
        "difference_over_60_seconds": sum(1 for item in differences if item > 60),
        "minute_bin_differences": minute_bin_differences,
        "guard_seconds": TERM_GUARD_SECONDS,
        "all_differences_within_guard": max(differences) < TERM_GUARD_SECONDS,
        "interpretation": (
            "Two pinned independent astronomical-calendar implementations agree on all 2412 Jie names/order, "
            "but their predicted instants differ. Therefore minutes inside a safety guard around either "
            "predicted instant are explicitly uncertain; definite results are only outside the guard."
        ),
        "largest_10_differences": largest[:10],
        "yearly_max_difference_seconds": {str(year): round(value, 6) for year, value in by_year.items()},
    }
    destination = ROOT / "docs" / "verification" / "poc-01-term-audit.json"
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(destination)
    for key in (
        "expected_terms", "compared_terms", "missing_or_malformed_years",
        "max_abs_difference_seconds", "mean_abs_difference_seconds",
        "difference_over_60_seconds", "minute_bin_differences", "guard_seconds", "all_differences_within_guard",
    ):
        print(f"{key}={output[key]}")


if __name__ == "__main__":
    main()
