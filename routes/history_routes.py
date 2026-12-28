"""Comparison history browsing, filtering, re-run, and deletion routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.comparison_model import ComparisonModel
from services.comparison_service import ComparisonService
from services.environment_service import EnvironmentService

history_bp = Blueprint("history", __name__)


@history_bp.route("/history")
def history():
    """Display searchable and filterable comparison history."""
    search = request.args.get("q", "").strip()
    risk_level = request.args.get("risk_level", "all").strip()
    env_id = request.args.get("env_id", type=int)

    comparisons = ComparisonModel.list_all(
        search=search or None,
        risk_level=risk_level,
        env_id=env_id,
        limit=100,
    )
    environments = EnvironmentService.list_environments()
    return render_template(
        "history.html",
        comparisons=comparisons,
        environments=environments,
        search=search,
        risk_level=risk_level,
        selected_env_id=env_id,
    )


@history_bp.route("/history/<int:comparison_id>/delete", methods=["POST"])
def delete_comparison(comparison_id: int):
    """Delete a historical comparison run."""
    ok = ComparisonModel.delete(comparison_id)
    flash(
        "Comparison removed from history." if ok else "Comparison record not found.",
        "success" if ok else "warning",
    )
    return redirect(url_for("history.history"))


@history_bp.route("/history/<int:comparison_id>/rerun", methods=["POST"])
def rerun_comparison(comparison_id: int):
    """Re-run an existing comparison against current active configs or stored payloads."""
    existing = ComparisonModel.get_by_id(comparison_id)
    if not existing:
        flash("Original comparison not found.", "warning")
        return redirect(url_for("history.history"))

    try:
        if existing.get("base_env_id") and existing.get("target_env_id"):
            new_comp = ComparisonService.compare_environments(
                base_env_id=int(existing["base_env_id"]),
                target_env_id=int(existing["target_env_id"]),
            )
        elif existing.get("base_config_id") and existing.get("target_config_id"):
            new_comp = ComparisonService.compare_saved_configs(
                base_config_id=int(existing["base_config_id"]),
                target_config_id=int(existing["target_config_id"]),
            )
        else:
            new_comp = ComparisonService._execute_and_persist(
                base_data=existing["result"]["masked_base"],
                target_data=existing["result"]["masked_target"],
                base_label=existing["base_label"],
                target_label=existing["target_label"],
                base_format=existing["base_format"],
                target_format=existing["target_format"],
                title=f"{existing['title']} (Re-run)",
            )
        flash("Comparison re-executed with latest rules.", "success")
        return redirect(url_for("comparison.view_comparison", comparison_id=new_comp["id"]))
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("history.history"))
