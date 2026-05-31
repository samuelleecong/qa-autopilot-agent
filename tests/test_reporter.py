import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from qa_autopilot_agent.reporter import summarize_reports, write_markdown_report

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="demo" tests="2" failures="1" errors="0" skipped="0" time="0.12">
  <testcase classname="tests.api" name="test_ok" time="0.01" />
  <testcase classname="tests.api" name="test_fails" time="0.02">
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
            write_markdown_report(summary, out)

            self.assertEqual(summary.total, 2)
            self.assertEqual(summary.failed, 1)
            text = out.read_text(encoding="utf-8")
            self.assertIn("Failing test", text)
            self.assertNotIn("secretvalue123", text)


if __name__ == "__main__":
    unittest.main()

