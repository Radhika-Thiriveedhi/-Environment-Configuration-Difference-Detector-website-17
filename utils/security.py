"""Security helper functions for file paths, hashes, and CSV export safety."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_resolve_path(base_dir: Path, filename: str) -> Path:
    """Resolve a filename inside base_dir and reject path traversal attempts."""
    base_resolved = Path(base_dir).resolve()
    target = (base_resolved / Path(filename).name).resolve()
    if target != base_resolved and base_resolved not in target.parents:
        raise ValueError("Unsafe file path detected.")
    return target


def compute_sha256(raw_bytes: bytes) -> str:
    """Compute SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(raw_bytes).hexdigest()


def sanitize_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula injection in exported CSV cells."""
    if not isinstance(value, str):
        return value
    if value.startswith(FORMULA_PREFIXES):
        return f"'{value}"
    return value
