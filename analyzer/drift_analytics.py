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


def classify_drift_exposure_band(weighted_index: float, security_count: int) -> dict[str, str]:
    """Classify combined drift index and security findings count into exposure badge."""
    if security_count > 0 or float(weighted_index) >= 50.0:
        return {"band": "High Exposure", "tone": "terracotta"}
    if float(weighted_index) >= 20.0:
        return {"band": "Moderate Drift", "tone": "amber"}
    return {"band": "Aligned", "tone": "sage"}


def rank_drifting_sections(section_breakdown: dict[str, Any]) -> list[dict[str, Any]]:
    """Order configuration sections by descending difference totals cleanly."""
    rows: list[dict[str, Any]] = []
    for section, counts in (section_breakdown or {}).items():
        missing = int(counts.get("missing", 0))
        changed = int(counts.get("changed", 0))
        extra = int(counts.get("extra", 0))
        type_chg = int(counts.get("type_change", 0))
        total = int(counts.get("total", missing + changed + extra + type_chg))
        pressure = round(
            missing * CATEGORY_WEIGHTS["missing"]
            + type_chg * CATEGORY_WEIGHTS["type_change"]
            + changed * CATEGORY_WEIGHTS["changed"]
            + extra * CATEGORY_WEIGHTS["extra"],
            1,
        )
        rows.append(
            {
                "section": section,
                "total": total,
                "missing": missing,
                "changed": changed,
                "extra": extra,
                "type_change": type_chg,
                "pressure": pressure,
            }
        )
    return sorted(rows, key=lambda r: (-r["pressure"], -r["total"], r["section"]))


def count_critical_drift_items(comparison_result: dict[str, Any]) -> int:
    """Count security and environment findings tagged critical or high."""
    analysis = comparison_result.get("analysis", {})
    all_f = [*analysis.get("security_findings", []), *analysis.get("environment_findings", [])]
    return sum(1 for f in all_f if str(f.get("severity", "")).lower() in {"critical", "high"})


def summarize_comparison_drift_analytics(comparison: dict[str, Any]) -> dict[str, Any]:
    """Assemble weighted drift index, hotspots, and exposure band for a comparison record."""
    result = comparison.get("result", {})
    summary = result.get("summary", {})
    weighted = compute_weighted_drift_index(summary)
    hotspots = rank_drifting_sections(result.get("section_breakdown", {}))
    sec_cnt = len(result.get("analysis", {}).get("security_findings", []))
    return {
        "comparison_id": comparison.get("id"),
        "title": comparison.get("title", ""),
        "weighted_drift": weighted,
        "exposure": classify_drift_exposure_band(weighted["weighted_index"], sec_cnt),
        "hotspots": hotspots[:5],
        "high_or_critical_findings": count_critical_drift_items(result),
    }


def summarize_workspace_drift(comparisons: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate weighted drift analytics across stored workspace comparisons."""
    if not comparisons:
        return {"evaluated_runs": 0, "average_weighted_index": 0.0, "high_exposure_runs": 0}
    items = [summarize_comparison_drift_analytics(c) for c in comparisons]
    avg_idx = round(sum(i["weighted_drift"]["weighted_index"] for i in items) / len(items), 1)
    high_cnt = sum(1 for i in items if i["exposure"]["band"] == "High Exposure")
    return {"evaluated_runs": len(items), "average_weighted_index": avg_idx, "high_exposure_runs": high_cnt}


def format_hotspot_headline(hotspots: list[dict[str, Any]]) -> str:
    """Render concise top section hotspot summary line."""
    if not hotspots:
        return "Zero drifting configuration sections."
    top = ", ".join(f"{h['section']} ({h['total']} diffs)" for h in hotspots[:3])
    return f"Top drifting sections: {top}"
