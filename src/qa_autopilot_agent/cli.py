"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from qa_autopilot_agent.generator import generate_suite
from qa_autopilot_agent.models import TargetManifest
from qa_autopilot_agent.planner import build_plan
from qa_autopilot_agent.reporter import (
    release_criteria_for_reports,
    summarize_reports,
    write_markdown_report,
)
from qa_autopilot_agent.runner import run_suite
from qa_autopilot_agent.submission import write_submission_pack


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="qa-agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan_parser = subparsers.add_parser("plan", help="Build a QA plan from a target manifest")
    plan_parser.add_argument("manifest", type=Path)
    plan_parser.add_argument("--out", type=Path, default=Path("dist/qa-plan.json"))
    plan_parser.add_argument("--llm", action="store_true", help="Use DeepSeek planning notes")

    gen_parser = subparsers.add_parser("generate", help="Generate a pytest/Playwright suite")
    gen_parser.add_argument("manifest", type=Path)
    gen_parser.add_argument("--out", type=Path, default=Path("generated/customer-qa-suite"))

    run_parser = subparsers.add_parser("run", help="Run a generated suite")
    run_parser.add_argument("suite_dir", type=Path)
    run_parser.add_argument("--base-url")

    report_parser = subparsers.add_parser("report", help="Write a Markdown quality report")
    report_parser.add_argument("reports_dir", type=Path)
    report_parser.add_argument("--out", type=Path, default=Path("dist/qa-report.md"))
    report_parser.add_argument("--manifest", type=Path)

    submission_parser = subparsers.add_parser(
        "submission-pack", help="Generate Agentalent submission materials"
    )
    submission_parser.add_argument("--out", type=Path, default=Path("dist/agentalent"))

    workflow_parser = subparsers.add_parser("workflow", help="Run the LangGraph QA workflow")
    workflow_parser.add_argument("manifest", type=Path)
    workflow_parser.add_argument("--out", type=Path, default=Path("dist/workflow"))
    workflow_parser.add_argument("--base-url")
    workflow_parser.add_argument("--llm", action="store_true")
    workflow_parser.add_argument(
        "--execute",
        action="store_true",
        help="Run generated tests. Without this, the workflow prepares artifacts only.",
    )

    subparsers.add_parser("doctor", help="Check local environment")

    args = parser.parse_args(argv)

    if args.command == "plan":
        manifest = TargetManifest.load(args.manifest)
        plan = build_plan(manifest, use_llm=args.llm)
        plan.dump(args.out)
        print(f"wrote {args.out}")
        return 0
    if args.command == "generate":
        manifest = TargetManifest.load(args.manifest)
        paths = generate_suite(manifest, args.out)
        print(f"generated {len(paths)} files in {args.out}")
        return 0
    if args.command == "run":
        result = run_suite(args.suite_dir, base_url=args.base_url)
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        print(f"reports: {result.reports_dir}")
        return result.exit_code
    if args.command == "report":
        report_manifest = TargetManifest.load(args.manifest) if args.manifest else None
        summary = summarize_reports(args.reports_dir, report_manifest)
        criteria = release_criteria_for_reports(args.reports_dir, report_manifest)
        decision = write_markdown_report(
            summary,
            args.out,
            criteria,
        )
        print(f"wrote {args.out}")
        return 0 if decision.is_release_ready else 1
    if args.command == "submission-pack":
        paths = write_submission_pack(args.out)
        for path in paths:
            print(f"wrote {path}")
        return 0
    if args.command == "workflow":
        from qa_autopilot_agent.workflow import run_workflow

        state = run_workflow(
            args.manifest,
            args.out,
            base_url=args.base_url,
            use_llm=args.llm,
            execute=args.execute,
        )
        for event in state.get("events", []):
            print(event)
        return int(state.get("exit_code", 0))
    if args.command == "doctor":
        print("qa-agent: ok")
        print(f"python: {sys.version.split()[0]}")
        print("DeepSeek: optional; set DEEPSEEK_API_KEY to enable --llm planning")
        return 0
    raise AssertionError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
