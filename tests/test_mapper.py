"""Tests for the mapper."""

import unittest

from ai_compliance_agent.controls import all_controls, get_control
from ai_compliance_agent.mapper import (
    coverage_summary, llm_suggest_mapping, map_regulation,
    map_requirement, map_with_provider, score_control)
from ai_compliance_agent.models import Requirement
from ai_compliance_agent.policies import framework_fdpa, framework_ags1
from ai_compliance_agent.providers import FakeProvider, ProviderError
from ai_compliance_agent.controls import control_keywords


def _req(req_id="FDPA-3.1", keywords=None, domain="data protection"):
    return Requirement(id=req_id, section="s", text="t", domain=domain,
                       keywords=keywords or ["personal data", "encryption"])


class TestScoreControl(unittest.TestCase):
    def test_domain_match_adds_one(self):
        req = _req()
        self.assertEqual(score_control(req, get_control("DP-01")), 3.0)
        # DP-06 (backup) shares no keyword: domain only -> 1.0
        self.assertEqual(score_control(req, get_control("DP-06")), 1.0)

    def test_cross_domain_needs_two_hits(self):
        req = _req(keywords=["access", "log"], domain="data protection")
        # LM-01: keywords logging/audit log... "log" matches -> 1 hit,
        # cross-domain -> score 1.0 < 2.0
        self.assertLess(score_control(req, get_control("LM-01")), 2.0)


class TestMapRequirement(unittest.TestCase):
    def test_encryption_maps_to_dp_controls(self):
        ids = [c.id for c in map_requirement(_req())]
        self.assertIn("DP-01", ids)
        self.assertIn("DP-02", ids)
        self.assertNotIn("DP-06", ids)

    def test_no_match_returns_empty(self):
        req = _req(keywords=["zzzqqq"], domain="data protection")
        self.assertEqual(map_requirement(req), [])

    def test_sorted_by_score_then_id(self):
        ids = [c.id for c in map_requirement(_req())]
        self.assertEqual(ids[0], "DP-01")

    def test_custom_min_score(self):
        # With a high threshold nothing maps.
        self.assertEqual(map_requirement(_req(), min_score=99.0), [])


class TestMapRegulation(unittest.TestCase):
    def test_fdpa_every_requirement_maps(self):
        mapping = map_regulation(framework_fdpa().requirements)
        for req_id, ids in mapping.items():
            self.assertTrue(ids, req_id)

    def test_ags1_every_requirement_maps(self):
        mapping = map_regulation(framework_ags1().requirements)
        for req_id, ids in mapping.items():
            self.assertTrue(ids, req_id)

    def test_fdpa_breach_maps_to_ir02(self):
        mapping = map_regulation(framework_fdpa().requirements)
        self.assertIn("IR-02", mapping["FDPA-5.1"])


class TestLlmSuggestMapping(unittest.TestCase):
    def setUp(self):
        self.provider = FakeProvider(
            control_keywords=control_keywords())

    def test_suggestion_validated_by_score(self):
        # "access" alone must not pull AC controls into a data
        # protection requirement with a single weak hit.
        req = Requirement(id="FDPA-4.1", section="s", text="t",
                          domain="data protection",
                          keywords=["data subject", "erasure", "access"])
        ids = llm_suggest_mapping(req, self.provider)
        self.assertIn("DP-04", ids)
        self.assertNotIn("AC-01", ids)

    def test_provider_failure_propagates(self):
        with self.assertRaises(ProviderError):
            llm_suggest_mapping(_req(), FakeProvider(fail=True))

    def test_unknown_ids_dropped(self):
        class Weird(FakeProvider):
            def complete(self, prompt):
                return "CONTROL-IDS: NOPE-99, DP-01"
        ids = llm_suggest_mapping(_req(), Weird())
        self.assertEqual(ids, ["DP-01"])


class TestMapWithProvider(unittest.TestCase):
    def test_failing_provider_falls_back_and_flags(self):
        mapping, notes = map_with_provider(
            framework_fdpa().requirements, FakeProvider(fail=True))
        self.assertTrue(all(mapping.values()))
        self.assertTrue(notes)
        self.assertIn("provider failed", notes[0])

    def test_no_provider_no_notes(self):
        mapping, notes = map_with_provider(
            framework_fdpa().requirements, None)
        self.assertEqual(notes, [])
        self.assertEqual(len(mapping), 8)

    def test_healthy_provider_no_degradation_notes(self):
        _, notes = map_with_provider(
            framework_fdpa().requirements,
            FakeProvider(control_keywords=control_keywords()))
        self.assertEqual(notes, [])


class TestCoverageSummary(unittest.TestCase):
    def test_summary(self):
        summary = coverage_summary({"A": ["X"], "B": []}, 2)
        self.assertEqual(summary, {"total": 2, "mapped": 1,
                                   "unmapped": 1, "mapping_pct": 50.0})

    def test_empty_total(self):
        self.assertEqual(coverage_summary({}, 0)["mapping_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
