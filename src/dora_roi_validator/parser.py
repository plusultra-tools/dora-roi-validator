"""Parser for DORA RoI xBRL-CSV input files.

xBRL-CSV format per EBA RoI 2026 specification. v0.0.1 ships a thin CSV reader
that handles the common case (header row + data rows, comma-separated). Full
xBRL-CSV (with template URI + parameter resolution per OASIS spec) is a v0.1.0
target.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def parse_register(path: str | Path) -> list[dict[str, Any]]:
    """Parse an RoI xBRL-CSV file into a list of row dicts.

    Args:
        path: filesystem path to the .csv file.

    Returns:
        List of dicts, one per row, with column headers as keys.
        Empty list if the file has only a header row (or is empty).

    Raises:
        FileNotFoundError: if path does not exist.
        ValueError: if the file is not parseable as CSV.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Register file not found: {p}")

    with p.open(encoding="utf-8-sig", newline="") as f:
        try:
            reader = csv.DictReader(f)
            return list(reader)
        except csv.Error as e:
            raise ValueError(f"Failed to parse {p} as CSV: {e}") from e
