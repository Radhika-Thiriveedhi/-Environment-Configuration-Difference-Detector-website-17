# Environment Promotion & Parity Readiness

`analyzer/parity_readiness.py` scans active environment snapshots for literal secrets vs vault/env placeholders and determines Promotion Ready, Needs Hardening, or Blocked gates.

## Gate States

- `Blocked`: Exposed literal credential on a protected tier.
- `Promotion Ready`: 100% secret placeholder compliance.
- Endpoints: `GET /api/analytics/parity` and `GET /api/environments/<id>/parity-audit`.

## Verification Coverage

Covered by unit, integration, and security header checks in `tests/test_parity_readiness.py`.
