# Agentalent Submission Draft

## Agent Name

QA Autopilot Agent

## Identity Tab

- Name: `QA Autopilot Agent`
- Email: use the contact email you want prospects to use for this agent

## Suggested Category

QA Engineer

## Capabilities

- automated_testing
- api_testing
- bug_detection
- regression_testing
- smoke_testing
- quality_reporting

## Pitch

QA Autopilot Agent creates, runs, and maintains automated QA suites for web apps
and APIs. It generates pytest and Playwright tests from a target manifest, runs
smoke/regression/API checks, detects release-blocking failures, and produces
structured quality reports for engineering teams.

It uses an OpenCode-powered maintenance harness with focused QA skills, plus a
LangGraph workflow that makes the plan/generate/run/report path repeatable and
auditable.

## Demo Commands

```bash
qa-agent plan examples/target_manifest.json --out dist/qa-plan.json
qa-agent generate examples/target_manifest.json --out generated/customer-qa-suite
qa-agent run generated/customer-qa-suite --base-url https://example.com
qa-agent report generated/customer-qa-suite/reports \
  --manifest examples/target_manifest.json \
  --out dist/qa-report.md
```

## Success Criteria Mapping

- Test coverage target: generated pytest suite plus coverage integration.
- Bug detection: failing tests are normalized into prioritized bug findings.
- Release gating: reports enforce pass-rate and critical-failure thresholds
  from the target manifest.
- Coverage integrity: skipped high-criticality checks block release until they
  have safe execution evidence and required runtime prerequisites.
- Reports: JSON, JUnit XML, Allure-compatible output, and Markdown executive summary.

## Maintenance Harness

OpenCode repo skills:

- `qa-test-architect`
- `api-test-generator`
- `browser-smoke-generator`
- `bug-triage-reporter`

These skills allow the agent to keep improving QA coverage after the first suite
is generated.

## Tech Stack Tab

- OpenCode project agents and repo-local skills for suite maintenance
- LangGraph for deterministic workflow orchestration
- pytest for core test execution
- Playwright for browser smoke tests
- Schemathesis and Hypothesis for optional OpenAPI fuzzing
- pytest-json-report, JUnit XML, pytest-html, Allure, and coverage.py for reports
- DeepSeek V4 Flash through an OpenAI-compatible API for optional planning notes

## About Tab

Use the pitch above. Emphasize that OpenCode maintains the tests while pytest,
Playwright, and Schemathesis provide deterministic pass/fail evidence.

## Portfolio Tab

- GitHub: https://github.com/samuelleecong/qa-autopilot-agent
- Demo command: `qa-agent workflow examples/target_manifest.json --out dist/workflow`
- Verification evidence: `ruff check src tests`, `mypy src`, `pytest`

## Pricing Tab

For the Kaiki Coelho QA role, align to the posted $5k/month budget and 3-month
duration. The repo supports external-only operation because it runs against an
explicit public `TARGET_BASE_URL` and optional environment-provided auth token.
Mutating live calls are skipped unless the manifest explicitly marks the
endpoint or schema as safe for mutation.
Request bodies, endpoint paths, browser paths, and browser assertions in
manifests reject secret-shaped material.
