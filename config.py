"""Application configuration for ConfigWatch."""

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Default configuration for local ConfigWatch deployment."""

    APP_NAME = "ConfigWatch"
    APP_TAGLINE = "Environment Configuration Difference Detector"
    SECRET_KEY = os.environ.get("CONFIGWATCH_SECRET_KEY", "configwatch-local-dev-session-key")

    BASE_DIR = BASE_DIR
    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = Path(os.environ.get("CONFIGWATCH_DB_PATH", str(INSTANCE_DIR / "configwatch.db")))
    UPLOAD_FOLDER = Path(os.environ.get("CONFIGWATCH_UPLOAD_DIR", str(BASE_DIR / "uploads")))
    GENERATED_REPORTS_FOLDER = Path(
        os.environ.get("CONFIGWATCH_REPORTS_DIR", str(BASE_DIR / "generated_reports"))
    )
    SAMPLE_DATA_FOLDER = BASE_DIR / "sample_data"

    ALLOWED_EXTENSIONS = {"json", "yaml", "yml", "ini", "cfg", "toml"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB per uploaded file

    ENVIRONMENT_TIERS = [
        ("development", "Development"),
        ("testing", "Testing"),
        ("staging", "Staging"),
        ("production", "Production"),
        ("custom", "Custom"),
    ]

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestConfig(Config):
    """Testing configuration isolated from production/local runtime files."""

    TESTING = True
    SECRET_KEY = "configwatch-test-key"
