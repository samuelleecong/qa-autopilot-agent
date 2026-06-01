import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from qa_autopilot_agent.models import ReleaseCriteria
from qa_autopilot_agent.reporter import evaluate_release, summarize_reports, write_markdown_report

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="demo" tests="2" failures="1" errors="0" skipped="0" time="0.12">
  <testcase classname="tests.api" name="test_ok" time="0.01" />
  <testcase classname="tests.api" name="test_critical_checkout_fails" time="0.02">
    <failure message="expected 200 got 500 token=secretvalue123" />
  </testcase>
</testsuite>
"""


class ReporterTests(unittest.TestCase):
    def test_summarize_junit_and_redact_markdown(self) -> None:
        with TemporaryDirectory() as tmp:
            reports = Path(tmp)
            (reports / "junit.xml").write_text(JUNIT, encoding="utf-8")
            summary = summarize_reports(reports)
            out = reports / "report.md"
            decision = write_markdown_report(summary, out)

            self.assertEqual(summary.total, 2)
            self.assertEqual(summary.failed, 1)
            self.assertEqual(summary.critical_failures, 1)
            self.assertEqual(evaluate_release(summary).status, "BLOCK")
            self.assertEqual(decision.status, "BLOCK")
            text = out.read_text(encoding="utf-8")
            self.assertIn("Status: **BLOCK**", text)
            self.assertIn("Failing test", text)
            self.assertNotIn("secretvalue123", text)

    def test_manifest_metadata_marks_high_endpoint_failure_as_critical(self) -> None:
        junit = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="demo" tests="100" failures="1" errors="0" skipped="0" time="1.0">
  <testcase classname="tests.api" name="test_api_contract[create_order]" time="0.02">
    <failure message="expected 201 got 500" />
  </testcase>
</testsuite>
"""
        with TemporaryDirectory() as tmp:
            suite = Path(tmp)
            reports = suite / "reports"
            reports.mkdir()
            (suite / ".qa-agent-suite.json").write_text(
                '{"endpoint_criticality": {"create_order": "high"}}',
                encoding="utf-8",
            )
            (reports / "junit.xml").write_text(junit, encoding="utf-8")

            summary = summarize_reports(reports)
            decision = evaluate_release(
                summary,
                ReleaseCriteria(min_pass_rate=0.95, max_critical_failures=0),
            )

            self.assertEqual(summary.pass_rate, 0.99)
            self.assertEqual(summary.critical_failures, 1)
            self.assertEqual(decision.status, "BLOCK")

    def test_high_critical_skip_blocks_release_even_with_high_pass_rate(self) -> None:
        junit = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="demo" tests="100" failures="0" errors="0" skipped="1" time="1.0">
  <testcase classname="tests.api" name="test_api_contract[create_order]" time="0.02">
    <skipped message="unsafe mutation skipped" />
  </testcase>
</testsuite>
"""
        with TemporaryDirectory() as tmp:
            suite = Path(tmp)
            reports = suite / "reports"
            reports.mkdir()
            (suite / ".qa-agent-suite.json").write_text(
                '{"endpoint_criticality": {"create_order": "high"}}',
                encoding="utf-8",
            )
            (reports / "junit.xml").write_text(junit, encoding="utf-8")

            summary = summarize_reports(reports)
            decision = evaluate_release(
                summary,
                ReleaseCriteria(min_pass_rate=0.95, max_critical_failures=0),
            )

            self.assertEqual(summary.pass_rate, 1.0)
            self.assertEqual(summary.critical_failures, 1)
            self.assertEqual(decision.status, "BLOCK")


if __name__ == "__main__":
    unittest.main()
