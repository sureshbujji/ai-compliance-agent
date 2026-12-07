"""Tests for the control library (31 controls)."""

import unittest

from ai_compliance_agent.controls import (
    DOMAINS, all_controls, control_keywords, controls_by_domain,
    get_control, search_controls)


class TestControls(unittest.TestCase):
    def test_thirty_controls(self):
        self.assertEqual(len(all_controls()), 31)

    def test_all_six_domains_present(self):
        domains = {c.domain for c in all_controls()}
        self.assertEqual(domains, set(DOMAINS))

    def test_at_least_four_per_domain(self):
        for domain in DOMAINS:
            self.assertGreaterEqual(len(controls_by_domain(domain)), 4,
                                    domain)

    def test_ids_unique(self):
        ids = [c.id for c in all_controls()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_control_has_keywords(self):
        for control in all_controls():
            self.assertTrue(control.keywords, control.id)

    def test_get_control(self):
        self.assertEqual(get_control("AC-02").title,
                         "Multi-factor authentication")
        self.assertIsNone(get_control("NOPE-99"))

    def test_search_by_keyword(self):
        results = search_controls("encryption")
        ids = {c.id for c in results}
        self.assertIn("DP-01", ids)
        self.assertIn("DP-02", ids)

    def test_search_multi_term_and(self):
        results = search_controls("vendor incident")
        ids = {c.id for c in results}
        self.assertIn("VM-04", ids)
        self.assertNotIn("VM-01", ids)

    def test_search_empty_returns_all(self):
        self.assertEqual(len(search_controls("")), 31)

    def test_search_case_insensitive(self):
        self.assertEqual(len(search_controls("MFA")),
                         len(search_controls("mfa")))

    def test_controls_by_domain_case_insensitive(self):
        self.assertEqual(len(controls_by_domain("AI GOVERNANCE")), 7)

    def test_control_keywords_map(self):
        kws = control_keywords()
        self.assertEqual(len(kws), 31)
        self.assertIn("mfa", kws["AC-02"])

    def test_control_types_valid(self):
        for control in all_controls():
            self.assertIn(control.control_type,
                          ["preventive", "detective", "corrective"])

    def test_all_controls_copies(self):
        self.assertIsNot(all_controls(), all_controls())


if __name__ == "__main__":
    unittest.main()
