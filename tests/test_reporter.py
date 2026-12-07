"""Tests for report rendering."""

import json
import unittest

from ai_compliance_agent.assessor import run_assessment
from ai_compliance_agent.controls import control_keywords
from ai_compliance_agent.policies import get_framework
from ai_compliance_agent.providers import FakeProvider
from ai_compliance_agent.remediator import approve_plan, draft_plan
from ai_compliance_agent.reporter import (
    UnapprovedPlanError, render_json, render_markdown, render_report)
from ai_compliance_agent.scenarios import (
    AS_OF, get_scenario, scenario_evidence)


def _assessment(name="bluepeak-fdpa"):
    scenario = get_scenario(name)
    return run_assessment(
        scenario["company"], get_framework(scenario["framework"]),
        scenario_evidence(name), AS_OF,
        FakeProvider(control_keywords=control_keywords()))


class TestRenderMarkdown(unittest.TestCase):
    def test_contains_summary(self):
        a = _assessment()
        text = render_markdown(a, get_framework("FDPA"))
        self.assertIn("Bluepeak Logistics", text)
        self.assertIn("62.5%", text)
        self.assertIn("FDPA-4.1", text)

    def test_cites_evidence(self):
        a = _assessment()
        text = render_markdown(a, get_framework("FDPA"))
        self.assertIn("Evidence cited", text)
        self.assertIn("EV-BP", text)

    def test_draft_plan_refused_by_default(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        with self.assertRaises(UnapprovedPlanError):
            render_markdown(a, get_framework("FDPA"))

    def test_draft_plan_allowed_with_flag(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        text = render_markdown(a, get_framework("FDPA"),
                               allow_unapproved=True)
        self.assertIn("DRAFT — NOT APPROVED", text)

    def test_approved_plan_exports_cleanly(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        approve_plan(a, "suresh")
        text = render_markdown(a, get_framework("FDPA"))
        self.assertNotIn("DRAFT — NOT APPROVED", text)
        self.assertIn("approved by: suresh", text)

    def test_no_gaps_report(self):
        a = _assessment("northgate-fdpa")
        text = render_markdown(a, get_framework("FDPA"))
        self.assertIn("No gaps found.", text)

    def test_degraded_flag_rendered(self):
        scenario = get_scenario("bluepeak-fdpa")
        a = run_assessment(scenario["company"], get_framework("FDPA"),
                           scenario_evidence("bluepeak-fdpa"), AS_OF,
                           FakeProvider(fail=True))
        text = render_markdown(a, get_framework("FDPA"))
        self.assertIn("Degraded assessment", text)
        self.assertIn("Degradation notes", text)

    def test_fictional_disclaimer(self):
        a = _assessment()
        text = render_markdown(a, get_framework("FDPA"))
        self.assertIn("fictional", text.lower())


class TestRenderJson(unittest.TestCase):
    def test_valid_json_round_trip(self):
        a = _assessment()
        data = json.loads(render_json(a))
        self.assertEqual(data["id"], a.id)
        self.assertEqual(data["coverage_pct"], 62.5)

    def test_render_report_format_switch(self):
        a = _assessment()
        self.assertIn("# Compliance Audit Report",
                      render_report(a, get_framework("FDPA"), "markdown"))
        json.loads(render_report(a, get_framework("FDPA"), "json"))
        with self.assertRaises(ValueError):
            render_report(a, get_framework("FDPA"), "pdf")


if __name__ == "__main__":
    unittest.main()
