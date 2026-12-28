# ConfigWatch Drift Detection Pipeline

ConfigWatch normalizes JSON, YAML, INI/CFG, and TOML configurations into deterministic key-value trees, detects missing/extra/changed/type-shifted keys, evaluates DeepDiff structural deltas, and scores security/environment risks offline.

## Verdict Tiers

- `Critical` (`>= 70` or critical finding): `Block Deployment`
- `High` (`>= 40` or high finding): `Review Required`
- `Medium` (`>= 15` or medium finding): `Safe with Minor Drift`
- `Low`: `Aligned & Verified`
