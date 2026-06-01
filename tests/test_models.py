import unittest
from pathlib import Path

from qa_autopilot_agent.models import TargetManifest


class TargetManifestTests(unittest.TestCase):
    def test_load_example_manifest(self) -> None:
        manifest = TargetManifest.load(Path("examples/target_manifest.json"))

        self.assertEqual(manifest.name, "Demo Commerce API")
        self.assertEqual(len(manifest.endpoints), 3)
        self.assertTrue(manifest.endpoints[2].auth_required)
        self.assertFalse(manifest.endpoints[2].safe_to_mutate)
        self.assertFalse(manifest.allow_schema_mutations)
        self.assertEqual(manifest.release_criteria.max_critical_failures, 0)

    def test_rejects_empty_manifest(self) -> None:
        with self.assertRaises(ValueError):
            TargetManifest.from_dict({"name": "empty"})

    def test_rejects_invalid_release_criteria(self) -> None:
        with self.assertRaises(ValueError):
            TargetManifest.from_dict(
                {
                    "name": "bad gate",
                    "endpoints": [{"name": "health", "method": "GET", "path": "/health"}],
                    "release_criteria": {"min_pass_rate": 1.5},
                }
            )

    def test_rejects_secret_material_in_json_body(self) -> None:
        with self.assertRaises(ValueError):
            TargetManifest.from_dict(
                {
                    "name": "bad secret",
                    "endpoints": [
                        {
                            "name": "login",
                            "method": "POST",
                            "path": "/login",
                            "json_body": {"password": "secretvalue123"},
                        }
                    ],
                }
            )

    def test_rejects_secret_material_in_endpoint_path(self) -> None:
        with self.assertRaises(ValueError):
            TargetManifest.from_dict(
                {
                    "name": "bad path",
                    "endpoints": [
                        {
                            "name": "callback",
                            "method": "GET",
                            "path": "/callback?token=secretvalue123",
                        }
                    ],
                }
            )

    def test_rejects_secret_material_in_browser_assertions(self) -> None:
        with self.assertRaises(ValueError):
            TargetManifest.from_dict(
                {
                    "name": "bad browser flow",
                    "browser_flows": [
                        {
                            "name": "dashboard",
                            "path": "/dashboard",
                            "must_contain": ["authorization: bearer secretvalue123"],
                        }
                    ],
                }
            )


if __name__ == "__main__":
    unittest.main()
