"""Run generated QA suites and collect artifacts."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from qa_autopilot_agent.models import ENV_VAR_RE
from qa_autopilot_agent.security import redact


@dataclass(frozen=True)
class RunResult:
    exit_code: int
    command: tuple[str, ...]
    reports_dir: Path
    stdout: str
    stderr: str


REPORT_SUFFIXES = {".json", ".xml", ".html", ".txt", ".log"}


def run_suite(
    suite_dir: Path,
    base_url: str | None = None,
    base_url_env: str | None = None,
) -> RunResult:
    reports_dir = suite_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    if base_url:
        env[base_url_env or _suite_base_url_env(suite_dir)] = base_url
    command = (
        sys.executable,
        "-m",
        "pytest",
        "--junitxml=reports/junit.xml",
        "--json-report",
        "--json-report-file=reports/report.json",
        "--html=reports/report.html",
        "--self-contained-html",
        "--alluredir=reports/allure-results",
    )
    completed = subprocess.run(
        command,
        cwd=suite_dir,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    _redact_report_artifacts(reports_dir)
    return RunResult(
        exit_code=completed.returncode,
        command=command,
        reports_dir=reports_dir,
        stdout=redact(completed.stdout),
        stderr=redact(completed.stderr),
    )


def _suite_base_url_env(suite_dir: Path) -> str:
    metadata_path = suite_dir / ".qa-agent-suite.json"
    if not metadata_path.exists():
        return "TARGET_BASE_URL"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    base_url_env = str(metadata.get("base_url_env") or "TARGET_BASE_URL")
    if not ENV_VAR_RE.fullmatch(base_url_env):
        raise ValueError(
            "suite metadata base_url_env must be a valid environment variable name"
        )
    return base_url_env


def _redact_report_artifacts(reports_dir: Path) -> None:
    if not reports_dir.exists():
        return
    for path in reports_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in REPORT_SUFFIXES:
            continue
        try:
            original = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        path.write_text(redact(original), encoding="utf-8")
