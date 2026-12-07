"""Tests for the assessor: coverage, risk matrix, maturity."""

import unittest

from ai_compliance_agent.assessor import (
    assessment_id, domain_rollups, maturity_score, requirement_coverage,
    risk_rating, run_assessment)
from ai_compliance_agent.controls import control_keywords
from ai_compliance_agent.models import (
    CoverageStatus, EvidenceItem, RiskRating)
from ai_compliance_agent.policies import (
    framework_ags1, framework_fdpa, get_framework)
from ai_compliance_agent.providers import FakeProvider
from ai_compliance_agent.scenarios import (
    AS_OF, get_scenario, scenario_evidence)


def _fake():
    return FakeProvider(control_keywords=control_keywords())


def _run(name):
    scenario = get_scenario(name)
    return run_assessment(scenario["company"],
                          get_framework(scenario["framework"]),
                          scenario_evidence(name), AS_OF, _fake())


class TestRiskRating(unittest.TestCase):
    def test_matrix_exhaustive(self):
        expected = {
            (1, 1): RiskRating.LOW, (1, 2): RiskRating.LOW,
            (1, 3): RiskRating.MEDIUM,
            (2, 1): RiskRating.LOW, (2, 2): RiskRating.MEDIUM,
            (2, 3): RiskRating.HIGH,
            (3, 1): RiskRating.MEDIUM, (3, 2): RiskRating.HIGH,
            (3, 3): RiskRating.CRITICAL,
        }
        for (likelihood, impact), rating in expected.items():
            with self.subTest(likelihood=likelihood, impact=impact):
                self.assertEqual(risk_rating(likelihood, impact), rating)

    def test_high_high_is_critical(self):
        self.assertEqual(risk_rating(3, 3), RiskRating.CRITICAL)

    def test_invalid_rejected(self):
        with self.assertRaises(ValueError):
            risk_rating(0, 2)
        with self.assertRaises(ValueError):
            risk_rating(2, 4)


class TestRequirementCoverage(unittest.TestCase):
    def _results(self, statuses):
        return [{"control_id": cid, "status": s}
                for cid, s in statuses.items()]

    def test_covered_needs_passing_evidence(self):
        results = self._results({"AC-01": "pass"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01"], results),
            CoverageStatus.COVERED)

    def test_partial_evidence_is_partial(self):
        results = self._results({"AC-01": "partial"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01"], results),
            CoverageStatus.PARTIAL)

    def test_fail_is_uncovered(self):
        results = self._results({"AC-01": "fail"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01"], results),
            CoverageStatus.UNCOVERED)

    def test_expired_is_uncovered(self):
        results = self._results({"AC-01": "expired"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01"], results),
            CoverageStatus.UNCOVERED)

    def test_missing_is_uncovered(self):
        results = self._results({"AC-01": "missing"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01"], results),
            CoverageStatus.UNCOVERED)

    def test_no_controls_is_uncovered(self):
        self.assertEqual(requirement_coverage("R", [], []),
                         CoverageStatus.UNCOVERED)

    def test_one_pass_among_fails_covers(self):
        results = self._results({"AC-01": "fail", "AC-02": "pass"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01", "AC-02"], results),
            CoverageStatus.COVERED)

    def test_partial_plus_fail_is_partial(self):
        results = self._results({"AC-01": "fail", "AC-02": "partial"})
        self.assertEqual(
            requirement_coverage("R", ["AC-01", "AC-02"], results),
            CoverageStatus.PARTIAL)


class TestMaturityScore(unittest.TestCase):
    def test_all_covered_is_five(self):
        self.assertEqual(maturity_score(8, 0, 8), 5.0)

    def test_none_covered_is_zero(self):
        self.assertEqual(maturity_score(0, 0, 8), 0.0)

    def test_partial_counts_half(self):
        self.assertEqual(maturity_score(0, 8, 8), 2.5)

    def test_mixed(self):
        self.assertEqual(maturity_score(5, 1, 8), 3.44)

    def test_empty_total(self):
        self.assertEqual(maturity_score(0, 0, 0), 0.0)


class TestRunAssessment(unittest.TestCase):
    def test_northgate_fdpa_full_coverage(self):
        a = _run("northgate-fdpa")
        self.assertEqual(a.coverage_pct, 100.0)
        self.assertEqual(a.overall_risk, RiskRating.LOW)
        self.assertEqual(a.maturity_score, 5.0)
        self.assertEqual(a.gaps, [])
        self.assertFalse(a.degraded)

    def test_bluepeak_fdpa_mixed(self):
        a = _run("bluepeak-fdpa")
        self.assertEqual(a.coverage_pct, 62.5)
        self.assertEqual((a.covered, a.partial, a.uncovered), (5, 1, 2))
        self.assertEqual(a.overall_risk, RiskRating.CRITICAL)
        self.assertEqual(len(a.gaps), 3)

    def test_vantage_minimal(self):
        a = _run("vantage-fdpa")
        self.assertEqual(a.coverage_pct, 0.0)
        self.assertEqual(a.partial, 1)
        self.assertEqual(a.maturity_score, 0.31)

    def test_copperline_expired_evidence_uncovered(self):
        a = _run("copperline-ags1")
        self.assertEqual(a.coverage_pct, 0.0)
        self.assertEqual(a.uncovered, 7)

    def test_deterministic_id(self):
        a1 = _run("bluepeak-fdpa")
        a2 = _run("bluepeak-fdpa")
        self.assertEqual(a1.id, a2.id)
        self.assertEqual(a1.to_dict(), a2.to_dict())

    def test_id_changes_with_inputs(self):
        a1 = _run("bluepeak-fdpa")
        a2 = _run("bluepeak-csb")
        self.assertNotEqual(a1.id, a2.id)

    def test_assessment_id_stable(self):
        self.assertEqual(
            assessment_id("C", "FDPA", "2026-11-09", ["EV-1", "EV-2"]),
            assessment_id("C", "FDPA", "2026-11-09", ["EV-2", "EV-1"]))

    def test_failing_provider_degrades_honestly(self):
        scenario = get_scenario("bluepeak-fdpa")
        a = run_assessment(
            scenario["company"], get_framework("FDPA"),
            scenario_evidence("bluepeak-fdpa"), AS_OF,
            FakeProvider(fail=True))
        self.assertTrue(a.degraded)
        self.assertEqual(a.status, "degraded")
        self.assertTrue(a.degradation_notes)
        # Rule-based mapping still produced the same coverage.
        self.assertEqual(a.coverage_pct, 62.5)

    def test_no_provider_ok(self):
        scenario = get_scenario("northgate-fdpa")
        a = run_assessment(scenario["company"], get_framework("FDPA"),
                           scenario_evidence("northgate-fdpa"), AS_OF,
                           None)
        self.assertEqual(a.coverage_pct, 100.0)

    def test_domain_rollups(self):
        a = _run("bluepeak-fdpa")
        rollups = domain_rollups(framework_fdpa(), {
            req.id: (CoverageStatus.COVERED
                     if req.id not in {g.requirement_id for g in a.gaps}
                     else next(g.status for g in a.gaps
                               if g.requirement_id == req.id))
            for req in framework_fdpa().requirements})
        self.assertIn("data protection", rollups)
        self.assertEqual(rollups["data protection"]["total"], 5)

    def test_gap_detail_mentions_reason(self):
        a = _run("vantage-fdpa")
        gap = next(g for g in a.gaps if g.requirement_id == "FDPA-4.1")
        self.assertIn("no passing evidence", gap.detail)

    def test_evidence_results_recorded(self):
        a = _run("northgate-fdpa")
        self.assertTrue(a.evidence_results)
        self.assertTrue(all("status" in r for r in a.evidence_results))


if __name__ == "__main__":
    unittest.main()
