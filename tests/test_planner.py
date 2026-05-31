import unittest
from pathlib import Path

from qa_autopilot_agent.models import TargetManifest
from qa_autopilot_agent.planner import build_plan


class PlannerTests(unittest.TestCase):
    def test_plan_maps_job_requirements(self) -> None:
        manifest = TargetManifest.load(Path("examples/target_manifest.json"))
        plan = build_plan(manifest)
        kinds = {case.kind for case in plan.test_cases}
        ids = {case.id for case in plan.test_cases}

        self.assertIn("api_contract", kinds)
        self.assertIn("api_negative", kinds)
        self.assertIn("browser_smoke", kinds)
        self.assertIn("regression", kinds)
        self.assertIn("api_negative_create_order_auth", ids)


if __name__ == "__main__":
    unittest.main()

