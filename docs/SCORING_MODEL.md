# Risk Scoring & Drift Model

ConfigWatch weights security and environment findings (`critical=25`, `high=12`, `medium=5`, `low=2`) plus structural missing/type-shift pressure bounded to `0..100`.

## Verdict Gates

- `Block Deployment`: Any critical finding or score >= 70
- `Review Required`: Any high finding or score >= 40
- `Safe with Minor Drift`: Score >= 15
- `Aligned & Verified`: Minimal or zero risk
