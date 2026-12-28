"""Unit tests for comparison parity alignment and risk ordering."""

from analyzer.parity_checker import audit_comparison_parity, rank_drifting_comparisons


def test_audit_comparison_parity_gates():
    clean = audit_comparison_parity({"id": 1, "critical_count": 0, "high_count": 0, "drift_score": 10.0})
    assert clean["aligned"] is True and clean["blockers"] == []
    blocked = audit_comparison_parity({"id": 2, "critical_count": 2, "high_count": 1, "drift_score": 40.0})
    assert blocked["aligned"] is False and len(blocked["blockers"]) == 2


def test_rank_drifting_comparisons_order():
    ranked = rank_drifting_comparisons([{"id": 1, "risk_score": 20.0, "drift_score": 15.0}, {"id": 2, "risk_score": 75.0, "drift_score": 10.0}])
    assert ranked[0]["id"] == 2


def test_parity_threshold_boundary():
    assert audit_comparison_parity({"id": 5, "critical_count": 0, "drift_score": 25.0}, max_drift_pct=25.0)["aligned"] is True
    assert audit_comparison_parity({"id": 6, "critical_count": 0, "drift_score": 25.1}, max_drift_pct=25.0)["aligned"] is False


def test_rank_empty_comparisons():
    assert rank_drifting_comparisons([]) == []
