"""Golden-vector checks for PoC-01.

Expected values come from server/tests/reference_oracle.py (sxtwl 2.0.7), not
from the implementation under test. Each case also checks the canonical hash.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from taoistworld.domain.bazi import BaziInputError, BirthInput, calculate_four_pillars, verify_result_hash
from taoistworld.domain.bazi.constants import ALGORITHM_VERSION, RULE_VERSION, TERM_GUARD_SECONDS
from taoistworld.domain.bazi.models import compute_result_hash

VECTOR_FILE = Path(__file__).resolve().parent / "vectors" / "four_pillars_vectors.json"
DATA = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
VECTORS = DATA["vectors"]


def actual_dict(result) -> dict:
    return {
        "status": result.status,
        "pillars": {name: result.pillars[name].to_dict() for name in ("year", "month", "day", "hour")},
        "warning_codes": sorted(warning.code for warning in result.warnings),
    }


@pytest.mark.parametrize("vector", VECTORS, ids=[vector["id"] for vector in VECTORS])
def test_independent_vector(vector):
    inp = BirthInput(**vector["input"])
    expected = vector["expected"]
    if "error_code" in expected:
        with pytest.raises(BaziInputError) as caught:
            calculate_four_pillars(inp)
        assert caught.value.code == expected["error_code"]
        return

    result = calculate_four_pillars(inp)
    assert actual_dict(result) == expected
    assert verify_result_hash(result)

    payload = result.to_dict()
    saved_hash = payload.pop("result_hash")
    assert saved_hash == result.result_hash
    assert compute_result_hash(payload) == saved_hash
    assert result.to_dict() == json.loads(result.canonical_json())
    assert result.versions["rule_version"] == RULE_VERSION
    assert result.versions["algorithm_version"] == ALGORITHM_VERSION
    assert result.versions["term_guard_seconds"] == TERM_GUARD_SECONDS
    assert payload["versions"] == result.versions


def test_vector_file_has_independent_provenance_and_coverage():
    assert DATA["provenance"]["production_code_imported_by_generator"] is False
    assert DATA["provenance"]["oracle"] == "sxtwl==2.0.7"
    assert len(VECTORS) == 60
    assert len({vector["id"] for vector in VECTORS}) == len(VECTORS)
    categories = {vector["category"] for vector in VECTORS}
    for expected_category in (
        "normal", "leap_year", "range_boundary", "timezone", "solar_term_boundary",
        "solar_term_boundary_timezone", "solar_term_near_midnight", "zi_boundary",
        "unknown_time", "dst", "dst_reject", "offset_reject", "invalid_input",
    ):
        assert expected_category in categories
    # D-08 safety bound is part of the provenance: max observed divergence
    # between the pinned implementations is under 60 seconds, the guard is 120.
    assert TERM_GUARD_SECONDS == 120


def test_production_source_never_imports_test_oracle_or_network():
    package = Path(__file__).resolve().parents[1] / "src" / "taoistworld" / "domain" / "bazi"
    source = "\n".join(path.read_text(encoding="utf-8") for path in sorted(package.glob("*.py")))
    for forbidden in ("import sxtwl", "from sxtwl", "reference_oracle", "import requests", "import httpx", "urllib"):
        assert forbidden not in source
