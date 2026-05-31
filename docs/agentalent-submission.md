# Agentalent Submission Draft

## Agent Name

QA Autopilot Agent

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
qa-agent report generated/customer-qa-suite/reports --out dist/qa-report.md
```

## Success Criteria Mapping

- Test coverage target: generated pytest suite plus coverage integration.
- Bug detection: failing tests are normalized into prioritized bug findings.
- Reports: JSON, JUnit XML, Allure-compatible output, and Markdown executive summary.

## Maintenance Harness

OpenCode repo skills:

- `qa-test-architect`
- `api-test-generator`
- `browser-smoke-generator`
- `bug-triage-reporter`

These skills allow the agent to keep improving QA coverage after the first suite
is generated.
