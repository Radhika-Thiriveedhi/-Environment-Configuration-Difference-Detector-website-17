"""General formatting and helper utilities for ConfigWatch."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any


SEVERITY_ORDER = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
    "info": 0,
}


def utc_now_iso() -> str:
    """Return current UTC timestamp as an ISO-8601 string without microseconds."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def format_timestamp(iso_value: str | None) -> str:
    """Format an ISO timestamp into a concise human-readable UTC string."""
    if not iso_value:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_value.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return iso_value


def format_bytes(num_bytes: int | None) -> str:
    """Format byte size into human-readable units."""
    if num_bytes is None:
        return "0 B"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{num_bytes} B"


def slugify(text: str) -> str:
    """Convert an environment or file label to a clean URL-safe slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return cleaned or "environment"


def truncate_text(value: Any, max_len: int = 80) -> str:
    """Convert a value to compact single-line text capped at max_len characters."""
    text = format_value_preview(value)
    if len(text) <= max_len:
        return text
    return f"{text[: max_len - 1]}…"


def format_value_preview(value: Any) -> str:
    """Render any config scalar or collection into a readable string."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def severity_rank(severity: str) -> int:
    """Return numeric sort weight for a severity label."""
    return SEVERITY_ORDER.get(str(severity).lower(), 0)
