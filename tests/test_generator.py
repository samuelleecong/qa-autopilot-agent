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
            self.assertIn("TARGET_BASE_URL", (out_dir / "conftest.py").read_text())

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
            self.assertIn("schemathesis", fuzz_test.read_text())


if __name__ == "__main__":
    unittest.main()
