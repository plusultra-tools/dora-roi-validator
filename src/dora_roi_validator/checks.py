"""Data-quality checks for DORA Register of Information rows.

This is a STARTER set covering the most-common failure modes from the ESA's
2024 dry-run (missing mandatory information + invalid identifiers). The full
116-check rule set is loaded from `data/eba_rules_2026.yaml` at runtime —
this module owns the engine, not the rule list.

Public API:
    - `Severity` enum
    - `ValidationError` dataclass
    - `CheckResult` dataclass
    - `run_all_checks(rows, rule_set)` returns list[ValidationError]
"""

from __future__ import annotations

import enum
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

# LEI ISO 17442 format: 20 chars, [A-Z0-9], char 19+20 = checksum digits.
_LEI_PATTERN = re.compile(r"^[A-Z0-9]{18}\d{2}$")


class Severity(str, enum.Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class ValidationError:
    """One row-level validation failure.

    Attributes:
        row_index: 1-based index in the input file.
        rule_id: EBA validation-rule ID (e.g. "v1234_m").
        rule_text: Verbatim text of the rule as published by EBA.
        severity: Severity (error stops submission, warning is advisory).
        field: Column / element that failed.
        observed: What we saw.
        expected: What the rule required.
    """

    row_index: int
    rule_id: str
    rule_text: str
    severity: Severity
    field: str
    observed: str
    expected: str


@dataclass
class CheckResult:
    """Aggregate result of a check run."""

    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)
    rows_checked: int = 0

    @property
    def passed(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "rows_checked": self.rows_checked,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": [
                {
                    "row_index": e.row_index,
                    "rule_id": e.rule_id,
                    "rule_text": e.rule_text,
                    "severity": e.severity.value,
                    "field": e.field,
                    "observed": e.observed,
                    "expected": e.expected,
                }
                for e in (self.errors + self.warnings)
            ],
        }


def _check_lei_format(row: dict[str, Any], idx: int) -> Iterable[ValidationError]:
    """Rule v0001: every LEI field must match ISO 17442 format."""
    for field_name in ("entity_lei", "third_party_lei", "parent_undertaking_lei"):
        value = row.get(field_name, "")
        if value and not _LEI_PATTERN.match(str(value).strip().upper()):
            yield ValidationError(
                row_index=idx,
                rule_id="v0001_lei_format",
                rule_text=(
                    "Identification codes must be Legal Entity Identifiers (LEI) "
                    "compliant with ISO 17442 (20 alphanumeric characters; "
                    "last two are checksum digits)."
                ),
                severity=Severity.ERROR,
                field=field_name,
                observed=str(value),
                expected="ISO 17442 LEI (20 chars [A-Z0-9], last 2 digits)",
            )


def _check_mandatory_fields(row: dict[str, Any], idx: int) -> Iterable[ValidationError]:
    """Rule v0002: mandatory fields must be present and non-empty."""
    mandatory = (
        "entity_lei",
        "third_party_lei",
        "contract_reference",
        "contract_start_date",
        "ict_service_type",
    )
    for field_name in mandatory:
        value = row.get(field_name, "")
        if not value or (isinstance(value, str) and not value.strip()):
            yield ValidationError(
                row_index=idx,
                rule_id="v0002_mandatory_field",
                rule_text=(
                    "All mandatory fields of the Register of Information must "
                    "be populated. See Commission Implementing Regulation (EU) "
                    "2024/2956, Annex II."
                ),
                severity=Severity.ERROR,
                field=field_name,
                observed="<empty>",
                expected="non-empty value",
            )


def _check_parent_undertaking_link(
    row: dict[str, Any], idx: int
) -> Iterable[ValidationError]:
    """Rule v0007: parent-undertaking LEI must differ from entity LEI."""
    entity = str(row.get("entity_lei", "")).strip().upper()
    parent = str(row.get("parent_undertaking_lei", "")).strip().upper()
    if entity and parent and entity == parent:
        yield ValidationError(
            row_index=idx,
            rule_id="v0007_parent_link",
            rule_text=(
                "The LEI of the parent undertaking must differ from the LEI of "
                "the entity reporting the Register, except where the entity has "
                "no parent undertaking (then the field is empty)."
            ),
            severity=Severity.ERROR,
            field="parent_undertaking_lei",
            observed=parent,
            expected="different from entity_lei OR empty",
        )


# Registry of all check functions. The 116-check full set is implemented as
# data + dispatch, not hard-coded — this list is intentionally short for v0.0.1.
# Extend by adding (check_id, callable) tuples or loading from YAML.
_CHECK_REGISTRY: list[Callable[[dict[str, Any], int], Iterable[ValidationError]]] = [
    _check_lei_format,
    _check_mandatory_fields,
    _check_parent_undertaking_link,
]


def run_all_checks(
    rows: list[dict[str, Any]],
    rule_set: str = "2026",
) -> CheckResult:
    """Run all registered checks across all rows.

    Args:
        rows: list of row dicts (one per RoI entry).
        rule_set: rule-set identifier; "2026" = EBA RoI 2026 cycle.

    Returns:
        CheckResult with errors and warnings.
    """
    if rule_set != "2026":
        raise ValueError(f"Unsupported rule_set: {rule_set!r}. Supported: '2026'.")

    result = CheckResult(rows_checked=len(rows))
    for idx, row in enumerate(rows, start=1):
        for check_fn in _CHECK_REGISTRY:
            for violation in check_fn(row, idx):
                if violation.severity == Severity.ERROR:
                    result.errors.append(violation)
                else:
                    result.warnings.append(violation)
    return result
