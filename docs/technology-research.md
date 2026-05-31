# Technology Research

## Recommendation

Use a pragmatic Python stack:

- OpenCode as the coding-agent harness for creating, maintaining, and repairing QA suites.
- `pytest` as the core harness for API, smoke, and regression tests.
- `langgraph` as the explicit state-machine backbone for production plan/run/report workflows.
- Playwright Python for browser smoke tests and direct REST checks.
- `pytest-json-report`, JUnit XML, and Allure output for machine-readable and human-readable reports.
- Optional Schemathesis/Hypothesis for OpenAPI fuzzing when the target exposes a schema.
- Optional Pydantic AI for model-agnostic, typed LLM planning with DeepSeek via OpenAI-compatible APIs.
- Ruff, mypy, GitHub Actions, and Docker for production packaging and CI.

## DeepSeek Model Reality

DeepSeek's official API docs list `deepseek-v4-flash` and `deepseek-v4-pro` with an
OpenAI-format base URL of `https://api.deepseek.com`. The docs also say legacy
`deepseek-chat` and `deepseek-reasoner` names map to V4 Flash modes and will be
deprecated later. This repo therefore defaults to `deepseek-v4-flash`.

Source: https://api-docs.deepseek.com/quick_start/pricing

## Why This Stack

The Agentalent role is not asking for a conversational bot; it is asking for an
agent that can create and run automated tests, detect bugs, and produce quality
reports. A deterministic QA harness should own execution. LangGraph provides the
production state machine around that harness, while the LLM helps plan and
annotate without owning pass/fail decisions.

OpenCode is the best operator layer because the role explicitly requires ongoing
test-framework maintenance, not only one-shot test generation. OpenCode's current
docs support repo-local `SKILL.md` skills and agent permissions, so the agent can
load targeted QA behaviors while keeping file edits and shell commands bounded.

Sources:

- https://dev.opencode.ai/docs/skills
- https://opencode.ai/docs/agents/

Playwright's Python docs explicitly support both browser automation and direct
API testing through pytest fixtures, which covers the job's smoke, regression,
and API-testing requirements without splitting the stack across languages.

Source: https://playwright.dev/python/docs/api-testing

Pydantic AI supports model-agnostic agents and OpenAI-compatible providers,
including DeepSeek, which gives a clean path for optional LLM planning without
hard-coding a single vendor.

Sources:

- https://pydantic.dev/docs/ai/models/overview/
- https://pydantic.dev/docs/ai/models/openai/

For reports, `pytest-json-report` produces structured JSON that can be consumed
by dashboards or this agent's summarizer, while Allure provides polished HTML
test reports for stakeholders.

Sources:

- https://pypi.org/project/pytest-json-report/
- https://allurereport.org/docs/pytest/

## Rejected Alternatives

- Hand-rolled orchestration only: acceptable for a prototype, but weaker for a
  production hiring demo than an explicit state graph with named plan/generate/run/report nodes.
- OpenCode as the only runtime: excellent for code maintenance, but too nondeterministic
  as the source of QA pass/fail truth. It should operate over deterministic test artifacts.
- CrewAI-style multi-agent crews: attractive demo surface, but less useful than
  reliable test generation, execution logs, and report artifacts for this role.
- Browser-only automation: misses the API-testing requirement and is slower and
  flakier than API-level regression checks.
- LLM-only bug detection: not auditable enough. The repo treats test failures as
  the source of truth and lets the LLM assist with prioritization only.
