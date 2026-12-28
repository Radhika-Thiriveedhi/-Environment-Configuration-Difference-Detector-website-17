"""Environment registry and configuration snapshot management routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.environment_model import EnvironmentModel
from services.comparison_service import ComparisonService
from services.environment_service import EnvironmentService

env_bp = Blueprint("environments", __name__)


@env_bp.route("/environments")
def list_environments():
    """Display all environments and optionally inspect a selected environment's snapshots."""
    environments = EnvironmentService.list_environments()
    selected_id = request.args.get("inspect", type=int)
    selected_env = None
    if selected_id:
        selected_env = EnvironmentService.get_environment_with_configs(selected_id)
    elif environments:
        selected_env = EnvironmentService.get_environment_with_configs(environments[0]["id"])

    return render_template(
        "environments.html",
        environments=environments,
        selected_env=selected_env,
    )


@env_bp.route("/environments/add", methods=["GET", "POST"])
def add_environment():
    """Create a new environment definition."""
    if request.method == "POST":
        ok, errors, env_id = EnvironmentService.create_environment(request.form)
        if ok:
            flash(f"Environment '{request.form.get('name', '').strip()}' created.", "success")
            return redirect(url_for("environments.list_environments", inspect=env_id))
        for err in errors:
            flash(err, "danger")

    return render_template("add_environment.html", edit_mode=False, env=None)


@env_bp.route("/environments/<int:env_id>/edit", methods=["GET", "POST"])
def edit_environment(env_id: int):
    """Edit an existing environment's metadata."""
    env = EnvironmentModel.get_by_id(env_id)
    if not env:
        flash("Environment not found.", "warning")
        return redirect(url_for("environments.list_environments"))

    if request.method == "POST":
        ok, errors = EnvironmentService.update_environment(env_id, request.form)
        if ok:
            flash(f"Environment '{request.form.get('name', '').strip()}' updated.", "success")
            return redirect(url_for("environments.list_environments", inspect=env_id))
        for err in errors:
            flash(err, "danger")

    return render_template("add_environment.html", edit_mode=True, env=env)


@env_bp.route("/environments/<int:env_id>/delete", methods=["POST"])
def delete_environment(env_id: int):
    """Delete an environment and its snapshots."""
    ok, msg = EnvironmentService.delete_environment(env_id)
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("environments.list_environments"))


@env_bp.route("/environments/config/<int:config_id>/activate", methods=["POST"])
def activate_config(config_id: int):
    """Promote a historical configuration snapshot to active for its environment."""
    ok = EnvironmentService.activate_configuration(config_id)
    flash(
        "Configuration snapshot activated." if ok else "Configuration snapshot not found.",
        "success" if ok else "warning",
    )
    env_id = request.form.get("environment_id", type=int)
    return redirect(url_for("environments.list_environments", inspect=env_id))


@env_bp.route("/environments/quick-compare", methods=["POST"])
def quick_compare_envs():
    """Compare active snapshots of two environments directly from the registry."""
    base_env_id = request.form.get("base_env_id", type=int)
    target_env_id = request.form.get("target_env_id", type=int)
    if not base_env_id or not target_env_id or base_env_id == target_env_id:
        flash("Choose two different environments with active configurations.", "warning")
        return redirect(url_for("environments.list_environments"))
    try:
        comp = ComparisonService.compare_environments(base_env_id, target_env_id)
        return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("environments.list_environments"))
