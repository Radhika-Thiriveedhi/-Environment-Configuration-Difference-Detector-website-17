"""Repository-layer tests for ConfigWatch SQLite persistence models."""

from models.comparison_model import ComparisonModel
from models.configuration_model import ConfigurationModel
from models.environment_model import EnvironmentModel


def test_environment_and_configuration_queries(app_factory):
    app = app_factory("models", seed_data=True)
    with app.app_context():
        envs = EnvironmentModel.list_all()
        assert len(envs) >= 4
        prod = EnvironmentModel.get_by_slug("production")
        assert prod is not None and prod["tier"] == "production"
        active = ConfigurationModel.get_active_for_environment(prod["id"])
        assert active is not None and isinstance(active["parsed_data"], dict)


def test_set_active_and_stats(app_factory):
    app = app_factory("modstat", seed_data=True)
    with app.app_context():
        assert ConfigurationModel.set_active(1) is True
        stats = ComparisonModel.get_dashboard_stats()
        assert stats["total_comparisons"] >= 1


def test_seeded_standard_tiers_present(app_factory):
    app = app_factory("tiers", seed_data=True)
    with app.app_context():
        tiers = {e["tier"] for e in EnvironmentModel.list_all()}
        assert {"development", "testing", "staging", "production"}.issubset(tiers)


def test_comparison_model_filters(app_factory):
    app = app_factory("cmpflt", seed_data=True)
    with app.app_context():
        assert len(ComparisonModel.list_all(search="nonexistent_match_xyz")) == 0
        sec_findings = ComparisonModel.list_findings(category="security")
        assert isinstance(sec_findings, list)


def test_comparison_latest_matches_list(app_factory):
    app = app_factory("cmplat", seed_data=True)
    with app.app_context():
        all_rows = ComparisonModel.list_all()
        latest = ComparisonModel.get_latest()
        assert latest is not None and latest["id"] == all_rows[0]["id"]
