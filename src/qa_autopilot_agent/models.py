"""Typed models for target manifests, QA plans, and reports."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from qa_autopilot_agent.security import contains_secret_material

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
Criticality = Literal["low", "medium", "high"]
TestKind = Literal["api_contract", "api_negative", "browser_smoke", "regression"]
ReleaseStatus = Literal["PASS", "BLOCK"]

ENV_VAR_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True)
class Endpoint:
    name: str
    method: HttpMethod
    path: str
    expected_status: int = 200
    expected_json_keys: tuple[str, ...] = ()
    json_body: dict[str, Any] | None = None
    auth_required: bool = False
    criticality: Criticality = "medium"
    safe_to_mutate: bool = False

    @staticmethod
    def from_dict(raw: dict[str, Any]) -> Endpoint:
        method = str(raw.get("method", "GET")).upper()
        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            raise ValueError(f"Unsupported method: {method}")
        path = str(raw.get("path", ""))
        if not path.startswith("/"):
            raise ValueError(f"Endpoint path must start with '/': {path}")
        if contains_secret_material(path):
            raise ValueError(
                "Endpoint path cannot contain secret-shaped material; "
                "use environment variables for credentials"
            )
        criticality = str(raw.get("criticality", "medium")).lower()
        if criticality not in {"low", "medium", "high"}:
            raise ValueError(f"Unsupported criticality: {criticality}")
        json_body = raw.get("json_body")
        if contains_secret_material(json_body):
            raise ValueError(
                "Endpoint json_body cannot contain secret-shaped keys or values; "
                "use environment variables for credentials"
            )
        return Endpoint(
            name=str(raw["name"]),
            method=method,  # type: ignore[arg-type]
            path=path,
            expected_status=int(raw.get("expected_status", 200)),
            expected_json_keys=tuple(str(key) for key in raw.get("expected_json_keys", [])),
            json_body=json_body,
            auth_required=bool(raw.get("auth_required", False)),
            criticality=criticality,  # type: ignore[arg-type]
            safe_to_mutate=bool(raw.get("safe_to_mutate", False)),
        )

    @property
    def is_mutating(self) -> bool:
        return self.method in {"POST", "PUT", "PATCH", "DELETE"}

    @property
    def is_safe_to_execute(self) -> bool:
        return not self.is_mutating or self.safe_to_mutate


@dataclass(frozen=True)
class BrowserFlow:
    name: str
    path: str
    must_contain: tuple[str, ...] = ()

    @staticmethod
    def from_dict(raw: dict[str, Any]) -> BrowserFlow:
        path = str(raw.get("path", "/"))
        if not path.startswith("/"):
            raise ValueError(f"Browser flow path must start with '/': {path}")
        must_contain = tuple(str(item) for item in raw.get("must_contain", []))
        if contains_secret_material(path) or contains_secret_material(must_contain):
            raise ValueError(
                "Browser flow path and assertions cannot contain secret-shaped material"
            )
        return BrowserFlow(
            name=str(raw["name"]),
            path=path,
            must_contain=must_contain,
        )


@dataclass(frozen=True)
class ReleaseCriteria:
    min_pass_rate: float = 0.95
    max_critical_failures: int = 0

    @staticmethod
    def from_dict(raw: dict[str, Any] | None) -> ReleaseCriteria:
        raw = raw or {}
        min_pass_rate = float(raw.get("min_pass_rate", 0.95))
        max_critical_failures = int(raw.get("max_critical_failures", 0))
        if not 0 <= min_pass_rate <= 1:
            raise ValueError("release_criteria.min_pass_rate must be between 0 and 1")
        if max_critical_failures < 0:
            raise ValueError("release_criteria.max_critical_failures cannot be negative")
        return ReleaseCriteria(
            min_pass_rate=min_pass_rate,
            max_critical_failures=max_critical_failures,
        )


@dataclass(frozen=True)
class TargetManifest:
    name: str
    base_url_env: str = "TARGET_BASE_URL"
    openapi_schema_path: str | None = None
    allow_schema_mutations: bool = False
    risk_profile: str = ""
    endpoints: tuple[Endpoint, ...] = ()
    browser_flows: tuple[BrowserFlow, ...] = ()
    release_criteria: ReleaseCriteria = field(default_factory=ReleaseCriteria)

    @staticmethod
    def from_dict(raw: dict[str, Any]) -> TargetManifest:
        endpoints = tuple(Endpoint.from_dict(item) for item in raw.get("endpoints", []))
        browser_flows = tuple(BrowserFlow.from_dict(item) for item in raw.get("browser_flows", []))
        if not endpoints and not browser_flows:
            raise ValueError("Manifest must define at least one endpoint or browser flow")
        base_url_env = str(raw.get("base_url_env", "TARGET_BASE_URL"))
        if not ENV_VAR_RE.fullmatch(base_url_env):
            raise ValueError(
                "base_url_env must be a valid environment variable name "
                "matching ^[A-Za-z_][A-Za-z0-9_]*$"
            )
        return TargetManifest(
            name=str(raw["name"]),
            base_url_env=base_url_env,
            openapi_schema_path=(
                str(raw["openapi_schema_path"]) if raw.get("openapi_schema_path") else None
            ),
            allow_schema_mutations=bool(raw.get("allow_schema_mutations", False)),
            risk_profile=str(raw.get("risk_profile", "")),
            endpoints=endpoints,
            browser_flows=browser_flows,
            release_criteria=ReleaseCriteria.from_dict(raw.get("release_criteria")),
        )

    @staticmethod
    def load(path: Path) -> TargetManifest:
        return TargetManifest.from_dict(json.loads(path.read_text(encoding="utf-8")))


@dataclass(frozen=True)
class TestCase:
    id: str
    kind: TestKind
    title: str
    target: str
    criticality: Criticality
    rationale: str


@dataclass(frozen=True)
class QAPlan:
    target_name: str
    risk_profile: str
    test_cases: tuple[TestCase, ...]
    release_criteria: ReleaseCriteria
    llm_notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def dump(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True), encoding="utf-8")


@dataclass(frozen=True)
class BugFinding:
    title: str
    severity: Criticality
    test_name: str
    evidence: str
    recommendation: str


@dataclass(frozen=True)
class TestRunSummary:
    total: int
    passed: int
    failed: int
    errors: int
    skipped: int
    duration_seconds: float
    findings: tuple[BugFinding, ...]

    @property
    def pass_rate(self) -> float:
        executed = self.total - self.skipped
        if executed <= 0:
            return 0.0
        return self.passed / executed

    @property
    def critical_failures(self) -> int:
        return sum(1 for finding in self.findings if finding.severity == "high")


@dataclass(frozen=True)
class ReleaseDecision:
    status: ReleaseStatus
    reasons: tuple[str, ...]

    @property
    def is_release_ready(self) -> bool:
        return self.status == "PASS"
