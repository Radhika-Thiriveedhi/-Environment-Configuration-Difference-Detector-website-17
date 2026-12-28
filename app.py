"""ConfigWatch Flask application factory and local server entrypoint."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, render_template

from config import Config
from database.db import init_db, seed_default_data
from routes.analysis_routes import analysis_bp
from routes.api_routes import api_bp
from routes.comparison_routes import comparison_bp
from routes.environment_routes import env_bp
from routes.history_routes import history_bp
from routes.main_routes import main_bp
from routes.report_routes import report_bp
from routes.upload_routes import upload_bp
from utils.helpers import format_bytes, format_timestamp, truncate_text


def create_app(
    config_class: type[Config] = Config,
    config_overrides: dict | None = None,
    seed_data: bool = True,
) -> Flask:
    """Create and configure the ConfigWatch Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    if config_overrides:
        app.config.update(config_overrides)

    # Ensure required runtime directories exist
    Path(app.config["INSTANCE_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["GENERATED_REPORTS_FOLDER"]).mkdir(parents=True, exist_ok=True)

    # Register template helpers
    app.jinja_env.filters["fmt_time"] = format_timestamp
    app.jinja_env.filters["fmt_bytes"] = format_bytes
    app.jinja_env.filters["truncate_cfg"] = truncate_text

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(env_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(comparison_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(api_bp)

    # Register error handlers
    @app.errorhandler(404)
    def not_found(_err):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def payload_too_large(_err):
        return render_template("404.html", error_title="File Too Large", error_message="Uploaded file exceeds the 5 MB limit."), 413

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Initialize SQLite schema and optional sample seed data
    with app.app_context():
        init_db(app.config["DATABASE_PATH"])
        if seed_data:
            seed_default_data(
                db_path=app.config["DATABASE_PATH"],
                sample_dir=app.config["SAMPLE_DATA_FOLDER"],
                upload_dir=app.config["UPLOAD_FOLDER"],
            )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
