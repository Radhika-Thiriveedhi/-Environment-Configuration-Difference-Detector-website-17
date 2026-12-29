"""Read-only JSON REST endpoints for ConfigWatch diagnostics, comparisons, and analytics."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from models.comparison_model import ComparisonModel
from models.configuration_model import ConfigurationModel
from models.environment_model import EnvironmentModel
from utils.security import audit_runtime_config

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _load_comparison_or_404(comparison_id: int):
    comp = ComparisonModel.get_by_id(comparison_id)
    if not comp:
        return None, (jsonify({"ok": False, "error": "Comparison not found"}), 404)
    return comp, None


def _load_environment_or_404(env_id: int):
    env = EnvironmentModel.get_by_id(env_id)
    if not env:
        return None, (jsonify({"ok": False, "error": "Environment not found"}), 404)
    return env, None


@api_bp.route("/health")
def api_health():
    """Return engine health, active comparison totals, and security posture."""
    stats = ComparisonModel.get_dashboard_stats()
    return jsonify(
        {
            "ok": True,
            "service": "ConfigWatch",
            "mode": "local",
            "environment_count": len(EnvironmentModel.list_all()),
            "comparison_count": stats.get("total_comparisons", 0),
            "security": audit_runtime_config(current_app.config),
        }
    )


@api_bp.route("/environments")
def api_list_environments():
    """Return all registered deployment environments and active snapshot counts."""
    envs = EnvironmentModel.list_all()
    tier = request.args.get("tier", "").strip().lower()
    if tier:
        envs = [e for e in envs if str(e.get("tier", "")).lower() == tier]
    return jsonify({"ok": True, "count": len(envs), "environments": envs})


@api_bp.route("/environments/<int:env_id>/summary")
def api_environment_summary(env_id: int):
    """Return environment metadata alongside stored configuration snapshots."""
    env, err = _load_environment_or_404(env_id)
    if err is not None:
        return err
    configs = [
        {k: v for k, v in cfg.items() if k not in {"parsed_json", "parsed_data"}}
        for cfg in ConfigurationModel.list_all(environment_id=env_id)
    ]
    return jsonify({"ok": True, "environment": env, "config_count": len(configs), "configs": configs})


@api_bp.route("/comparisons")
def api_list_comparisons():
    """List persisted comparisons with optional risk_level filter."""
    risk_level = request.args.get("risk_level", "all").strip()
    search = request.args.get("q", "").strip() or None
    rows = ComparisonModel.list_all(search=search, risk_level=risk_level, limit=50)
    compact = [
        {
            "id": r["id"],
            "title": r["title"],
            "base_label": r["base_label"],
            "target_label": r["target_label"],
            "risk_level": r["risk_level"],
            "risk_score": r["risk_score"],
            "drift_score": r["drift_score"],
            "verdict": r["verdict"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]
    return jsonify({"ok": True, "count": len(compact), "comparisons": compact})


@api_bp.route("/comparisons/<int:comparison_id>/findings")
def api_comparison_findings(comparison_id: int):
    """Return security, environment, and diff counts for a single comparison run."""
    comp, err = _load_comparison_or_404(comparison_id)
    if err is not None:
        return err
    result = comp["result"]
    severity = request.args.get("severity", "all").strip().lower()
    sec = result["analysis"].get("security_findings", [])
    env_f = result["analysis"].get("environment_findings", [])
    if severity and severity != "all":
        sec = [f for f in sec if str(f.get("severity", "")).lower() == severity]
        env_f = [f for f in env_f if str(f.get("severity", "")).lower() == severity]
    return jsonify(
        {
            "ok": True,
            "comparison_id": comp["id"],
            "title": comp["title"],
            "risk": result["analysis"]["risk"],
            "summary": result["summary"],
            "security_findings": sec,
            "environment_findings": env_f,
        }
    )


@api_bp.route("/diagnostics")
def api_diagnostics():
    """Return engine configuration capabilities and latest comparison drift diagnostics."""
    from analyzer.diagnostics import summarize_drift_totals, summarize_engine_capabilities

    latest = ComparisonModel.get_latest()
    drift = summarize_drift_totals(latest["result"]) if latest else {"total_differences": 0, "drift_score": 0.0, "affected_sections": [], "affected_section_count": 0}
    return jsonify(
        {
            "ok": True,
            "capabilities": summarize_engine_capabilities(current_app.config),
            "latest_drift": drift,
        }
    )


@api_bp.route("/analytics/drift")
def api_workspace_drift_analytics():
    """Return weighted drift index and exposure summary across saved comparisons."""
    from analyzer.drift_analytics import summarize_workspace_drift

    rows = [ComparisonModel.get_by_id(int(r["id"])) for r in ComparisonModel.list_all(limit=25)]
    loaded = [r for r in rows if r is not None]
    return jsonify({"ok": True, "analytics": summarize_workspace_drift(loaded)})


@api_bp.route("/comparisons/<int:comparison_id>/drift-analytics")
def api_single_comparison_drift(comparison_id: int):
    """Return weighted drift analytics and top hotspots for a comparison."""
    from analyzer.drift_analytics import summarize_comparison_drift_analytics

    comp, err = _load_comparison_or_404(comparison_id)
    if err is not None:
        return err
    return jsonify({"ok": True, "analytics": summarize_comparison_drift_analytics(comp)})


@api_bp.route("/analytics/parity")
def api_workspace_parity_readiness():
    """Return workspace promotion readiness and protected-tier secret compliance."""
    from analyzer.parity_readiness import audit_environment_readiness, summarize_workspace_parity_readiness
    from comparator.config_flattener import ConfigFlattener

    envs = EnvironmentModel.list_all()
    audits = []
    for env in envs:
        cfg = ConfigurationModel.get_active_for_environment(int(env["id"]))
        flat = ConfigFlattener.flatten(cfg["parsed_data"]) if cfg else {}
        audits.append(audit_environment_readiness(env, flat))
    return jsonify({"ok": True, "parity": summarize_workspace_parity_readiness(audits), "environments": audits})


@api_bp.route("/environments/<int:env_id>/parity-audit")
def api_single_environment_parity(env_id: int):
    """Return secret compliance and promotion gate audit for a single environment."""
    from analyzer.parity_readiness import audit_environment_readiness
    from comparator.config_flattener import ConfigFlattener

    env, err = _load_environment_or_404(env_id)
    if err is not None:
        return err
    cfg = ConfigurationModel.get_active_for_environment(int(env["id"]))
    flat = ConfigFlattener.flatten(cfg["parsed_data"]) if cfg else {}
    return jsonify({"ok": True, "audit": audit_environment_readiness(env, flat)})
