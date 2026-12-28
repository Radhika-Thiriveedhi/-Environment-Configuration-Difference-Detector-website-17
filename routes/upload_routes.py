"""Configuration file upload, inline paste ingestion, and JSON config catalog routes."""

from __future__ import annotations

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from config_parser import ConfigParseError
from models.configuration_model import ConfigurationModel
from services.comparison_service import ComparisonService
from services.environment_service import EnvironmentService
from services.file_service import FileService

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/upload", methods=["GET", "POST"])
def upload_config():
    """Upload configuration files to an environment or run an immediate two-file comparison."""
    environments = EnvironmentService.list_environments()

    if request.method == "POST":
        mode = request.form.get("mode", "single")

        if mode == "single":
            env_id = request.form.get("environment_id", type=int)
            version_label = request.form.get("version_label", "v1.0")
            set_active = request.form.get("set_active") in {"1", "true", "on", "yes"}
            uploaded = request.files.get("config_file")
            if not env_id:
                flash("Please choose a target environment.", "danger")
                return redirect(url_for("upload.upload_config"))
            try:
                cfg = FileService.ingest_uploaded_file(
                    file_storage=uploaded,
                    environment_id=env_id,
                    version_label=version_label,
                    set_active=set_active,
                )
                flash(
                    f"Uploaded '{cfg['original_filename']}' ({cfg['key_count']} settings) to {cfg['environment_name']}.",
                    "success",
                )
                return redirect(url_for("environments.list_environments", inspect=env_id))
            except (ValueError, ConfigParseError) as exc:
                flash(str(exc), "danger")

        elif mode == "compare_pair":
            base_file = request.files.get("base_file")
            target_file = request.files.get("target_file")
            base_env_id = request.form.get("base_env_id", type=int)
            target_env_id = request.form.get("target_env_id", type=int)
            normalize_keys = request.form.get("normalize_keys") in {"1", "true", "on"}
            try:
                comp = ComparisonService.compare_uploaded_files(
                    base_file=base_file,
                    target_file=target_file,
                    base_env_id=base_env_id,
                    target_env_id=target_env_id,
                    normalize_keys=normalize_keys,
                )
                flash("Uploaded and compared both configuration files.", "success")
                return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))
            except (ValueError, ConfigParseError) as exc:
                flash(str(exc), "danger")

        elif mode == "paste":
            env_id = request.form.get("environment_id", type=int)
            file_format = request.form.get("file_format", "yaml")
            label = request.form.get("label", "inline-config")
            version_label = request.form.get("version_label", "v1.0")
            raw_text = request.form.get("raw_text", "")
            if not env_id:
                flash("Please choose an environment for the pasted configuration.", "danger")
                return redirect(url_for("upload.upload_config"))
            try:
                cfg = FileService.ingest_raw_text(
                    raw_text=raw_text,
                    file_format=file_format,
                    environment_id=env_id,
                    label=label,
                    version_label=version_label,
                    set_active=True,
                )
                flash(
                    f"Saved pasted {cfg['file_format'].upper()} snapshot ({cfg['key_count']} settings).",
                    "success",
                )
                return redirect(url_for("environments.list_environments", inspect=env_id))
            except (ValueError, ConfigParseError) as exc:
                flash(str(exc), "danger")

    recent_configs = ConfigurationModel.list_all()[:15]
    return render_template(
        "upload_config.html",
        environments=environments,
        recent_configs=recent_configs,
    )


@upload_bp.route("/api/configs")
def api_configs():
    """Return saved configuration metadata as JSON for dynamic compare selectors."""
    env_id = request.args.get("environment_id", type=int)
    configs = ConfigurationModel.list_all(environment_id=env_id)
    cleaned = [
        {
            "id": c["id"],
            "environment_id": c["environment_id"],
            "environment_name": c["environment_name"],
            "original_filename": c["original_filename"],
            "file_format": c["file_format"],
            "version_label": c["version_label"],
            "key_count": c["key_count"],
            "is_active": bool(c["is_active"]),
            "uploaded_at": c["uploaded_at"],
        }
        for c in configs
    ]
    return jsonify({"configs": cleaned})
