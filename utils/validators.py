"""Validation utilities for environments, uploads, and comparison inputs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from utils.helpers import slugify


VALID_TIERS = {"development", "testing", "staging", "production", "custom"}


def allowed_extension(filename: str, allowed_extensions: set[str]) -> bool:
    """Return True when filename ends with a supported config extension."""
    if not filename or "." not in filename:
        return False
    ext = Path(filename).suffix.lstrip(".").lower()
    return ext in {item.lower() for item in allowed_extensions}


def validate_environment_form(form: dict[str, Any]) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate create/update environment form fields."""
    errors: list[str] = []
    name = str(form.get("name", "")).strip()
    tier = str(form.get("tier", "custom")).strip().lower()
    description = str(form.get("description", "")).strip()
    owner_team = str(form.get("owner_team", "")).strip() or "Platform Engineering"
    region = str(form.get("region", "")).strip() or "local-cluster"
    is_protected = 1 if str(form.get("is_protected", "")).lower() in {"1", "true", "on", "yes"} else 0

    if not name:
        errors.append("Environment name is required.")
    elif len(name) < 2 or len(name) > 50:
        errors.append("Environment name must be between 2 and 50 characters.")

    if tier not in VALID_TIERS:
        errors.append("Environment tier must be Development, Testing, Staging, Production, or Custom.")

    cleaned = {
        "name": name,
        "slug": slugify(name),
        "tier": tier,
        "description": description,
        "owner_team": owner_team[:80],
        "region": region[:60],
        "is_protected": is_protected if tier not in {"production", "staging"} else max(is_protected, 1 if tier == "production" else 0),
    }
    return len(errors) == 0, errors, cleaned


def validate_file_upload(file_storage: Any, allowed_extensions: set[str]) -> tuple[bool, str | None]:
    """Validate an uploaded Werkzeug FileStorage object."""
    if file_storage is None or not getattr(file_storage, "filename", ""):
        return False, "Please select a configuration file to upload."
    filename = file_storage.filename
    if not allowed_extension(filename, allowed_extensions):
        supported = ", ".join(f".{ext}" for ext in sorted(allowed_extensions))
        return False, f"Unsupported file format for '{filename}'. Allowed: {supported}."
    return True, None


def validate_compare_selection(base_id: Any, target_id: Any) -> tuple[bool, str | None]:
    """Validate selected saved configuration IDs for comparison."""
    if not base_id or not target_id:
        return False, "Select both a Base (source) configuration and a Target configuration."
    try:
        b_id = int(base_id)
        t_id = int(target_id)
    except (TypeError, ValueError):
        return False, "Invalid configuration selection."
    if b_id == t_id:
        return False, "Please choose two distinct configurations to compare."
    return True, None
