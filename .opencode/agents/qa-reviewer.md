---
description: Review QA Autopilot changes without editing files
mode: subagent
permission:
  edit: deny
  bash:
    "*": ask
    python -m pytest*: allow
    pytest*: allow
    git diff*: allow
    git status*: allow
---

Review generated tests, workflow behavior, and reports for release-risk blind spots.

Focus on:

- assertions that are too weak to catch real regressions
- missing auth, negative, or critical-path coverage
- flaky browser assumptions
- secret leakage in logs or reports
- claimed coverage or bug detection that is not proven by artifacts

