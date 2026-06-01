# Architecture

## Flow

1. OpenCode maintainer loads the project QA skills and inspects the target.
2. LangGraph loads a target manifest.
3. The planner builds a QA plan using deterministic rules, optionally augmented by DeepSeek.
4. The generator creates a pytest/Playwright/Schemathesis-ready test suite.
5. The runner executes the generated suite against an explicit target base URL.
6. The reporter normalizes JUnit/JSON reports into a release-risk report and bug list.
7. OpenCode can repair tests or add coverage using the repo skills.
8. The submission pack is generated for Agentalent.

## Boundaries

- `models.py`: typed data structures and manifest parsing.
- `planner.py`: deterministic QA planning and optional LLM integration.
- `workflow.py`: LangGraph state machine tying plan, generate, execute, report, and submission-pack nodes.
- `generator.py`: writes customer-facing pytest/Playwright suites.
- `runner.py`: invokes pytest and stores structured artifacts.
- `reporter.py`: converts test output into release and bug reports.
- `submission.py`: creates the Agentalent-ready profile material.
- `llm.py`: minimal DeepSeek/OpenAI-compatible client.
- `.opencode/`: OpenCode agents and reusable QA skills for ongoing suite maintenance.

## Security

- No credentials in manifests.
- Secret-shaped material in request bodies, endpoint paths, browser paths, and
  browser assertions is rejected during manifest parsing.
- Environment variables are the only supported secret source.
- Reports pass through redaction before being written.
- Release decisions enforce the manifest's pass-rate and critical-failure gates.
- Skipped high-criticality checks are treated as release-blocking coverage gaps.
- Repeated regression probes are generated only for high-criticality `GET`
  endpoints or endpoints marked `safe_to_mutate`.
- Mutating contract and schema-fuzz calls are skipped unless the manifest
  explicitly marks the endpoint or schema as safe for live mutation.
- Schema fuzzing uses the same explicit `base_url` fixture as the rest of the
  generated suite.
- LLM planning is disabled unless `--llm` is set.
- The generated suite requires `TARGET_BASE_URL` or `--base-url`; it does not
  guess production targets.

## LangGraph Workflow

`qa-agent workflow examples/target_manifest.json --out dist/workflow` prepares the
full plan, generated suite, and Agentalent materials. Add `--execute --base-url
https://target.example` to run the generated suite and produce a report.

## OpenCode Harness

OpenCode is the right layer for the role's "develop and maintain automated
testing frameworks" requirement because it can inspect a customer repository,
load domain-specific QA skills, edit test files, and run verification. It is not
used as the source of pass/fail truth; pytest, Playwright, Schemathesis, coverage,
and report artifacts remain authoritative.

Use:

```bash
opencode run --agent qa-maintainer \
  "Use the QA skills to improve this target's smoke, regression, API, and report coverage."
```
