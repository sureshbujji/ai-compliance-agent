"""Tests for the remediation plan and its approval gate."""

import unittest

from ai_compliance_agent.assessor import run_assessment
from ai_compliance_agent.controls import control_keywords
from ai_compliance_agent.policies import get_framework
from ai_compliance_agent.providers import FakeProvider
from ai_compliance_agent.remediator import (
    accept_plan, approve_plan, draft_plan, generate_plan, plan_progress,
    update_action)
from ai_compliance_agent.scenarios import (
    AS_OF, get_scenario, scenario_evidence)


def _assessment(name="bluepeak-fdpa"):
    scenario = get_scenario(name)
    return run_assessment(
        scenario["company"], get_framework(scenario["framework"]),
        scenario_evidence(name), AS_OF,
        FakeProvider(control_keywords=control_keywords()))


class TestGeneratePlan(unittest.TestCase):
    def test_one_action_per_gap(self):
        a = _assessment()
        plan = generate_plan(a, get_framework("FDPA"))
        self.assertEqual(len(plan), len(a.gaps))

    def test_critical_first(self):
        a = _assessment()
        plan = generate_plan(a, get_framework("FDPA"))
        priorities = [p.priority for p in plan]
        self.assertEqual(priorities, sorted(priorities))

    def test_critical_due_in_14_days(self):
        a = _assessment()
        plan = generate_plan(a, get_framework("FDPA"))
        critical = next(p for p in plan if p.priority == "P1")
        self.assertEqual(critical.due_date, "2026-11-23")

    def test_owner_roles_assigned(self):
        a = _assessment()
        plan = generate_plan(a, get_framework("FDPA"))
        owners = {p.owner_role for p in plan}
        self.assertIn("Data Protection Officer", owners)
        self.assertIn("Incident Response Lead", owners)

    def test_partial_gap_action_wording(self):
        a = _assessment()
        plan = generate_plan(a, get_framework("FDPA"))
        partial = next(p for p in plan
                       if p.gap_requirement_id == "FDPA-3.2")
        self.assertIn("Complete evidence", partial.title)

    def test_no_gaps_no_plan(self):
        a = _assessment("northgate-fdpa")
        self.assertEqual(generate_plan(a, get_framework("FDPA")), [])


class TestApprovalGate(unittest.TestCase):
    def test_draft_then_approve_then_accept(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        self.assertEqual(a.plan_status, "draft")
        approve_plan(a, "suresh")
        self.assertEqual(a.plan_status, "approved")
        self.assertEqual(a.approved_by, "suresh")
        accept_plan(a)
        self.assertEqual(a.plan_status, "accepted")

    def test_approve_without_draft_refused(self):
        a = _assessment()
        with self.assertRaises(ValueError):
            approve_plan(a, "suresh")

    def test_accept_draft_refused(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        with self.assertRaises(ValueError):
            accept_plan(a)

    def test_double_approve_refused(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        approve_plan(a, "suresh")
        with self.assertRaises(ValueError):
            approve_plan(a, "someone-else")

    def test_approve_needs_approver(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        with self.assertRaises(ValueError):
            approve_plan(a, "   ")

    def test_update_action_requires_approved_plan(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        with self.assertRaises(ValueError):
            update_action(a, "REM-01", "done")

    def test_update_action_flow(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        approve_plan(a, "suresh")
        action = update_action(a, "REM-01", "in_progress")
        self.assertEqual(action.status, "in_progress")
        update_action(a, "REM-01", "done")
        progress = plan_progress(a)
        self.assertEqual(progress["done"], 1)
        self.assertGreater(progress["pct_done"], 0)

    def test_update_unknown_action(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        approve_plan(a, "suresh")
        with self.assertRaises(ValueError):
            update_action(a, "REM-99", "done")

    def test_update_bad_status(self):
        a = _assessment()
        draft_plan(a, get_framework("FDPA"))
        approve_plan(a, "suresh")
        with self.assertRaises(ValueError):
            update_action(a, "REM-01", "finished")

    def test_plan_progress_empty(self):
        a = _assessment("northgate-fdpa")
        self.assertEqual(plan_progress(a)["pct_done"], 0.0)


if __name__ == "__main__":
    unittest.main()
