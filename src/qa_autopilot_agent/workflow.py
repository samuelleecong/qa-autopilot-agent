"""LangGraph workflow harness for the production QA agent."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TypedDict, cast

from qa_autopilot_agent.generator import generate_suite
from qa_autopilot_agent.models import TargetManifest
from qa_autopilot_agent.planner import build_plan
from qa_autopilot_agent.reporter import summarize_reports, write_markdown_report
from qa_autopilot_agent.runner import run_suite
from qa_autopilot_agent.submission import write_submission_pack


class QAWorkflowState(TypedDict, total=False):
    manifest_path: str
    output_dir: str
    base_url: str | None
    use_llm: bool
    execute: bool
    plan_path: str
    suite_dir: str
    reports_dir: str
    report_path: str
    submission_dir: str
    release_status: str
    exit_code: int
    events: list[str]


def build_workflow() -> Any:
    """Build the LangGraph state machine.

    Importing LangGraph inside the function keeps core unit tests runnable in a
    minimal Python environment while the packaged production install gets the
    full workflow harness.
    """
    from langgraph.graph import END, START, StateGraph

    graph = StateGraph(QAWorkflowState)
    graph.add_node("plan", _plan_node)
    graph.add_node("generate", _generate_node)
    graph.add_node("execute", _execute_node)
    graph.add_node("report", _report_node)
    graph.add_node("submission", _submission_node)
    graph.add_edge(START, "plan")
    graph.add_edge("plan", "generate")
    graph.add_conditional_edges(
        "generate",
        _should_execute,
        {
            "execute": "execute",
            "skip": "submission",
        },
    )
    graph.add_edge("execute", "report")
    graph.add_edge("report", "submission")
    graph.add_edge("submission", END)
    return graph.compile()


def run_workflow(
    manifest_path: Path,
    output_dir: Path,
    *,
    base_url: str | None = None,
    use_llm: bool = False,
    execute: bool = False,
) -> QAWorkflowState:
    workflow = build_workflow()
    state: QAWorkflowState = {
        "manifest_path": str(manifest_path),
        "output_dir": str(output_dir),
        "base_url": base_url,
        "use_llm": use_llm,
        "execute": execute,
        "events": [],
    }
    return cast(QAWorkflowState, workflow.invoke(state))


def _plan_node(state: QAWorkflowState) -> QAWorkflowState:
    manifest = TargetManifest.load(Path(state["manifest_path"]))
    out_dir = Path(state["output_dir"])
    plan_path = out_dir / "qa-plan.json"
    build_plan(manifest, use_llm=bool(state.get("use_llm"))).dump(plan_path)
    return _with_event(state, f"planned:{plan_path}", plan_path=str(plan_path))


def _generate_node(state: QAWorkflowState) -> QAWorkflowState:
    manifest = TargetManifest.load(Path(state["manifest_path"]))
    suite_dir = Path(state["output_dir"]) / "customer-qa-suite"
    generate_suite(manifest, suite_dir)
    return _with_event(state, f"generated:{suite_dir}", suite_dir=str(suite_dir))


def _execute_node(state: QAWorkflowState) -> QAWorkflowState:
    manifest = TargetManifest.load(Path(state["manifest_path"]))
    result = run_suite(
        Path(state["suite_dir"]),
        base_url=state.get("base_url"),
        base_url_env=manifest.base_url_env,
    )
    return _with_event(
        state,
        f"executed:{result.exit_code}",
        exit_code=result.exit_code,
        reports_dir=str(result.reports_dir),
    )


def _report_node(state: QAWorkflowState) -> QAWorkflowState:
    manifest = TargetManifest.load(Path(state["manifest_path"]))
    reports_dir = Path(state["reports_dir"])
    report_path = Path(state["output_dir"]) / "qa-report.md"
    summary = summarize_reports(reports_dir, manifest)
    decision = write_markdown_report(summary, report_path, manifest.release_criteria)
    exit_code = int(state.get("exit_code", 0))
    if not decision.is_release_ready and exit_code == 0:
        exit_code = 1
    return _with_event(
        state,
        f"reported:{report_path}:{decision.status}",
        report_path=str(report_path),
        release_status=decision.status,
        exit_code=exit_code,
    )


def _submission_node(state: QAWorkflowState) -> QAWorkflowState:
    submission_dir = Path(state["output_dir"]) / "agentalent"
    write_submission_pack(submission_dir)
    return _with_event(state, f"submission:{submission_dir}", submission_dir=str(submission_dir))


def _should_execute(state: QAWorkflowState) -> str:
    return "execute" if state.get("execute") else "skip"


def _with_event(state: QAWorkflowState, event: str, **updates: Any) -> QAWorkflowState:
    events = [*state.get("events", []), event]
    result: dict[str, Any] = {**state, **updates, "events": events}
    return cast(QAWorkflowState, result)
