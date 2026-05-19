"""Tests for dora_roi_validator.cli."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dora_roi_validator.cli import main


def _write_register(tmp_path: Path, rows: str) -> Path:
    p = tmp_path / "register.csv"
    p.write_text(
        "entity_lei,third_party_lei,contract_reference,contract_start_date,ict_service_type,parent_undertaking_lei\n"
        + rows,
        encoding="utf-8",
    )
    return p


def test_check_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p = _write_register(
        tmp_path,
        "529900T8BM49AURSDO55,INR2EJN1ERAN0W5ZP974,CR-001,2024-01-15,S01,\n",
    )
    rc = main(["check", str(p)])
    assert rc == 0
    out = capsys.readouterr().out
    assert '"passed": true' in out


def test_check_fails_on_bad_lei(tmp_path: Path) -> None:
    p = _write_register(
        tmp_path,
        "not-an-lei,INR2EJN1ERAN0W5ZP974,CR-001,2024-01-15,S01,\n",
    )
    rc = main(["check", str(p)])
    assert rc == 1


def test_check_writes_json_output(tmp_path: Path) -> None:
    p = _write_register(
        tmp_path,
        "529900T8BM49AURSDO55,INR2EJN1ERAN0W5ZP974,CR-001,2024-01-15,S01,\n",
    )
    out = tmp_path / "report.json"
    rc = main(["check", str(p), "--output", str(out)])
    assert rc == 0
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["passed"] is True


def test_check_writes_md_report(tmp_path: Path) -> None:
    p = _write_register(
        tmp_path,
        "bad-lei,INR2EJN1ERAN0W5ZP974,CR-001,2024-01-15,S01,\n",
    )
    md = tmp_path / "report.md"
    rc = main(["check", str(p), "--report-md", str(md)])
    assert rc == 1
    text = md.read_text(encoding="utf-8")
    assert "FAIL" in text
    assert "v0001_lei_format" in text


def test_check_nonexistent_file(tmp_path: Path) -> None:
    rc = main(["check", str(tmp_path / "nope.csv")])
    assert rc == 2


def test_unsupported_rule_set(tmp_path: Path) -> None:
    p = _write_register(tmp_path, "")
    with pytest.raises(SystemExit):
        main(["check", str(p), "--rule-set", "2025"])
