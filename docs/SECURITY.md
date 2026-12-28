# Security Posture

- Response headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Cross-Origin-Opener-Policy: same-origin`, and strict `Referrer-Policy`.
- DOM safety: `static/js/charts.js` builds DOM and SVG elements using `createElement` / `createElementNS` and `textContent`.
