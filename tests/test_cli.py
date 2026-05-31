import unittest

from qa_autopilot_agent.cli import main


class CliTests(unittest.TestCase):
    def test_doctor(self) -> None:
        self.assertEqual(main(["doctor"]), 0)


if __name__ == "__main__":
    unittest.main()

