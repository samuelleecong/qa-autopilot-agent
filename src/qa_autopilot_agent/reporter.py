"""Convert pytest outputs into release and bug reports."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from qa_autopilot_agent.models import BugFinding, TestRunSummary
from qa_autopilot_agent.security import redact


def summarize_reports(reports_dir: Path) -> TestRunSummary:
    json_path = reports_dir / "report.json"
    if json_path.exists():
        return _from_json_report(json_path)
    junit_path = reports_dir / "junit.xml"
    if junit_path.exists():
        return _from_junit(junit_path)
    raise FileNotFoundError(f"No report.json or junit.xml found in {reports_dir}")


def write_markdown_report(summary: TestRunSummary, out_path: Path) -> None:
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
        f"- duration: {summary.duration_seconds:.2f}s",
        "",
        "## Findings",
        "",
    ]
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


def _from_json_report(path: Path) -> TestRunSummary:
    raw = json.loads(path.read_text(encoding="utf-8"))
    summary = raw.get("summary", {})
    findings = []
    for test in raw.get("tests", []):
        if test.get("outcome") not in {"failed", "error"}:
            continue
        call = test.get("call", {})
        longrepr = call.get("longrepr") or test.get("longrepr") or ""
        findings.append(
            BugFinding(
                title=f"Failing test: {test.get('nodeid', 'unknown')}",
                severity="high" if "critical" in str(test.get("keywords", "")) else "medium",
                test_name=str(test.get("nodeid", "unknown")),
                evidence=redact(str(longrepr)),
                recommendation=(
                    "Reproduce locally, isolate the failing contract, and fix before release."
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


def _from_junit(path: Path) -> TestRunSummary:
    root = ET.parse(path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    if suite is None:
        raise ValueError(f"No testsuite found in {path}")
    findings: list[BugFinding] = []
    for case in suite.findall(".//testcase"):
        failure = case.find("failure")
        error = case.find("error")
        node = f"{case.attrib.get('classname', '')}.{case.attrib.get('name', '')}".strip(".")
        if failure is not None or error is not None:
            problem = failure if failure is not None else error
            assert problem is not None
            findings.append(
                BugFinding(
                    title=f"Failing test: {node}",
                    severity="medium",
                    test_name=node,
                    evidence=redact(problem.attrib.get("message", "") or (problem.text or "")),
                    recommendation=(
                        "Inspect the failing assertion and map it to the related API "
                        "or UI contract."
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
