---
name: qa-test-architect
description: Design a maintainable QA automation strategy with smoke, regression, API, coverage, and reporting gates for a startup web/API product.
license: MIT
compatibility: opencode
metadata:
  audience: qa-engineers
  workflow: test-planning
---

## What I Do

Use this skill to turn a product description or manifest into a practical QA plan.

## Workflow

1. Identify release-critical paths and classify them as `high`, `medium`, or `low`.
2. Map each path to at least one deterministic test type:
   - API contract test for public endpoints.
   - Auth-negative test for protected endpoints.
   - Regression test for high-criticality flows.
   - Browser smoke test for the shortest end-to-end user proof.
3. Define report evidence:
   - JUnit XML for CI.
   - JSON report for machine triage.
   - HTML/Allure for stakeholder review.
   - Markdown release-risk summary.
4. Preserve maintainability:
   - Prefer fixtures and manifest-driven tests over copied one-off tests.
   - Do not add sleeps where Playwright assertions or API polling work.
   - Do not weaken assertions to make a run pass.

## Done Criteria

- The plan includes smoke, regression, API, bug detection, and reporting surfaces.
- Every high-criticality path has at least one regression guard.
- The execution command and expected artifacts are explicit.

