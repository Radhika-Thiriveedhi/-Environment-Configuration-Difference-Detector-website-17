"""Engine diagnostics summarizing supported formats, environment posture, and upload caps."""

from __future__ import annotations

from typing import Any


def summarize_engine_capabilities(config_obj) -> dict[str, Any]:
    """Return sorted supported config formats and runtime limits."""
    exts = sorted(str(e).lower() for e in config_obj.get("ALLOWED_EXTENSIONS", []))
    tiers = [code for code, _ in config_obj.get("ENVIRONMENT_TIERS", [])]
    return {
        "supported_formats": exts,
        "environment_tiers": tiers,
        "max_upload_mb": round(int(config_obj.get("MAX_CONTENT_LENGTH", 0)) / (1024 * 1024), 2),
    }


def summarize_drift_totals(comparison_result: dict[str, Any]) -> dict[str, Any]:
    """Summarize total differences and affected config sections from a comparison payload."""
    summary = comparison_result.get("summary", {})
    breakdown = comparison_result.get("section_breakdown", {})
    active_sections = sorted(k for k, v in breakdown.items() if int(v.get("total", 0)) > 0)
    return {
        "total_differences": int(summary.get("total_differences", 0)),
        "drift_score": float(summary.get("drift_score", 0.0)),
        "affected_sections": active_sections,
        "affected_section_count": len(active_sections),
    }
