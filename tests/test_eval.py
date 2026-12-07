"""Tests for scenarios and the golden eval harness."""

import unittest

from ai_compliance_agent.eval import format_eval, load_golden, run_case, run_eval
from ai_compliance_agent.scenarios import (
    AS_OF, get_scenario, list_scenarios, scenario_evidence)


class TestScenarios(unittest.TestCase):
    def test_six_scenarios(self):
        self.assertEqual(len(list_scenarios()), 6)

    def test_unknown_scenario(self):
        with self.assertRaises(ValueError):
            get_scenario("nope")

    def test_every_scenario_has_evidence(self):
        for name in list_scenarios():
            self.assertTrue(scenario_evidence(name), name)

    def test_as_of_fixed(self):
        self.assertEqual(AS_OF, "2026-11-09")

    def test_northgate_strongest(self):
        self.assertGreater(
            len(scenario_evidence("northgate-fdpa")),
            len(scenario_evidence("vantage-fdpa")))

    def test_vantage_minimal(self):
        self.assertEqual(len(scenario_evidence("vantage-fdpa")), 1)


class TestEval(unittest.TestCase):
    def test_golden_loads_six_cases(self):
        self.assertEqual(len(load_golden()), 6)

    def test_all_cases_pass(self):
        summary = run_eval()
        self.assertEqual(summary["passed"], summary["total"])
        self.assertEqual(summary["failed"], 0)

    def test_case_structure(self):
        result = run_case(load_golden()[0])
        self.assertTrue(result["passed"])
        self.assertIn("expected", result)
        self.assertIn("actual", result)

    def test_format_eval(self):
        text = format_eval(run_eval())
        self.assertIn("Passed 6/6", text)
        self.assertIn("[PASS]", text)

    def test_tampered_golden_fails(self):
        cases = load_golden()
        bad = dict(cases[0])
        bad["expected"] = dict(bad["expected"], coverage_pct=1.0)
        result = run_case(bad)
        self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
