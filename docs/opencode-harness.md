# OpenCode Harness

## Positioning

The best production architecture for this role is a hybrid:

- OpenCode is the coding-agent operator that creates, maintains, and repairs QA suites.
- LangGraph is the deterministic workflow that sequences plan, generate, run, triage, and report.
- pytest, Playwright, Schemathesis, coverage, and Allure are the test execution harness.

OpenCode should not be the test runner. Its job is to reason over the codebase,
load focused QA skills, modify tests safely, and run verification commands. The
test harness remains deterministic so quality results are auditable.

## Project Artifacts

- `opencode.json`: default and agent-scoped permissions.
- `.opencode/agents/qa-maintainer.md`: main maintenance agent.
- `.opencode/agents/qa-reviewer.md`: read-only review subagent.
- `.opencode/skills/qa-test-architect/SKILL.md`: QA plan design.
- `.opencode/skills/api-test-generator/SKILL.md`: API/Schemathesis test generation.
- `.opencode/skills/browser-smoke-generator/SKILL.md`: Playwright smoke test generation.
- `.opencode/skills/bug-triage-reporter/SKILL.md`: failure triage and report writing.

## Suggested OpenCode Command

```bash
opencode run --agent qa-maintainer \
  "Use the QA skills to inspect examples/target_manifest.json, generate or repair the QA suite, run pytest, and update the release-risk report."
```

## Permission Model

The repo allows the QA maintainer to edit tests, generated suites, and agent source,
but asks before broad shell commands, Git mutation, CI edits, or unexpected files.
The reviewer agent cannot edit files.

## Production Loop

1. `qa-agent workflow examples/target_manifest.json --out dist/workflow`
2. OpenCode maintainer reviews and improves the generated suite using repo skills.
3. `qa-agent workflow examples/target_manifest.json --out dist/workflow --execute --base-url <target>`
4. OpenCode triages failures and proposes product/test/environment classification.
5. Reviewer agent checks whether the evidence supports release.

