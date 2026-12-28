# Contribution Guide

1. Branch from `main` for every cohesive change.
2. Run `python scripts/check_quality.py` and `pytest -q` before opening a pull request.
3. Avoid duplicate logic blocks, `.innerHTML` DOM sinks, or unverified dependencies.

## PR Checklist

- Zero AST or test failures
- Zero 6-line duplicate windows across code or templates

See [Weighted Drift Analytics](DRIFT_ANALYTICS.md) for category weight formulas.
