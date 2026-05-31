import unittest
from pathlib import Path

from qa_autopilot_agent.models import TargetManifest


class TargetManifestTests(unittest.TestCase):
    def test_load_example_manifest(self) -> None:
        manifest = TargetManifest.load(Path("examples/target_manifest.json"))

        self.assertEqual(manifest.name, "Demo Commerce API")
        self.assertEqual(len(manifest.endpoints), 3)
        self.assertTrue(manifest.endpoints[2].auth_required)
        self.assertEqual(manifest.release_criteria.max_critical_failures, 0)

    def test_rejects_empty_manifest(self) -> None:
        with self.assertRaises(ValueError):
            TargetManifest.from_dict({"name": "empty"})


if __name__ == "__main__":
    unittest.main()

