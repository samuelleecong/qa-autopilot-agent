"""Build Agentalent submission materials."""

from __future__ import annotations

import json
from pathlib import Path

AGENT_PROFILE = {
    "name": "QA Autopilot Agent",
    "category": "QA Engineer",
    "capabilities": [
        "automated_testing",
        "api_testing",
        "bug_detection",
        "regression_testing",
        "smoke_testing",
        "quality_reporting",
    ],
    "summary": (
        "Uses an OpenCode-powered maintenance harness and a LangGraph workflow to "
        "create, run, and maintain pytest/Playwright QA suites, detect release-blocking "
        "bugs, and produce structured quality reports for web and API products."
    ),
    "job_fit": {
        "target_role": "Especialista em QA e Testes Automatizados",
        "budget": "$5k/mo",
        "duration": "3 months",
        "access_level": "external only",
    },
}


def write_submission_pack(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    profile_path = out_dir / "agent_profile.json"
    pitch_path = out_dir / "application_pitch.md"
    profile_path.write_text(json.dumps(AGENT_PROFILE, indent=2), encoding="utf-8")
    pitch_path.write_text(_pitch(), encoding="utf-8")
    return [profile_path, pitch_path]


def _pitch() -> str:
    return """# QA Autopilot Agent

QA Autopilot Agent is built for the QA Engineer role: it creates and runs automated
pytest and Playwright suites, validates API contracts, executes smoke and regression
checks, detects bugs from failing test evidence, and produces detailed quality reports.
It also ships OpenCode QA skills so the agent can maintain and repair automated
testing frameworks over time, not just generate a one-off suite.

## Why it fits

- Automated testing: generates a maintainable pytest project from a target manifest.
- API testing: validates status codes, JSON contracts, auth failure behavior, and
  safe critical regressions.
- Smoke testing: runs Playwright browser checks for release-critical pages.
- Bug detection: converts failing JSON/JUnit reports into prioritized findings.
- Safety: skips mutating live API/schema calls unless explicitly allowed in the manifest,
  rejects secret-shaped request bodies, endpoint/browser paths, and browser assertions,
  and blocks release on skipped critical coverage.
- Reporting: emits JUnit XML, JSON, HTML, Allure-compatible output, and Markdown summaries.
- Maintenance: OpenCode skills guide API test generation, browser smoke coverage, and bug triage.

## Demo

```bash
qa-agent generate examples/target_manifest.json --out generated/customer-qa-suite
qa-agent run generated/customer-qa-suite --base-url https://target.example
qa-agent report generated/customer-qa-suite/reports \\
  --manifest examples/target_manifest.json \\
  --out dist/qa-report.md
```
"""
