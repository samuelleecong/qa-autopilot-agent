"""Convert pytest outputs into release and bug reports."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from qa_autopilot_agent.models import (
    BugFinding,
    ReleaseCriteria,
    ReleaseDecision,
    TargetManifest,
    TestRunSummary,
)
from qa_autopilot_agent.security import redact

_PARAM_ID_RE = re.compile(r"\[([^\]]+)\]")


def summarize_reports(
    reports_dir: Path,
    manifest: TargetManifest | None = None,
) -> TestRunSummary:
    critical_case_names = _critical_case_names(reports_dir, manifest)
    json_path = reports_dir / "report.json"
    if json_path.exists():
        return _from_json_report(json_path, critical_case_names)
    junit_path = reports_dir / "junit.xml"
    if junit_path.exists():
        return _from_junit(junit_path, critical_case_names)
    raise FileNotFoundError(f"No report.json or junit.xml found in {reports_dir}")


def release_criteria_for_reports(
    reports_dir: Path, manifest: TargetManifest | None = None
) -> ReleaseCriteria:
    if manifest:
        return manifest.release_criteria
    metadata = _suite_metadata(reports_dir)
    raw = metadata.get("release_criteria")
    return ReleaseCriteria.from_dict(raw if isinstance(raw, dict) else None)


def evaluate_release(
    summary: TestRunSummary, criteria: ReleaseCriteria | None = None
) -> ReleaseDecision:
    criteria = criteria or ReleaseCriteria()
    reasons: list[str] = []
    if summary.pass_rate < criteria.min_pass_rate:
        reasons.append(
            f"Pass rate {summary.pass_rate:.1%} is below required "
            f"{criteria.min_pass_rate:.1%}."
        )
    if summary.critical_failures > criteria.max_critical_failures:
        reasons.append(
            f"Critical failures {summary.critical_failures} exceed allowed "
            f"{criteria.max_critical_failures}."
        )
    if summary.errors:
        reasons.append(f"Test runner reported {summary.errors} error(s).")
    return ReleaseDecision(status="BLOCK" if reasons else "PASS", reasons=tuple(reasons))


def write_markdown_report(
    summary: TestRunSummary,
    out_path: Path,
    criteria: ReleaseCriteria | None = None,
) -> ReleaseDecision:
    decision = evaluate_release(summary, criteria)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# QA Autopilot Report",
        "",
        f"- total: {summary.total}",
        f"- passed: {summary.passed}",
        f"- failed: {summary.failed}",
        f"- errors: {summary.errors}",
        f"- skipped: {summary.skipped}",
        f"- pass rate: {summary.pass_rate:.1%}",
        f"- critical failures: {summary.critical_failures}",
        f"- duration: {summary.duration_seconds:.2f}s",
        "",
        "## Release Decision",
        "",
        f"Status: **{decision.status}**",
        "",
    ]
    if decision.reasons:
        lines.extend(f"- {reason}" for reason in decision.reasons)
        lines.append("")
    else:
        lines.extend(["All configured release criteria passed.", ""])
    lines.extend(["## Findings", ""])
    if not summary.findings:
        lines.append("No failing tests were found in the available reports.")
    for finding in summary.findings:
        lines.extend(
            [
                f"### {finding.title}",
                "",
                f"- severity: {finding.severity}",
                f"- test: `{finding.test_name}`",
                f"- evidence: {redact(finding.evidence)}",
                f"- recommendation: {finding.recommendation}",
                "",
            ]
        )
    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return decision


def _from_json_report(path: Path, critical_case_names: frozenset[str]) -> TestRunSummary:
    raw = json.loads(path.read_text(encoding="utf-8"))
    summary = raw.get("summary", {})
    findings = []
    for test in raw.get("tests", []):
        outcome = test.get("outcome")
        if outcome not in {"failed", "error", "skipped"}:
            continue
        call = test.get("call", {})
        setup = test.get("setup", {})
        longrepr = call.get("longrepr") or setup.get("longrepr") or test.get("longrepr") or ""
        test_name = str(test.get("nodeid", "unknown"))
        is_critical = _is_critical_failure(
            test_name,
            str(test.get("keywords", "")),
            critical_case_names,
        )
        if outcome == "skipped" and not is_critical:
            continue
        findings.append(
            BugFinding(
                title=(
                    f"Skipped critical test: {test_name}"
                    if outcome == "skipped"
                    else f"Failing test: {test_name}"
                ),
                severity="high" if is_critical else "medium",
                test_name=test_name,
                evidence=redact(str(longrepr)),
                recommendation=(
                    "Provide the missing runtime prerequisite, or mark the check safe only "
                    "after sandbox or idempotency coverage exists; keep release blocked "
                    "until then."
                    if outcome == "skipped"
                    else "Reproduce locally, isolate the failing contract, and fix before release."
                ),
            )
        )
    return TestRunSummary(
        total=int(summary.get("total", summary.get("collected", 0))),
        passed=int(summary.get("passed", 0)),
        failed=int(summary.get("failed", 0)),
        errors=int(summary.get("error", summary.get("errors", 0))),
        skipped=int(summary.get("skipped", 0)),
        duration_seconds=float(raw.get("duration", 0.0)),
        findings=tuple(findings),
    )


def _from_junit(path: Path, critical_case_names: frozenset[str]) -> TestRunSummary:
    root = ET.parse(path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    if suite is None:
        raise ValueError(f"No testsuite found in {path}")
    findings: list[BugFinding] = []
    for case in suite.findall(".//testcase"):
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        node = f"{case.attrib.get('classname', '')}.{case.attrib.get('name', '')}".strip(".")
        if failure is not None or error is not None or skipped is not None:
            problem = failure if failure is not None else error
            problem = skipped if problem is None else problem
            assert problem is not None
            is_skipped = skipped is not None and failure is None and error is None
            is_critical = _is_critical_failure(node, critical_case_names=critical_case_names)
            if is_skipped and not is_critical:
                continue
            findings.append(
                BugFinding(
                    title=(
                        f"Skipped critical test: {node}"
                        if is_skipped
                        else f"Failing test: {node}"
                    ),
                    severity="high" if is_critical else "medium",
                    test_name=node,
                    evidence=redact(problem.attrib.get("message", "") or (problem.text or "")),
                    recommendation=(
                        "Provide the missing runtime prerequisite, or mark the check safe only "
                        "after sandbox or idempotency coverage exists; keep release blocked "
                        "until then."
                        if is_skipped
                        else (
                            "Inspect the failing assertion and map it to the related API "
                            "or UI contract."
                        )
                    ),
                )
            )
    return TestRunSummary(
        total=int(suite.attrib.get("tests", 0)),
        passed=int(suite.attrib.get("tests", 0))
        - int(suite.attrib.get("failures", 0))
        - int(suite.attrib.get("errors", 0))
        - int(suite.attrib.get("skipped", 0)),
        failed=int(suite.attrib.get("failures", 0)),
        errors=int(suite.attrib.get("errors", 0)),
        skipped=int(suite.attrib.get("skipped", 0)),
        duration_seconds=float(suite.attrib.get("time", 0.0)),
        findings=tuple(findings),
    )


def _is_critical_failure(
    test_name: str,
    keywords: str = "",
    critical_case_names: frozenset[str] = frozenset(),
) -> bool:
    value = f"{test_name} {keywords}".lower()
    if any(marker in value for marker in ("critical", "regression", "smoke")):
        return True
    return bool(_pytest_param_ids(test_name) & critical_case_names)


def _critical_case_names(
    reports_dir: Path,
    manifest: TargetManifest | None,
) -> frozenset[str]:
    names = (
        {endpoint.name for endpoint in manifest.endpoints if endpoint.criticality == "high"}
        if manifest
        else set()
    )
    metadata = _suite_metadata(reports_dir)
    raw_endpoint_criticality = metadata.get("endpoint_criticality")
    if isinstance(raw_endpoint_criticality, dict):
        names.update(
            str(name)
            for name, criticality in raw_endpoint_criticality.items()
            if str(criticality).lower() == "high"
        )
    return frozenset(names)


def _suite_metadata(reports_dir: Path) -> dict[str, object]:
    metadata_path = reports_dir.parent / ".qa-agent-suite.json"
    if not metadata_path.exists():
        return {}
    raw = json.loads(metadata_path.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {}


def _pytest_param_ids(test_name: str) -> frozenset[str]:
    return frozenset(part for part in _PARAM_ID_RE.findall(test_name) if part)
