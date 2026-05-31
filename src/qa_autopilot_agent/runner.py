"""Run generated QA suites and collect artifacts."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunResult:
    exit_code: int
    command: tuple[str, ...]
    reports_dir: Path
    stdout: str
    stderr: str


def run_suite(suite_dir: Path, base_url: str | None = None) -> RunResult:
    reports_dir = suite_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    if base_url:
        env["TARGET_BASE_URL"] = base_url
    command = (
        sys.executable,
        "-m",
        "pytest",
        "--junitxml=reports/junit.xml",
        "--json-report",
        "--json-report-file=reports/report.json",
        "--html=reports/report.html",
        "--self-contained-html",
    )
    completed = subprocess.run(
        command,
        cwd=suite_dir,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    return RunResult(
        exit_code=completed.returncode,
        command=command,
        reports_dir=reports_dir,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )
