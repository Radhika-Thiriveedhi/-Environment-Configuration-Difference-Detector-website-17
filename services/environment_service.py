"""Service layer for environment registry and snapshot management."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from models.configuration_model import ConfigurationModel
from models.environment_model import EnvironmentModel
from utils.validators import validate_environment_form


class EnvironmentService:
    """Handles environment lifecycle, validation, and configuration snapshot views."""

    @staticmethod
    def list_environments(db_path: str | Path | None = None) -> list[dict[str, Any]]:
        """Return all environments with configuration summary metadata."""
        return EnvironmentModel.list_all(db_path=db_path)

    @staticmethod
    def get_environment_with_configs(env_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Return environment record along with its uploaded configuration snapshots."""
        env = EnvironmentModel.get_by_id(env_id, db_path=db_path)
        if not env:
            return None
        env["configs"] = ConfigurationModel.list_all(environment_id=env_id, db_path=db_path)
        return env

    @staticmethod
    def create_environment(form_data: dict[str, Any], db_path: str | Path | None = None) -> tuple[bool, list[str], int | None]:
        """Validate and create a new environment."""
        ok, errors, cleaned = validate_environment_form(form_data)
        if not ok:
            return False, errors, None

        if EnvironmentModel.get_by_slug(cleaned["slug"], db_path=db_path):
            return False, [f"An environment named '{cleaned['name']}' already exists."], None

        try:
            env_id = EnvironmentModel.create(
                name=cleaned["name"],
                slug=cleaned["slug"],
                tier=cleaned["tier"],
                description=cleaned["description"],
                owner_team=cleaned["owner_team"],
                region=cleaned["region"],
                is_protected=cleaned["is_protected"],
                db_path=db_path,
            )
            return True, [], env_id
        except sqlite3.IntegrityError:
            return False, ["Environment name or slug already exists."], None

    @staticmethod
    def update_environment(
        env_id: int,
        form_data: dict[str, Any],
        db_path: str | Path | None = None,
    ) -> tuple[bool, list[str]]:
        """Validate and update an existing environment."""
        existing = EnvironmentModel.get_by_id(env_id, db_path=db_path)
        if not existing:
            return False, ["Environment not found."]

        ok, errors, cleaned = validate_environment_form(form_data)
        if not ok:
            return False, errors

        slug_match = EnvironmentModel.get_by_slug(cleaned["slug"], db_path=db_path)
        if slug_match and slug_match["id"] != env_id:
            return False, [f"Another environment already uses '{cleaned['name']}'."]

        EnvironmentModel.update(env_id, cleaned, db_path=db_path)
        return True, []

    @staticmethod
    def delete_environment(env_id: int, db_path: str | Path | None = None) -> tuple[bool, str]:
        """Delete an environment by ID."""
        env = EnvironmentModel.get_by_id(env_id, db_path=db_path)
        if not env:
            return False, "Environment not found."
        EnvironmentModel.delete(env_id, db_path=db_path)
        return True, f"Environment '{env['name']}' deleted."

    @staticmethod
    def activate_configuration(config_id: int, db_path: str | Path | None = None) -> bool:
        """Set a configuration snapshot as active for its environment."""
        return ConfigurationModel.set_active(config_id, db_path=db_path)
