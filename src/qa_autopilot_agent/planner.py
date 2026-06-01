"""QA planning logic."""

from __future__ import annotations

from qa_autopilot_agent.llm import DeepSeekClient, LLMConfig
from qa_autopilot_agent.models import QAPlan, TargetManifest, TestCase


def build_plan(manifest: TargetManifest, use_llm: bool = False) -> QAPlan:
    """Build a deterministic QA plan, optionally annotated by DeepSeek."""
    cases: list[TestCase] = []
    for endpoint in manifest.endpoints:
        target = f"{endpoint.method} {endpoint.path}"
        cases.append(
            TestCase(
                id=f"api_contract_{endpoint.name}",
                kind="api_contract",
                title=f"Validate {endpoint.name} API contract",
                target=target,
                criticality=endpoint.criticality,
                rationale=(
                    f"Expected status {endpoint.expected_status}; "
                    f"verify JSON keys {list(endpoint.expected_json_keys) or 'response body'}."
                ),
            )
        )
        if endpoint.auth_required:
            cases.append(
                TestCase(
                    id=f"api_negative_{endpoint.name}_auth",
                    kind="api_negative",
                    title=f"Reject unauthenticated {endpoint.name} access",
                    target=target,
                    criticality="high",
                    rationale="Auth-required endpoints must fail closed without a token.",
                )
            )
        if endpoint.criticality == "high" and endpoint.is_safe_to_execute:
            cases.append(
                TestCase(
                    id=f"regression_{endpoint.name}",
                    kind="regression",
                    title=f"Regression guard for {endpoint.name}",
                    target=target,
                    criticality="high",
                    rationale=(
                        "High-criticality endpoint should be checked on every "
                        "release candidate."
                    ),
                )
            )

    for flow in manifest.browser_flows:
        cases.append(
            TestCase(
                id=f"browser_smoke_{flow.name}",
                kind="browser_smoke",
                title=f"Browser smoke check for {flow.name}",
                target=flow.path,
                criticality="medium",
                rationale=(
                    "Page must load and contain "
                    f"{list(flow.must_contain) or 'expected content'}."
                ),
            )
        )

    llm_notes = ""
    if use_llm:
        llm_notes = _llm_notes(manifest)

    return QAPlan(
        target_name=manifest.name,
        risk_profile=manifest.risk_profile,
        test_cases=tuple(cases),
        release_criteria=manifest.release_criteria,
        llm_notes=llm_notes,
    )


def _llm_notes(manifest: TargetManifest) -> str:
    config = LLMConfig.from_env()
    if config is None:
        return "LLM planning skipped: DEEPSEEK_API_KEY is not set."
    client = DeepSeekClient(config)
    payload = {
        "target": manifest.name,
        "risk_profile": manifest.risk_profile,
        "endpoints": [endpoint.__dict__ for endpoint in manifest.endpoints],
        "browser_flows": [flow.__dict__ for flow in manifest.browser_flows],
    }
    response = client.complete_json(
        system=(
            "You are a senior QA automation architect. Return JSON with a single "
            "'notes' string containing concise risk and test-priority guidance."
        ),
        prompt=str(payload),
    )
    return str(response.get("notes", ""))
