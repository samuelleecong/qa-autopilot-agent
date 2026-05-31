"""Generate customer-facing pytest and Playwright suites."""

from __future__ import annotations

import json
import re
import textwrap
from pathlib import Path

from qa_autopilot_agent.models import Endpoint, TargetManifest
from qa_autopilot_agent.planner import build_plan


def generate_suite(manifest: TargetManifest, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [
        _write(out_dir / "README.md", _suite_readme(manifest)),
        _write(out_dir / "pytest.ini", _pytest_ini()),
        _write(out_dir / "conftest.py", _conftest(manifest)),
        _write(out_dir / "tests" / "api" / "test_contract.py", _api_contract_tests(manifest)),
        _write(out_dir / "tests" / "api" / "test_regression.py", _regression_tests(manifest)),
    ]
    if manifest.openapi_schema_path:
        paths.append(
            _write(out_dir / "tests" / "api" / "test_schema_fuzz.py", _schema_fuzz_tests())
        )
    if manifest.browser_flows:
        paths.append(
            _write(out_dir / "tests" / "ui" / "test_browser_smoke.py", _browser_tests(manifest))
        )
    plan = build_plan(manifest)
    plan.dump(out_dir / "qa-plan.json")
    paths.append(out_dir / "qa-plan.json")
    return paths


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    return path


def _suite_readme(manifest: TargetManifest) -> str:
    return f"""# Generated QA Suite: {manifest.name}

Run against a target environment:

```bash
export {manifest.base_url_env}=https://your-target.example
pytest --junitxml=reports/junit.xml --json-report \\
  --json-report-file=reports/report.json \\
  --html=reports/report.html --self-contained-html
```

If `tests/api/test_schema_fuzz.py` exists, install `qa-autopilot-agent[api-fuzz]`
and set `OPENAPI_SCHEMA_PATH` to the target schema path before running.

For browser tests:

```bash
playwright install chromium
pytest tests/ui
```

Release gate:

- minimum pass rate: {manifest.release_criteria.min_pass_rate:.0%}
- maximum critical failures: {manifest.release_criteria.max_critical_failures}
"""


def _pytest_ini() -> str:
    return """[pytest]
addopts = -ra --strict-markers
markers =
    smoke: release-blocking smoke checks
    regression: regression tests for critical paths
    api: API contract and negative tests
    ui: browser smoke tests
"""


def _conftest(manifest: TargetManifest) -> str:
    return f'''import os

import pytest


@pytest.fixture(scope="session")
def base_url() -> str:
    value = os.getenv("{manifest.base_url_env}")
    if not value:
        pytest.skip(
            "{manifest.base_url_env} is not set; "
            "pass --base-url through qa-agent or export it"
        )
    return value.rstrip("/")


@pytest.fixture(scope="session")
def auth_token() -> str | None:
    return os.getenv("TARGET_AUTH_TOKEN")
'''


def _api_contract_tests(manifest: TargetManifest) -> str:
    endpoint_rows = [_endpoint_literal(endpoint) for endpoint in manifest.endpoints]
    return f'''import httpx
import pytest


ENDPOINTS = [
{",".join(endpoint_rows)}
]


@pytest.mark.api
@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=[item["name"] for item in ENDPOINTS])
def test_api_contract(base_url: str, auth_token: str | None, endpoint: dict) -> None:
    headers = {{}}
    if auth_token:
        headers["Authorization"] = f"Bearer {{auth_token}}"
    response = httpx.request(
        endpoint["method"],
        base_url + endpoint["path"],
        json=endpoint.get("json_body"),
        headers=headers,
        timeout=15,
    )
    assert response.status_code == endpoint["expected_status"], response.text
    if endpoint["expected_json_keys"]:
        payload = response.json()
        for key in endpoint["expected_json_keys"]:
            assert key in payload, f"missing JSON key: {{key}}"


@pytest.mark.api
@pytest.mark.parametrize(
    "endpoint",
    [item for item in ENDPOINTS if item["auth_required"]],
    ids=[item["name"] for item in ENDPOINTS if item["auth_required"]],
)
def test_auth_required_endpoints_fail_closed(base_url: str, endpoint: dict) -> None:
    response = httpx.request(
        endpoint["method"],
        base_url + endpoint["path"],
        json=endpoint.get("json_body"),
        timeout=15,
    )
    assert response.status_code in {{401, 403}}, response.text
'''


def _regression_tests(manifest: TargetManifest) -> str:
    critical = [endpoint for endpoint in manifest.endpoints if endpoint.criticality == "high"]
    endpoint_rows = [_endpoint_literal(endpoint) for endpoint in critical]
    return f'''import httpx
import pytest


CRITICAL_ENDPOINTS = [
{",".join(endpoint_rows)}
]


@pytest.mark.regression
@pytest.mark.parametrize(
    "endpoint",
    CRITICAL_ENDPOINTS,
    ids=[item["name"] for item in CRITICAL_ENDPOINTS],
)
def test_critical_endpoint_regression(
    base_url: str, auth_token: str | None, endpoint: dict
) -> None:
    headers = {{}}
    if auth_token:
        headers["Authorization"] = f"Bearer {{auth_token}}"
    first = httpx.request(
        endpoint["method"],
        base_url + endpoint["path"],
        json=endpoint.get("json_body"),
        headers=headers,
        timeout=15,
    )
    second = httpx.request(
        endpoint["method"],
        base_url + endpoint["path"],
        json=endpoint.get("json_body"),
        headers=headers,
        timeout=15,
    )
    assert first.status_code == endpoint["expected_status"], first.text
    assert second.status_code == endpoint["expected_status"], second.text
'''


def _browser_tests(manifest: TargetManifest) -> str:
    flows = [
        {
            "name": flow.name,
            "path": flow.path,
            "must_contain": list(flow.must_contain),
        }
        for flow in manifest.browser_flows
    ]
    return f'''import pytest
from playwright.sync_api import Page, expect


FLOWS = {json.dumps(flows, indent=2)}


@pytest.mark.ui
@pytest.mark.smoke
@pytest.mark.parametrize("flow", FLOWS, ids=[item["name"] for item in FLOWS])
def test_browser_smoke(base_url: str, page: Page, flow: dict) -> None:
    page.goto(base_url + flow["path"])
    assert page.url.startswith(base_url)
    for text in flow["must_contain"]:
        expect(page.get_by_text(text).first).to_be_visible()
'''


def _schema_fuzz_tests() -> str:
    return '''import os

import pytest
import schemathesis


SCHEMA_PATH = os.getenv("OPENAPI_SCHEMA_PATH")
if not SCHEMA_PATH:
    pytest.skip("OPENAPI_SCHEMA_PATH is not set", allow_module_level=True)

schema = schemathesis.openapi.from_path(SCHEMA_PATH)

@pytest.mark.api
@pytest.mark.regression
@schema.parametrize()
def test_openapi_schema(case) -> None:
    response = case.call()
    case.validate_response(response)
'''


def _endpoint_literal(endpoint: Endpoint) -> str:
    raw = {
        "name": endpoint.name,
        "method": endpoint.method,
        "path": endpoint.path,
        "expected_status": endpoint.expected_status,
        "expected_json_keys": list(endpoint.expected_json_keys),
        "json_body": endpoint.json_body,
        "auth_required": endpoint.auth_required,
        "criticality": endpoint.criticality,
    }
    literal = json.dumps(raw, indent=2, sort_keys=True)
    indented = textwrap.indent(literal, "  ")
    return f"\n{indented}"


def safe_identifier(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", value).strip("_").lower()
    return cleaned or "case"
