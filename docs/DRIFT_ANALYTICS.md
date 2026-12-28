# Weighted Drift Analytics

`analyzer/drift_analytics.py` weights `missing` keys (`3.0x`), `type_change` (`2.5x`), scalar `changed` (`1.5x`), and `extra` (`1.0x`) keys to quantify configuration drift severity.

## Day 1 Milestone

All unit, API, and security-header tests in `tests/test_drift_analytics.py` pass.
