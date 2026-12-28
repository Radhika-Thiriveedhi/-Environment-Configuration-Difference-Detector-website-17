"""Generates prioritized remediation recommendations from analysis findings."""

from __future__ import annotations

from typing import Any

from utils.helpers import severity_rank


class RecommendationEngine:
    """Produces actionable, copyable remediation guidance for detected config issues."""

    @classmethod
    def generate(
        cls,
        findings: list[dict[str, Any]],
        missing_items: list[dict[str, Any]],
        target_label: str = "Production",
    ) -> list[dict[str, Any]]:
        """Build deduplicated, priority-sorted remediation actions."""
        recommendations: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, str]] = set()

        for finding in findings:
            rule_id = finding.get("rule_id", "GEN")
            key_path = finding.get("key_path", "")
            dedup_token = (rule_id, key_path)
            if dedup_token in seen_keys:
                continue
            seen_keys.add(dedup_token)

            rec = cls._build_for_finding(finding, target_label=target_label)
            recommendations.append(rec)

        # Ensure critical/high missing keys not already covered by ENV-001 still get remediation advice
        covered_missing = {r["key_path"] for r in recommendations if r.get("rule_id") == "ENV-001"}
        for item in missing_items:
            key_path = item["key_path"]
            if key_path in covered_missing:
                continue
            recommendations.append(
                {
                    "rule_id": "DIFF-MISSING",
                    "severity": item.get("severity", "medium"),
                    "category": "Parity",
                    "key_path": key_path,
                    "title": f"Synchronize Missing Setting '{key_path}'",
                    "summary": (
                        f"Add '{key_path}' to {target_label} or mark it explicitly deprecated in baseline configs."
                    ),
                    "impact": item.get("impact", ""),
                    "steps": [
                        f"Verify whether '{key_path}' is required by the target service release.",
                        f"Add '{key_path}' with an environment-appropriate value in {target_label}.",
                    ],
                    "snippet": cls._suggest_snippet(key_path, item.get("base_value")),
                }
            )

        recommendations.sort(key=lambda r: (-severity_rank(r["severity"]), r["key_path"]))
        for idx, rec in enumerate(recommendations, start=1):
            rec["priority"] = idx
        return recommendations

    @classmethod
    def _build_for_finding(cls, finding: dict[str, Any], target_label: str) -> dict[str, Any]:
        rule_id = finding.get("rule_id", "")
        key_path = finding.get("key_path", "")
        env_var = key_path.upper().replace(".", "_").replace("-", "_")

        action_catalog: dict[str, tuple[str, list[str], str]] = {
            "SEC-001": (
                f"Externalize '{key_path}' from static config files",
                [
                    f"Replace the literal value in {target_label} with '${{{env_var}}}'.",
                    "Rotate the exposed secret immediately if the file was committed to Git.",
                    "Load the secret at runtime via your secret manager or CI/CD environment variables.",
                ],
                f"{key_path}: ${{{env_var}}}",
            ),
            "SEC-002": (
                f"Replace weak secret at '{key_path}' with high-entropy credential",
                [
                    "Generate a cryptographically random 32+ byte secret.",
                    f"Reference it via '${{{env_var}}}' instead of a dev literal.",
                ],
                f"{key_path}: ${{{env_var}}}",
            ),
            "SEC-003": (
                f"Isolate '{key_path}' credentials across environments",
                [
                    f"Issue a dedicated credential specifically for {target_label}.",
                    f"Never share development secrets with {target_label}.",
                ],
                f"{key_path}: ${{{env_var}}}",
            ),
            "SEC-004": (
                f"Disable debug mode in {target_label}",
                [
                    f"Set '{key_path}' to false in {target_label} configuration.",
                    "Add a CI pre-flight check blocking deployments when debug is enabled.",
                ],
                f"{key_path}: false",
            ),
            "SEC-005": (
                f"Enforce TLS/SSL encryption at '{key_path}'",
                [
                    f"Enable strict SSL verification or set ssl_mode to 'require' in {target_label}.",
                    "Provision valid TLS certificates for internal and external endpoints.",
                ],
                f"{key_path}: require" if "mode" in key_path else f"{key_path}: true",
            ),
            "SEC-006": (
                f"Upgrade '{key_path}' endpoint to HTTPS",
                [
                    "Switch the endpoint scheme from http:// to https://.",
                    "Verify webhook signature verification remains enabled.",
                ],
                f"{key_path}: https://hooks.example.com/webhooks/payments",
            ),
            "SEC-007": (
                f"Restrict CORS origins in {target_label}",
                [
                    "Replace wildcard '*' with explicit trusted production domains.",
                    "Avoid allowing arbitrary subdomains unless strictly required.",
                ],
                f"{key_path}: [\"https://app.example.com\"]",
            ),
            "SEC-008": (
                f"Enable '{key_path}' in {target_label}",
                [
                    f"Set '{key_path}' to true to restore security enforcement and audit trails.",
                ],
                f"{key_path}: true",
            ),
            "SEC-009": (
                f"Update '{key_path}' away from localhost",
                [
                    f"Point '{key_path}' to the managed {target_label} service hostname.",
                ],
                f"{key_path}: prod-service.internal",
            ),
            "SEC-010": (
                f"Reduce log verbosity at '{key_path}'",
                [
                    f"Set '{key_path}' to INFO or WARNING in {target_label}.",
                ],
                f"{key_path}: INFO",
            ),
            "ENV-001": (
                f"Define resilience guard '{key_path}' in {target_label}",
                [
                    f"Explicitly configure '{key_path}' rather than relying on library defaults.",
                    "Align timeout/pool bounds with expected target load.",
                ],
                f"{key_path}: 30",
            ),
            "ENV-002": (
                f"Standardize data type for '{key_path}'",
                [
                    f"Align '{key_path}' to the expected primitive type across all environments.",
                    "Quote or unquote YAML/INI scalars carefully so integers and booleans match schema.",
                ],
                f"{key_path}: 8080",
            ),
        }

        title, steps, snippet = action_catalog.get(
            rule_id,
            (
                finding.get("title", f"Review '{key_path}'"),
                [f"Inspect '{key_path}' in {target_label} and align with environment policy."],
                f"{key_path}: <review-value>",
            ),
        )

        return {
            "rule_id": rule_id,
            "severity": finding.get("severity", "medium"),
            "category": "Security" if rule_id.startswith("SEC") else "Operations",
            "key_path": key_path,
            "title": title,
            "summary": finding.get("description", ""),
            "impact": finding.get("impact", ""),
            "steps": steps,
            "snippet": snippet,
        }

    @staticmethod
    def _suggest_snippet(key_path: str, sample_value: Any) -> str:
        if any(tok in key_path.lower() for tok in ("password", "secret", "token", "key")):
            env_var = key_path.upper().replace(".", "_").replace("-", "_")
            return f"{key_path}: ${{{env_var}}}"
        return f"{key_path}: {sample_value}"
