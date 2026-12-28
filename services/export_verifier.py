"""Integrity checks for ConfigWatch exported PDF, CSV, and JSON audit reports."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def verify_export_file(path: str | Path) -> dict[str, Any]:
    """Validate exported artifact magic bytes, structure, and non-zero size."""
    p = Path(path)
    if not p.is_file():
        return {"exists": False, "valid": False, "format": p.suffix.lstrip(".").lower(), "size_bytes": 0}
    raw = p.read_bytes()
    ext = p.suffix.lstrip(".").lower()
    valid = False
    if ext == "pdf":
        valid = raw.startswith(b"%PDF-") and len(raw) > 200
    elif ext == "csv":
        with p.open("r", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        valid = len(rows) >= 2 and "key_path" in rows[0]
    elif ext == "json":
        payload = json.loads(raw.decode("utf-8"))
        valid = isinstance(payload, dict) and "comparison_id" in payload and "differences" in payload
    return {"exists": True, "valid": valid, "format": ext, "size_bytes": len(raw)}
