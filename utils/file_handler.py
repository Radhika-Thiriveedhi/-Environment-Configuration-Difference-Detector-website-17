"""File handling utilities for storing and loading configuration files."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from werkzeug.utils import secure_filename

from utils.security import compute_sha256, safe_resolve_path
from utils.validators import allowed_extension


def save_uploaded_file(
    file_storage: Any,
    upload_dir: Path,
    allowed_extensions: set[str],
) -> dict[str, Any]:
    """Persist an uploaded config file safely into upload_dir and return metadata."""
    upload_path = Path(upload_dir)
    upload_path.mkdir(parents=True, exist_ok=True)

    original_name = secure_filename(file_storage.filename or "config.json")
    if not original_name or not allowed_extension(original_name, allowed_extensions):
        raise ValueError(f"Unsupported or invalid filename: {file_storage.filename}")

    ext = Path(original_name).suffix.lower()
    stem = Path(original_name).stem[:40]
    unique_name = f"{stem}_{uuid.uuid4().hex[:8]}{ext}"
    dest = safe_resolve_path(upload_path, unique_name)

    raw_bytes = file_storage.read()
    if hasattr(file_storage, "seek"):
        file_storage.seek(0)
    if not raw_bytes:
        raise ValueError(f"Uploaded file '{original_name}' is empty.")

    dest.write_bytes(raw_bytes)
    return {
        "filename": unique_name,
        "original_filename": original_name,
        "stored_path": str(dest),
        "file_size": len(raw_bytes),
        "checksum": compute_sha256(raw_bytes),
        "extension": ext.lstrip("."),
    }


def save_text_as_config_file(
    raw_text: str,
    file_format: str,
    label: str,
    upload_dir: Path,
) -> dict[str, Any]:
    """Write pasted configuration text into upload_dir as a stored config snapshot."""
    upload_path = Path(upload_dir)
    upload_path.mkdir(parents=True, exist_ok=True)

    clean_fmt = file_format.strip().lstrip(".").lower()
    safe_stem = secure_filename(label or "pasted_config") or "pasted_config"
    original_name = f"{safe_stem}.{clean_fmt}"
    unique_name = f"{safe_stem[:36]}_{uuid.uuid4().hex[:8]}.{clean_fmt}"
    dest = safe_resolve_path(upload_path, unique_name)

    raw_bytes = raw_text.encode("utf-8")
    dest.write_bytes(raw_bytes)
    return {
        "filename": unique_name,
        "original_filename": original_name,
        "stored_path": str(dest),
        "file_size": len(raw_bytes),
        "checksum": compute_sha256(raw_bytes),
        "extension": clean_fmt,
    }
