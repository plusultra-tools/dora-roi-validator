"""dora-roi-validator: DORA Register of Information data-quality preflight."""

__version__ = "0.0.1"

from dora_roi_validator.checks import (
    CheckResult,
    Severity,
    ValidationError,
    run_all_checks,
)
from dora_roi_validator.parser import parse_register

__all__ = [
    "CheckResult",
    "Severity",
    "ValidationError",
    "run_all_checks",
    "parse_register",
    "__version__",
]
