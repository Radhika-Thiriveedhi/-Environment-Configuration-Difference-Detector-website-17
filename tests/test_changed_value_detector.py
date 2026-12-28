"""Unit tests for ChangedValueDetector."""

from comparator.changed_value_detector import ChangedValueDetector


def test_changed_value_detector_handles_bool_vs_int_cleanly():
    base_flat = {
        "app.workers": 1,
        "app.debug": True,
        "app.port": 5000,
        "app.name": "svc",
    }
    target_flat = {
        "app.workers": 8,
        "app.debug": 1,  # bool -> int is a type change, excluded by default
        "app.port": "5000",  # int -> str is a type change
        "app.name": "svc",
    }

    changed = ChangedValueDetector.detect(base_flat, target_flat, include_type_changes=False)
    assert len(changed) == 1
    assert changed[0]["key_path"] == "app.workers"
    assert changed[0]["base_value"] == 1
    assert changed[0]["target_value"] == 8

    changed_all = ChangedValueDetector.detect(base_flat, target_flat, include_type_changes=True)
    assert len(changed_all) == 3


def test_changed_detector_type_flag():
    from comparator.changed_value_detector import ChangedValueDetector

    assert ChangedValueDetector.detect({"p": 80}, {"p": "80"}, include_type_changes=False) == []
    assert len(ChangedValueDetector.detect({"p": 80}, {"p": "80"}, include_type_changes=True)) == 1


def test_changed_detector_identical_values():
    from comparator.changed_value_detector import ChangedValueDetector

    assert ChangedValueDetector.detect({"k": "same"}, {"k": "same"}) == []
