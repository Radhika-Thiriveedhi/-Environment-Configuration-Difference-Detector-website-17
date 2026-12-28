"""Shared isolated Flask application fixtures for ConfigWatch pytest suites."""

from __future__ import annotations

import pytest

from app import create_app
from config import TestConfig


@pytest.fixture
def app_factory(tmp_path):
    """Create isolated ConfigWatch Flask apps backed by tmp_path SQLite and folders."""

    def _build(tag: str = "cw", seed_data: bool = True):
        inst = tmp_path / f"inst_{tag}"
        return create_app(
            config_class=TestConfig,
            config_overrides={
                "INSTANCE_DIR": inst,
                "DATABASE_PATH": inst / f"{tag}.db",
                "UPLOAD_FOLDER": tmp_path / f"up_{tag}",
                "GENERATED_REPORTS_FOLDER": tmp_path / f"rep_{tag}",
            },
            seed_data=seed_data,
        )

    return _build
