"""Drill-down routes for missing settings, changed values, security findings, and recommendations."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.comparison_model import ComparisonModel

analysis_bp = Blueprint("analysis", __name__)


def _resolve_comparison(comparison_id: int | None):
    if comparison_id is not None:
        return ComparisonModel.get_by_id(comparison_id)
    arg_id = request.args.get("comparison_id", type=int)
    if arg_id:
        return ComparisonModel.get_by_id(arg_id)
    return ComparisonModel.get_latest()


@analysis_bp.route("/analysis/missing")
@analysis_bp.route("/comparison/<int:comparison_id>/missing")
def missing_settings(comparison_id: int | None = None):
    """Display settings missing from the target environment (and extra target keys)."""
    comp = _resolve_comparison(comparison_id)
    if comparison_id is not None and not comp:
        flash("Comparison not found.", "warning")
        return redirect(url_for("history.history"))

    all_comparisons = ComparisonModel.list_all(limit=30)
    return render_template(
        "missing_settings.html",
        comparison=comp,
        all_comparisons=all_comparisons,
    )


@analysis_bp.route("/analysis/changed")
@analysis_bp.route("/comparison/<int:comparison_id>/changed")
def changed_settings(comparison_id: int | None = None):
    """Display modified setting values and data-type mismatches."""
    comp = _resolve_comparison(comparison_id)
    if comparison_id is not None and not comp:
        flash("Comparison not found.", "warning")
        return redirect(url_for("history.history"))

    all_comparisons = ComparisonModel.list_all(limit=30)
    return render_template(
        "changed_settings.html",
        comparison=comp,
        all_comparisons=all_comparisons,
    )


@analysis_bp.route("/analysis/security")
@analysis_bp.route("/comparison/<int:comparison_id>/security")
def security_findings(comparison_id: int | None = None):
    """Display security misconfigurations, environment risks, and sensitive key inventory."""
    comp = _resolve_comparison(comparison_id)
    if comparison_id is not None and not comp:
        flash("Comparison not found.", "warning")
        return redirect(url_for("history.history"))

    severity_filter = request.args.get("severity", "all").lower()
    all_comparisons = ComparisonModel.list_all(limit=30)
    return render_template(
        "security_findings.html",
        comparison=comp,
        all_comparisons=all_comparisons,
        severity_filter=severity_filter,
    )


@analysis_bp.route("/analysis/recommendations")
@analysis_bp.route("/comparison/<int:comparison_id>/recommendations")
def recommendations(comparison_id: int | None = None):
    """Display prioritized remediation playbook and copyable configuration fixes."""
    comp = _resolve_comparison(comparison_id)
    if comparison_id is not None and not comp:
        flash("Comparison not found.", "warning")
        return redirect(url_for("history.history"))

    all_comparisons = ComparisonModel.list_all(limit=30)
    return render_template(
        "recommendations.html",
        comparison=comp,
        all_comparisons=all_comparisons,
    )
