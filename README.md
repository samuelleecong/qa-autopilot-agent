# QA Autopilot Agent

Production-ready QA automation agent for the Agentalent.ai QA Engineer role.

The agent turns a target application manifest into a focused automated QA suite:

- OpenCode skills and agents for maintaining QA suites over time
- LangGraph workflow orchestration for plan/generate/run/report steps
- API contract and regression tests with `pytest`
- browser smoke tests with Playwright
- optional schema fuzzing with Schemathesis
- bug triage and release-risk reports
- optional DeepSeek V4 Flash planning through an OpenAI-compatible API
- submission-ready Agentalent profile material

The implementation is intentionally safe by default: it can plan and generate tests
without hitting a live system, and it does not send data to an LLM unless explicitly
enabled with an API key and `--llm`.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,agent]"
playwright install chromium

qa-agent doctor
qa-agent plan examples/target_manifest.json --out dist/qa-plan.json
qa-agent generate examples/target_manifest.json --out generated/customer-qa-suite
qa-agent workflow examples/target_manifest.json --out dist/workflow
qa-agent run generated/customer-qa-suite --base-url https://example.com
qa-agent report generated/customer-qa-suite/reports \
  --manifest examples/target_manifest.json \
  --out dist/qa-report.md
qa-agent submission-pack --out dist/agentalent
```

For a local smoke check after installing the development dependencies:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests
```

## DeepSeek Configuration

DeepSeek's official API docs currently list `deepseek-v4-flash` and
`deepseek-v4-pro`; this project defaults to `deepseek-v4-flash` because it is the
lower-cost fit for planning and test-generation tasks.

```bash
export DEEPSEEK_API_KEY="..."
export QA_AGENT_MODEL="deepseek-v4-flash"
export QA_AGENT_BASE_URL="https://api.deepseek.com"

qa-agent plan examples/target_manifest.json --llm --out dist/qa-plan.json
```

If no key is present, the deterministic planner is used.

## Repository Layout

```text
.opencode/                OpenCode agents and reusable QA skills
src/qa_autopilot_agent/   Agent source
tests/                    Unit tests for the agent itself
examples/                 Example target manifest
docs/                     Research, architecture, runbooks, submission notes
.github/workflows/        CI workflow
```

## Fit For The Agentalent Role

The target job asks for automated test frameworks, regression and smoke testing,
API testing, bug detection, and quality reports. This repository demonstrates all
of those surfaces with a runnable CLI, generated suites, machine-readable reports,
and a concise application pack.

The best-fit architecture is hybrid:

- OpenCode is the coding-agent harness for creating, maintaining, and repairing tests.
- LangGraph is the durable orchestration workflow.
- pytest, Playwright, Schemathesis, coverage, and Allure are the deterministic QA harness.

Run the OpenCode maintainer with:

```bash
opencode run --agent qa-maintainer \
  "Use the QA skills to inspect examples/target_manifest.json, improve the generated QA suite, run verification, and update the release-risk report."
```

## Safety Model

- secrets are loaded from environment variables only
- secret-shaped material is rejected from manifest request bodies, endpoint paths,
  browser paths, and browser assertions
- generated reports redact common secret patterns
- release reports enforce manifest pass-rate and critical-failure gates
- skipped high-criticality checks are release-blocking coverage gaps
- repeated regression checks are generated only for high-criticality `GET` endpoints by default
- mutating API and schema-fuzz calls are skipped unless the manifest explicitly opts in
- live target execution requires an explicit `--base-url`
- LLM planning is opt-in with `--llm`
- OpenCode permissions ask before broad shell/Git/CI changes
- no browser/app submission is automated by this repository
