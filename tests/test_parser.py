"""Tests for dora_roi_validator.parser."""

from __future__ import annotations

from pathlib import Path

import pytest

from dora_roi_validator.parser import parse_register


def test_parse_register_basic(tmp_path: Path) -> None:
    p = tmp_path / "register.csv"
    p.write_text(
        "entity_lei,third_party_lei,contract_reference\n"
        "529900T8BM49AURSDO55,INR2EJN1ERAN0W5ZP974,CR-001\n",
        encoding="utf-8",
    )
    rows = parse_register(p)
    assert len(rows) == 1
    assert rows[0]["entity_lei"] == "529900T8BM49AURSDO55"


def test_parse_register_empty(tmp_path: Path) -> None:
    p = tmp_path / "register.csv"
    p.write_text("entity_lei,third_party_lei\n", encoding="utf-8")
    rows = parse_register(p)
    assert rows == []


def test_parse_register_missing_file() -> None:
    with pytest.raises(FileNotFoundError):
        parse_register("/nonexistent/path/register.csv")
