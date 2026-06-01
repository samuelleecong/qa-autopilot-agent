import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from qa_autopilot_agent.generator import generate_suite
from qa_autopilot_agent.models import TargetManifest


class GeneratorTests(unittest.TestCase):
    def test_generate_suite_writes_expected_files(self) -> None:
        manifest = TargetManifest.load(Path("examples/target_manifest.json"))
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "suite"
            paths = generate_suite(manifest, out_dir)

            self.assertGreaterEqual(len(paths), 5)
            self.assertTrue((out_dir / "tests" / "api" / "test_contract.py").exists())
            self.assertTrue((out_dir / "tests" / "ui" / "test_browser_smoke.py").exists())
            self.assertTrue((out_dir / ".qa-agent-suite.json").exists())
            self.assertIn("TARGET_BASE_URL", (out_dir / "conftest.py").read_text())
            contract = (out_dir / "tests" / "api" / "test_contract.py").read_text()
            self.assertNotIn("response.text", contract)
            self.assertIn("safe_to_mutate", contract)
            self.assertIn("pytest.skip", contract)
            self.assertNotIn(
                "create_order",
                (out_dir / "tests" / "api" / "test_regression.py").read_text(),
            )

    def test_generated_suite_collects(self) -> None:
        manifest = TargetManifest.load(Path("examples/target_manifest.json"))
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "suite"
            generate_suite(manifest, out_dir)

            completed = subprocess.run(
                [sys.executable, "-m", "pytest", "--collect-only", "-q"],
                cwd=out_dir,
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_generate_schema_fuzz_when_manifest_has_openapi_path(self) -> None:
        raw = {
            "name": "schema app",
            "openapi_schema_path": "openapi.yaml",
            "endpoints": [{"name": "health", "method": "GET", "path": "/health"}],
        }
        manifest = TargetManifest.from_dict(raw)
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "suite"
            generate_suite(manifest, out_dir)

            fuzz_test = out_dir / "tests" / "api" / "test_schema_fuzz.py"
            self.assertTrue(fuzz_test.exists())
            fuzz_text = fuzz_test.read_text()
            self.assertIn("schemathesis", fuzz_text)
            self.assertIn("ALLOW_SCHEMA_MUTATIONS = False", fuzz_text)
            self.assertIn("pytest.skip", fuzz_text)
            self.assertIn("def test_openapi_schema(case, base_url: str)", fuzz_text)
            self.assertIn("case.call(base_url=base_url)", fuzz_text)

    def test_safe_mutating_endpoint_can_have_regression_guard(self) -> None:
        raw = {
            "name": "safe mutation app",
            "endpoints": [
                {
                    "name": "create_order",
                    "method": "POST",
                    "path": "/orders",
                    "expected_status": 201,
                    "criticality": "high",
                    "safe_to_mutate": True,
                }
            ],
        }
        manifest = TargetManifest.from_dict(raw)
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "suite"
            generate_suite(manifest, out_dir)

            self.assertIn(
                "create_order",
                (out_dir / "tests" / "api" / "test_regression.py").read_text(),
            )

    def test_rejects_injected_base_url_env(self) -> None:
        raw = {
            "name": "bad env",
            "base_url_env": 'TARGET_BASE_URL"); import os; os.system("bad") #',
            "endpoints": [{"name": "health", "method": "GET", "path": "/health"}],
        }

        with self.assertRaises(ValueError):
            TargetManifest.from_dict(raw)


if __name__ == "__main__":
    unittest.main()
