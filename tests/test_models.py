"""Tests for models (round-trips, enums)."""

import unittest

from ai_compliance_agent.models import (
    Assessment, Control, EvidenceItem, Gap, Regulation, Requirement,
    RemediationAction, RiskRating, CoverageStatus, EvidenceStatus)


def _req():
    return Requirement(id="FDPA-1.1", section="1.1 — Test",
                       text="Test requirement", domain="data protection",
                       keywords=["encryption"])


class TestModels(unittest.TestCase):
    def test_requirement_round_trip(self):
        req = _req()
        self.assertEqual(Requirement.from_dict(req.to_dict()), req)

    def test_regulation_round_trip(self):
        reg = Regulation(id="FDPA", name="FDPA", version="1",
                         description="d", requirements=[_req()])
        self.assertEqual(Regulation.from_dict(reg.to_dict()), reg)

    def test_control_round_trip(self):
        ctrl = Control(id="AC-01", title="T", domain="access control",
                       description="d", keywords=["access"])
        self.assertEqual(Control.from_dict(ctrl.to_dict()), ctrl)

    def test_evidence_round_trip(self):
        item = EvidenceItem(id="EV-1", control_id="AC-01",
                            source="log", summary="ok",
                            collected_date="2026-01-01")
        self.assertEqual(EvidenceItem.from_dict(item.to_dict()), item)

    def test_gap_round_trip(self):
        gap = Gap(requirement_id="FDPA-1.1", control_ids=["AC-01"],
                  status=CoverageStatus.UNCOVERED, risk=RiskRating.CRITICAL,
                  likelihood=3, impact=3, detail="d")
        self.assertEqual(Gap.from_dict(gap.to_dict()), gap)

    def test_action_round_trip(self):
        action = RemediationAction(
            id="REM-01", gap_requirement_id="FDPA-1.1", title="t",
            description="d", owner_role="DPO", effort="high",
            due_date="2026-12-01", priority="P1")
        self.assertEqual(RemediationAction.from_dict(action.to_dict()),
                         action)

    def test_assessment_round_trip(self):
        a = Assessment(id="abc", company="C", regulation_id="FDPA",
                       regulation_name="FDPA", as_of="2026-11-09",
                       coverage_pct=50.0, covered=4, partial=1,
                       uncovered=3, total_requirements=8,
                       maturity_score=2.8, overall_risk=RiskRating.HIGH)
        self.assertEqual(Assessment.from_dict(a.to_dict()), a)

    def test_assessment_defaults(self):
        a = Assessment(id="abc", company="C", regulation_id="FDPA",
                       regulation_name="FDPA", as_of="2026-11-09",
                       coverage_pct=0.0, covered=0, partial=0,
                       uncovered=0, total_requirements=0,
                       maturity_score=0.0, overall_risk=RiskRating.LOW)
        self.assertEqual(a.plan_status, "none")
        self.assertFalse(a.degraded)
        self.assertEqual(a.status, "complete")
        self.assertEqual(a.gaps, [])

    def test_risk_rating_is_str(self):
        self.assertEqual(str(RiskRating.CRITICAL), "Critical")
        self.assertEqual(RiskRating.HIGH.value, "High")

    def test_evidence_status_values(self):
        self.assertEqual({s.value for s in EvidenceStatus},
                         {"pass", "fail", "partial", "expired", "missing"})

    def test_coverage_status_values(self):
        self.assertEqual({s.value for s in CoverageStatus},
                         {"covered", "partial", "uncovered"})

    def test_gap_defaults_evidence_empty(self):
        gap = Gap(requirement_id="X", control_ids=[],
                  status=CoverageStatus.PARTIAL, risk=RiskRating.MEDIUM,
                  likelihood=2, impact=2, detail="d")
        self.assertEqual(gap.evidence, [])


if __name__ == "__main__":
    unittest.main()
