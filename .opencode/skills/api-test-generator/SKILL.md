---
name: api-test-generator
description: Generate or repair pytest and Schemathesis API tests from manifests, OpenAPI schemas, or observed endpoint contracts.
license: MIT
compatibility: opencode
metadata:
  audience: qa-engineers
  workflow: api-testing
---

## What I Do

Use this skill when creating or maintaining API tests.

## Workflow

1. Prefer OpenAPI/Schemathesis when a schema exists.
2. If no schema exists, generate explicit `httpx`/pytest contract tests from the
   target manifest.
3. For each endpoint, verify:
   - expected status code
   - required JSON keys or response shape
   - auth failure behavior for protected endpoints
   - idempotent or repeated-call behavior for high-criticality endpoints
4. Keep secrets out of fixtures. Read tokens from `TARGET_AUTH_TOKEN`.
5. On failure, preserve the failing evidence and classify it as product bug,
   test bug, flake, or environment issue.

## Anti-Patterns

- Do not assert only that the response is non-empty.
- Do not accept any 2xx status when the contract specifies one status.
- Do not print full auth headers or API keys in logs.

