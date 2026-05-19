"""Tests for dora_roi_validator.checks."""

from __future__ import annotations

import pytest

from dora_roi_validator.checks import Severity, run_all_checks


VALID_ROW = {
    "entity_lei": "529900T8BM49AURSDO55",
    "third_party_lei": "INR2EJN1ERAN0W5ZP974",
    "contract_reference": "CR-2025-001",
    "contract_start_date": "2024-01-15",
    "ict_service_type": "S01",
    "parent_undertaking_lei": "",
}


def test_valid_row_passes() -> None:
    result = run_all_checks([VALID_ROW])
    assert result.passed
    assert result.rows_checked == 1
    assert result.errors == []


def test_invalid_lei_format_caught() -> None:
    row = VALID_ROW | {"entity_lei": "not-an-lei"}
    result = run_all_checks([row])
    assert not result.passed
    assert any(e.rule_id == "v0001_lei_format" for e in result.errors)


def test_short_lei_caught() -> None:
    row = VALID_ROW | {"entity_lei": "5299"}
    result = run_all_checks([row])
    assert not result.passed
    assert any(e.rule_id == "v0001_lei_format" for e in result.errors)


def test_mandatory_field_missing() -> None:
    row = VALID_ROW | {"contract_reference": ""}
    result = run_all_checks([row])
    assert not result.passed
    assert any(e.rule_id == "v0002_mandatory_field" and e.field == "contract_reference" for e in result.errors)


def test_parent_equals_entity_caught() -> None:
    row = VALID_ROW | {"parent_undertaking_lei": VALID_ROW["entity_lei"]}
    result = run_all_checks([row])
    assert not result.passed
    assert any(e.rule_id == "v0007_parent_link" for e in result.errors)


def test_empty_parent_undertaking_allowed() -> None:
    """Entities without a parent undertaking leave the field empty."""
    row = VALID_ROW | {"parent_undertaking_lei": ""}
    result = run_all_checks([row])
    # entity_lei == "" check on parent shouldn't fire when parent is empty
    assert not any(e.rule_id == "v0007_parent_link" for e in result.errors)


def test_unsupported_rule_set_rejects() -> None:
    with pytest.raises(ValueError, match="Unsupported rule_set"):
        run_all_checks([VALID_ROW], rule_set="2025")


def test_multiple_rows_all_checked() -> None:
    rows = [VALID_ROW, VALID_ROW | {"entity_lei": "bad"}, VALID_ROW]
    result = run_all_checks(rows)
    assert result.rows_checked == 3
    assert not result.passed
    # only the bad row fires
    assert {e.row_index for e in result.errors} == {2}


def test_severity_split() -> None:
    """Errors go to errors, warnings to warnings."""
    row = VALID_ROW | {"entity_lei": "bad"}
    result = run_all_checks([row])
    for e in result.errors:
        assert e.severity == Severity.ERROR
    for w in result.warnings:
        assert w.severity == Severity.WARNING


def test_as_dict_serializable() -> None:
    import json
    row = VALID_ROW | {"entity_lei": "bad"}
    result = run_all_checks([row])
    d = result.as_dict()
    json.dumps(d)  # must not raise
    assert d["passed"] is False
    assert d["error_count"] >= 1
