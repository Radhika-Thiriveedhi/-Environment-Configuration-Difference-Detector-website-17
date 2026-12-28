"""Service layer for validating, parsing, and storing configuration snapshots."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from flask import current_app, has_app_context

from config import Config
from config_parser import ConfigParseError
from config_parser.parser_factory import ParserFactory
from models.configuration_model import ConfigurationModel
from models.environment_model import EnvironmentModel
from utils.file_handler import save_text_as_config_file, save_uploaded_file
from utils.security import compute_sha256, safe_resolve_path
from utils.validators import validate_file_upload


def _resolve_upload_dir(upload_dir: str | Path | None) -> Path:
    if upload_dir is not None:
        return Path(upload_dir)
    if has_app_context() and current_app.config.get("UPLOAD_FOLDER"):
        return Path(current_app.config["UPLOAD_FOLDER"])
    return Path(Config.UPLOAD_FOLDER)


def _resolve_allowed_exts(allowed_extensions: set[str] | None) -> set[str]:
    if allowed_extensions is not None:
        return allowed_extensions
    if has_app_context() and current_app.config.get("ALLOWED_EXTENSIONS"):
        return set(current_app.config["ALLOWED_EXTENSIONS"])
    return set(Config.ALLOWED_EXTENSIONS)


class FileService:
    """Manages configuration file ingestion, parsing, and snapshot persistence."""

    @staticmethod
    def _persist_snapshot(
        environment_id: int,
        saved: dict[str, Any],
        parsed_meta: dict[str, Any],
        parsed_data: dict[str, Any],
        version_label: str,
        set_active: bool,
        db_path: str | Path | None,
    ) -> dict[str, Any]:
        config_id = ConfigurationModel.create(
            environment_id=environment_id,
            filename=saved["filename"],
            original_filename=saved["original_filename"],
            file_format=parsed_meta["format"],
            stored_path=saved["stored_path"],
            file_size=saved["file_size"],
            checksum=saved["checksum"],
            parsed_data=parsed_data,
            key_count=parsed_meta["key_count"],
            version_label=version_label.strip() or "v1.0",
            is_active=set_active,
            db_path=db_path,
        )
        return ConfigurationModel.get_by_id(config_id, db_path=db_path) or {"id": config_id}

    @classmethod
    def ingest_uploaded_file(
        cls,
        file_storage: Any,
        environment_id: int,
        version_label: str = "v1.0",
        set_active: bool = True,
        upload_dir: str | Path | None = None,
        allowed_extensions: set[str] | None = None,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Validate, store, parse, and persist an uploaded configuration file."""
        env = EnvironmentModel.get_by_id(environment_id, db_path=db_path)
        if not env:
            raise ValueError("Selected environment does not exist.")

        exts = _resolve_allowed_exts(allowed_extensions)
        ok, err = validate_file_upload(file_storage, exts)
        if not ok:
            raise ValueError(err or "Invalid upload.")

        target_dir = _resolve_upload_dir(upload_dir)
        saved = save_uploaded_file(file_storage, target_dir, exts)
        stored_path = Path(saved["stored_path"])

        try:
            parsed_meta = ParserFactory.parse_with_metadata(stored_path)
        except ConfigParseError:
            stored_path.unlink(missing_ok=True)
            raise

        config_id = ConfigurationModel.create(
            environment_id=environment_id,
            filename=saved["filename"],
            original_filename=saved["original_filename"],
            file_format=parsed_meta["format"],
            stored_path=saved["stored_path"],
            file_size=saved["file_size"],
            checksum=saved["checksum"],
            parsed_data=parsed_meta["data"],
            key_count=parsed_meta["key_count"],
            version_label=version_label.strip() or "v1.0",
            is_active=set_active,
            db_path=db_path,
        )
        record = ConfigurationModel.get_by_id(config_id, db_path=db_path)
        return record or {"id": config_id}

    @classmethod
    def ingest_raw_text(
        cls,
        raw_text: str,
        file_format: str,
        environment_id: int,
        label: str = "inline-config",
        version_label: str = "v1.0",
        set_active: bool = True,
        upload_dir: str | Path | None = None,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Parse pasted configuration text, persist it as a snapshot, and return its record."""
        env = EnvironmentModel.get_by_id(environment_id, db_path=db_path)
        if not env:
            raise ValueError("Selected environment does not exist.")
        if not raw_text or not raw_text.strip():
            raise ValueError("Configuration content cannot be empty.")

        parsed_data = ParserFactory.parse_text(raw_text, file_format, source_name=f"{label}.{file_format}")
        target_dir = _resolve_upload_dir(upload_dir)
        saved = save_text_as_config_file(raw_text, file_format, label, target_dir)
        parsed_meta = ParserFactory.parse_with_metadata(saved["stored_path"])

        config_id = ConfigurationModel.create(
            environment_id=environment_id,
            filename=saved["filename"],
            original_filename=saved["original_filename"],
            file_format=parsed_meta["format"],
            stored_path=saved["stored_path"],
            file_size=saved["file_size"],
            checksum=saved["checksum"],
            parsed_data=parsed_data,
            key_count=parsed_meta["key_count"],
            version_label=version_label.strip() or "v1.0",
            is_active=set_active,
            db_path=db_path,
        )
        record = ConfigurationModel.get_by_id(config_id, db_path=db_path)
        return record or {"id": config_id}

    @classmethod
    def ingest_sample_file(
        cls,
        sample_filename: str,
        environment_id: int,
        version_label: str = "sample",
        set_active: bool = True,
        sample_dir: str | Path | None = None,
        upload_dir: str | Path | None = None,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Load a built-in sample configuration file into the workspace database."""
        samples_root = Path(sample_dir or Config.SAMPLE_DATA_FOLDER)
        source_path = safe_resolve_path(samples_root, sample_filename)
        if not source_path.is_file():
            raise ValueError(f"Sample file '{sample_filename}' not found.")

        raw_bytes = source_path.read_bytes()
        parsed_meta = ParserFactory.parse_with_metadata(source_path)

        uploads_root = _resolve_upload_dir(upload_dir)
        uploads_root.mkdir(parents=True, exist_ok=True)
        unique_name = f"sample_{source_path.stem}_{uuid.uuid4().hex[:6]}{source_path.suffix}"
        dest = safe_resolve_path(uploads_root, unique_name)
        dest.write_bytes(raw_bytes)

        config_id = ConfigurationModel.create(
            environment_id=environment_id,
            filename=unique_name,
            original_filename=source_path.name,
            file_format=parsed_meta["format"],
            stored_path=str(dest),
            file_size=len(raw_bytes),
            checksum=compute_sha256(raw_bytes),
            parsed_data=parsed_meta["data"],
            key_count=parsed_meta["key_count"],
            version_label=version_label,
            is_active=set_active,
            db_path=db_path,
        )
        record = ConfigurationModel.get_by_id(config_id, db_path=db_path)
        return record or {"id": config_id}
