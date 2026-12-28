"""Comparison launcher, side-by-side diff workbench, and JSON detail routes."""

from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for

from config_parser import ConfigParseError
from config_parser.parser_factory import ParserFactory
from models.comparison_model import ComparisonModel
from models.configuration_model import ConfigurationModel
from services.comparison_service import ComparisonService
from services.environment_service import EnvironmentService
from utils.validators import validate_compare_selection

comparison_bp = Blueprint("comparison", __name__)


def _run_sample_preset(preset_id: str) -> dict:
    sample_dir = Path(current_app.config["SAMPLE_DATA_FOLDER"])
    preset_map = {
        "dev_vs_prod": (
            sample_dir / "development.json",
            sample_dir / "production.yaml",
            "Development (JSON)",
            "Production (YAML)",
            "production",
        ),
        "staging_vs_prod": (
            sample_dir / "staging.yaml",
            sample_dir / "production.yaml",
            "Staging (YAML)",
            "Production (YAML)",
            "production",
        ),
        "ini_dev_vs_prod": (
            sample_dir / "development.ini",
            sample_dir / "production.ini",
            "Development (INI)",
            "Production (INI)",
            "production",
        ),
    }
    if preset_id not in preset_map:
        raise ValueError("Unknown sample preset.")

    base_path, target_path, base_lbl, target_lbl, target_tier = preset_map[preset_id]
    base_meta = ParserFactory.parse_with_metadata(base_path)
    target_meta = ParserFactory.parse_with_metadata(target_path)
    return ComparisonService._execute_and_persist(
        base_data=base_meta["data"],
        target_data=target_meta["data"],
        base_label=base_lbl,
        target_label=target_lbl,
        base_format=base_meta["format"],
        target_format=target_meta["format"],
        title=f"{base_lbl} vs {target_lbl}",
        target_tier=target_tier,
    )


@comparison_bp.route("/compare", methods=["GET", "POST"])
def compare():
    """Launch a new comparison or display the active comparison workbench."""
    if request.method == "POST":
        action = request.form.get("action", "saved")
        normalize_keys = request.form.get("normalize_keys") in {"1", "true", "on"}
        trim_strings = request.form.get("trim_strings") in {"1", "true", "on"}

        try:
            if action == "preset":
                preset_id = request.form.get("preset", "dev_vs_prod")
                comp = _run_sample_preset(preset_id)
                flash(f"Executed preset comparison: {comp['title']}.", "success")
                return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))

            if action == "environments":
                base_env_id = request.form.get("base_env_id", type=int)
                target_env_id = request.form.get("target_env_id", type=int)
                if not base_env_id or not target_env_id or base_env_id == target_env_id:
                    raise ValueError("Select two different environments to compare.")
                comp = ComparisonService.compare_environments(
                    base_env_id=base_env_id,
                    target_env_id=target_env_id,
                    normalize_keys=normalize_keys,
                    trim_strings=trim_strings,
                )
                return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))

            if action == "files":
                comp = ComparisonService.compare_uploaded_files(
                    base_file=request.files.get("base_file"),
                    target_file=request.files.get("target_file"),
                    base_env_id=request.form.get("base_env_id", type=int),
                    target_env_id=request.form.get("target_env_id", type=int),
                    normalize_keys=normalize_keys,
                    trim_strings=trim_strings,
                )
                return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))

            if action == "paste":
                comp = ComparisonService.compare_raw_texts(
                    base_text=request.form.get("base_text", ""),
                    base_format=request.form.get("base_format", "json"),
                    target_text=request.form.get("target_text", ""),
                    target_format=request.form.get("target_format", "yaml"),
                    base_label=request.form.get("base_label", "Development (Snippet)").strip() or "Base",
                    target_label=request.form.get("target_label", "Production (Snippet)").strip() or "Target",
                    normalize_keys=normalize_keys,
                    trim_strings=trim_strings,
                )
                return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))

            # Default: compare saved configuration snapshots
            base_cfg_id = request.form.get("base_config_id")
            target_cfg_id = request.form.get("target_config_id")
            ok, err = validate_compare_selection(base_cfg_id, target_cfg_id)
            if not ok:
                raise ValueError(err or "Invalid snapshot selection.")
            comp = ComparisonService.compare_saved_configs(
                base_config_id=int(base_cfg_id),
                target_config_id=int(target_cfg_id),
                title=request.form.get("title", "").strip() or None,
                normalize_keys=normalize_keys,
                trim_strings=trim_strings,
            )
            return redirect(url_for("comparison.view_comparison", comparison_id=comp["id"]))

        except (ValueError, ConfigParseError) as exc:
            flash(str(exc), "danger")

    latest = ComparisonModel.get_latest()
    environments = EnvironmentService.list_environments()
    configs = ConfigurationModel.list_all()
    all_comparisons = ComparisonModel.list_all(limit=25)
    return render_template(
        "comparison.html",
        comparison=latest,
        environments=environments,
        configs=configs,
        all_comparisons=all_comparisons,
    )


@comparison_bp.route("/comparison/<int:comparison_id>")
def view_comparison(comparison_id: int):
    """Display the side-by-side comparison workbench for a stored comparison run."""
    comp = ComparisonModel.get_by_id(comparison_id)
    if not comp:
        flash("Comparison run not found.", "warning")
        return redirect(url_for("comparison.compare"))

    environments = EnvironmentService.list_environments()
    configs = ConfigurationModel.list_all()
    all_comparisons = ComparisonModel.list_all(limit=25)
    return render_template(
        "comparison.html",
        comparison=comp,
        environments=environments,
        configs=configs,
        all_comparisons=all_comparisons,
    )


@comparison_bp.route("/comparison/<int:comparison_id>/details")
def comparison_details(comparison_id: int):
    """Render deep section breakdown, DeepDiff output, and formatted JSON trees."""
    comp = ComparisonModel.get_by_id(comparison_id)
    if not comp:
        flash("Comparison run not found.", "warning")
        return redirect(url_for("comparison.compare"))

    masked_base_json = json.dumps(comp["result"].get("masked_base", {}), indent=2, ensure_ascii=False)
    masked_target_json = json.dumps(comp["result"].get("masked_target", {}), indent=2, ensure_ascii=False)
    return render_template(
        "comparison_details.html",
        comparison=comp,
        masked_base_json=masked_base_json,
        masked_target_json=masked_target_json,
    )


@comparison_bp.route("/api/comparison/<int:comparison_id>")
def api_comparison(comparison_id: int):
    """Return comparison result payload as JSON."""
    comp = ComparisonModel.get_by_id(comparison_id)
    if not comp:
        return jsonify({"error": "Comparison not found"}), 404
    return jsonify(
        {
            "id": comp["id"],
            "title": comp["title"],
            "base_label": comp["base_label"],
            "target_label": comp["target_label"],
            "risk_score": comp["risk_score"],
            "drift_score": comp["drift_score"],
            "risk_level": comp["risk_level"],
            "verdict": comp["verdict"],
            "summary": comp["result"]["summary"],
            "section_breakdown": comp["result"]["section_breakdown"],
        }
    )
