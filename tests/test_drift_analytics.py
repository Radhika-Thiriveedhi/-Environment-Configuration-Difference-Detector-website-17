"""Unit and API tests for weighted configuration drift analytics."""

from analyzer.drift_analytics import (
    classify_drift_exposure_band,
    compute_weighted_drift_index,
    rank_drifting_sections,
    summarize_workspace_drift,
)


def test_weighted_drift_and_exposure_bands():
    empty = compute_weighted_drift_index({"total_unique_keys": 0})
    assert empty["weighted_index"] == 0.0 and empty["drift_band"] == "Aligned"
    heavy = compute_weighted_drift_index({"missing_count": 4, "type_change_count": 2, "changed_count": 2, "extra_count": 0, "total_unique_keys": 8})
    assert heavy["weighted_index"] >= 50.0 and heavy["drift_band"] == "Critical"
    assert classify_drift_exposure_band(10.0, 0)["band"] == "Aligned"
