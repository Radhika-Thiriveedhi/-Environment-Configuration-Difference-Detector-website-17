# Security Posture

- Response headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Cross-Origin-Opener-Policy: same-origin`, and strict `Referrer-Policy`.
- DOM safety: `static/js/charts.js` builds DOM and SVG elements using `createElement` / `createElementNS` and `textContent`.

## Export & Path Safety

- `utils/security.py` enforces `safe_resolve_path` confinement and `sanitize_csv_cell` formula neutralization.
- All credential previews default to masked tokens across UI and PDF/CSV/JSON exports.
