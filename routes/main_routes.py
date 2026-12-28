"""Main landing page, operational dashboard, and health check routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template

from models.comparison_model import ComparisonModel
from models.configuration_model import ConfigurationModel
from services.environment_service import EnvironmentService

main_bp = Blueprint("main", __name__)


SAMPLE_PRESETS = [
    {
        "id": "dev_vs_prod",
        "title": "Development (JSON) vs Production (YAML)",
        "subtitle": "Cross-format drift, hardcoded keys, debug flag, and port type mismatch.",
        "base_file": "development.json",
        "target_file": "production.yaml",
    },
    {
        "id": "staging_vs_prod",
        "title": "Staging (YAML) vs Production (YAML)",
        "subtitle": "Pre-release parity check: SSL downgrade, wildcard CORS, missing timeouts.",
        "base_file": "staging.yaml",
        "target_file": "production.yaml",
    },
    {
        "id": "ini_dev_vs_prod",
        "title": "Development (INI) vs Production (INI)",
        "subtitle": "Worker INI comparison with missing timeouts and token externalization.",
        "base_file": "development.ini",
        "target_file": "production.ini",
    },
]


@main_bp.route("/")
def index():
    """Render the ConfigWatch overview and quick-compare launchpad."""
    stats = ComparisonModel.get_dashboard_stats()
    environments = EnvironmentService.list_environments()
    recent_comparisons = ComparisonModel.list_all(limit=5)
    configs = ConfigurationModel.list_all()
    return render_template(
        "index.html",
        stats=stats,
        environments=environments,
        recent_comparisons=recent_comparisons,
        configs=configs,
        sample_presets=SAMPLE_PRESETS,
    )


@main_bp.route("/dashboard")
def dashboard():
    """Render the engineering telemetry dashboard with drift and risk charts."""
    stats = ComparisonModel.get_dashboard_stats()
    environments = EnvironmentService.list_environments()
    recent_comparisons = ComparisonModel.list_all(limit=8)
    high_risk_findings = [
        f
        for f in ComparisonModel.list_findings(category="security")
        if str(f.get("severity", "")).lower() in {"critical", "high"}
    ][:8]

    latest = ComparisonModel.get_latest()
    section_breakdown = latest["result"].get("section_breakdown", {}) if latest else {}

    chart_payload = {
        "drift_totals": {
            "missing": stats.get("total_missing", 0),
            "changed": stats.get("total_changed", 0),
            "extra": stats.get("total_extra", 0),
            "type_changes": stats.get("total_type_changes", 0),
        },
        "risk_trend": [
            {
                "label": f"#{c['id']} {c['target_label'].split('(')[0].strip()}",
                "risk_score": c["risk_score"],
                "drift_score": c["drift_score"],
            }
            for c in reversed(recent_comparisons[:6])
        ],
        "section_breakdown": section_breakdown,
    }

    return render_template(
        "dashboard.html",
        stats=stats,
        environments=environments,
        recent_comparisons=recent_comparisons,
        high_risk_findings=high_risk_findings,
        latest_comparison=latest,
        chart_payload=chart_payload,
    )


@main_bp.route("/api/dashboard-stats")
def api_dashboard_stats():
    """Return JSON aggregate metrics for client charts and checks."""
    stats = ComparisonModel.get_dashboard_stats()
    recent = ComparisonModel.list_all(limit=6)
    return jsonify({"stats": stats, "recent_comparisons": recent})


@main_bp.route("/health")
def health():
    """Local health probe endpoint."""
    return jsonify({"status": "ok", "service": "ConfigWatch", "mode": "local"})
