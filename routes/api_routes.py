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
