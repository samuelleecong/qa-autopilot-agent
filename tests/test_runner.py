import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from qa_autopilot_agent.runner import _redact_report_artifacts, _suite_base_url_env, run_suite


class RunnerTests(unittest.TestCase):
    def test_redacts_report_artifacts(self) -> None:
        with TemporaryDirectory() as tmp:
            reports = Path(tmp)
            report = reports / "report.json"
            report.write_text('{"error": "token=secretvalue123"}', encoding="utf-8")

            _redact_report_artifacts(reports)

            self.assertIn("[REDACTED]", report.read_text(encoding="utf-8"))
            self.assertNotIn("secretvalue123", report.read_text(encoding="utf-8"))

    def test_run_suite_uses_metadata_base_url_env(self) -> None:
        with TemporaryDirectory() as tmp:
            suite = Path(tmp)
            (suite / ".qa-agent-suite.json").write_text(
                '{"base_url_env": "CUSTOM_BASE_URL"}',
                encoding="utf-8",
            )
            (suite / "test_env.py").write_text(
                "import os\n\n"
                "def test_custom_base_url_env():\n"
                "    assert os.getenv('CUSTOM_BASE_URL') == 'https://example.test'\n",
                encoding="utf-8",
            )

            result = run_suite(suite, base_url="https://example.test")

            self.assertEqual(_suite_base_url_env(suite), "CUSTOM_BASE_URL")
            self.assertEqual(result.exit_code, 0, result.stdout + result.stderr)

    def test_run_suite_rejects_invalid_metadata_base_url_env(self) -> None:
        with TemporaryDirectory() as tmp:
            suite = Path(tmp)
            (suite / ".qa-agent-suite.json").write_text(
                '{"base_url_env": "CUSTOM-BASE-URL"}',
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):
                run_suite(suite, base_url="https://example.test")


if __name__ == "__main__":
    unittest.main()
