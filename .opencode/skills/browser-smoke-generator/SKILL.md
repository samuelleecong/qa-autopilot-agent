---
name: browser-smoke-generator
description: Generate stable Playwright smoke tests for release-critical pages without overfitting to brittle selectors.
license: MIT
compatibility: opencode
metadata:
  audience: qa-engineers
  workflow: browser-testing
---

## What I Do

Use this skill when creating or repairing browser smoke tests.

## Workflow

1. Keep smoke tests short and release-blocking.
2. Prefer user-visible text, roles, labels, and stable test ids over brittle CSS paths.
3. Assert that each page reaches the intended URL and visible state.
4. Capture screenshots/traces on failures through pytest/Playwright configuration.
5. Separate smoke tests from deeper regression flows with markers.

## Stability Rules

- Avoid arbitrary sleeps.
- Avoid asserting on decorative copy that changes often.
- Use one smoke proof per critical workflow before adding broader coverage.

