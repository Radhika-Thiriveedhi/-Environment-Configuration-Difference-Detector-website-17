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

from urllib.parse import urlparse


def is_safe_redirect_url(target: str) -> bool:
    """Validate that a redirect destination stays strictly on local origin."""
    cleaned = (target or "").strip()
    if not cleaned or cleaned.startswith("//") or "\\" in cleaned:
        return False
    parsed = urlparse(cleaned)
    return not parsed.scheme and not parsed.netloc and cleaned.startswith("/")


def audit_runtime_config(config_obj) -> dict[str, Any]:
    """Summarize Flask runtime security settings without exposing secret values."""
    secret = str(config_obj.get("SECRET_KEY", ""))
    weak = len(secret) < 20 or "local-dev" in secret or "test-key" in secret
    return {
        "httponly_cookie": bool(config_obj.get("SESSION_COOKIE_HTTPONLY", False)),
        "samesite": str(config_obj.get("SESSION_COOKIE_SAMESITE", "")),
        "testing": bool(config_obj.get("TESTING", False)),
        "max_content_mb": round(int(config_obj.get("MAX_CONTENT_LENGTH", 0)) / (1024 * 1024), 2),
        "weak_secret_warning": weak,
    }
