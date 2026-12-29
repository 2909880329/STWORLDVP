"""Public PoC-01 four-pillar domain interface."""

from .constants import ALGORITHM_VERSION, RULE_VERSION, SUPPORTED_YEAR_MAX, SUPPORTED_YEAR_MIN, TERM_GUARD_SECONDS
from .core import calculate_four_pillars, verify_result_hash
from .models import BaziInputError, BaziResult, BaziWarning, BirthInput, PillarState

__all__ = [
    "ALGORITHM_VERSION",
    "RULE_VERSION",
    "SUPPORTED_YEAR_MIN",
    "SUPPORTED_YEAR_MAX",
    "TERM_GUARD_SECONDS",
    "BaziInputError",
    "BaziResult",
    "BaziWarning",
    "BirthInput",
    "PillarState",
    "calculate_four_pillars",
    "verify_result_hash",
]
