"""Severity-weighted configuration drift analytics and section hotspot scoring."""

from __future__ import annotations

from typing import Any

CATEGORY_WEIGHTS = {
    "missing": 3.0,
    "type_change": 2.5,
    "changed": 1.5,
    "extra": 1.0,
}


def compute_weighted_drift_index(summary: dict[str, Any]) -> dict[str, Any]:
    """Compute weighted drift index across missing, type_change, changed, and extra keys."""
    missing = int(summary.get("missing_count", 0))
    type_chg = int(summary.get("type_change_count", 0))
    changed = int(summary.get("changed_count", 0))
    extra = int(summary.get("extra_count", 0))
    total_unique = int(summary.get("total_unique_keys", 0))
    if total_unique <= 0:
        return {"weighted_index": 0.0, "drift_band": "Aligned", "total_unique_keys": 0}

    weighted_points = (
        missing * CATEGORY_WEIGHTS["missing"]
        + type_chg * CATEGORY_WEIGHTS["type_change"]
        + changed * CATEGORY_WEIGHTS["changed"]
        + extra * CATEGORY_WEIGHTS["extra"]
    )
    weighted_index = round(min(100.0, (weighted_points / (total_unique * 3.0)) * 100.0), 1)
    band = "Critical" if weighted_index >= 50.0 else ("Elevated" if weighted_index >= 20.0 else "Controlled")
    return {"weighted_index": weighted_index, "drift_band": band, "total_unique_keys": total_unique}
