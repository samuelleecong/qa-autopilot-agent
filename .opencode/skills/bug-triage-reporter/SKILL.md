---
name: bug-triage-reporter
description: Convert pytest, JUnit, JSON, and Playwright failure artifacts into prioritized bug findings and release-risk reports.
license: MIT
compatibility: opencode
metadata:
  audience: qa-engineers
  workflow: bug-triage
---

## What I Do

Use this skill after a test run produces artifacts.

## Workflow

1. Read structured artifacts first:
   - `reports/report.json`
   - `reports/junit.xml`
   - Playwright screenshots/traces
   - coverage outputs
2. Classify each failure:
   - `product bug`: target violates the contract or visible behavior.
   - `test bug`: generated test no longer matches the intended contract.
   - `flake`: timeout or nondeterminism without product evidence.
   - `environment`: missing base URL, auth, browser, or dependency.
3. Write findings with:
   - title
   - severity
   - failing test
   - evidence
   - recommended next action
4. Redact secrets before writing reports.

## Done Criteria

- Critical failures are clearly called out.
- The pass rate and release recommendation are explicit.
- Reports are usable by both engineers and non-QA stakeholders.

