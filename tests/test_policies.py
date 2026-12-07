"""Tests for policies: parsing and built-in frameworks."""

import unittest

from ai_compliance_agent.policies import (
    extract_keywords, framework_ags1, framework_csb2026, framework_fdpa,
    get_framework, infer_domain, list_frameworks, parse_regulation_text)


class TestExtractKeywords(unittest.TestCase):
    def test_finds_keywords(self):
        kws = extract_keywords(
            "Personal data must be protected by encryption.")
        self.assertIn("personal data", kws)
        self.assertIn("encryption", kws)

    def test_ai_not_matched_inside_words(self):
        # "ai" must not match inside "daily" or "retained".
        kws = extract_keywords("Backups run daily and are retained.")
        self.assertNotIn("ai", kws)

    def test_ai_matched_as_word(self):
        kws = extract_keywords("Every AI system must be registered.")
        self.assertIn("ai", kws)

    def test_case_insensitive(self):
        self.assertIn("encryption", extract_keywords("ENCRYPTION required"))


class TestInferDomain(unittest.TestCase):
    def test_access_control(self):
        self.assertEqual(
            infer_domain("Access is protected by multi-factor "
                         "authentication."),
            "access control")

    def test_ai_governance(self):
        self.assertEqual(
            infer_domain("Every AI system must be registered with owner "
                         "and risk tier."),
            "AI governance")

    def test_incident_response(self):
        self.assertEqual(
            infer_domain("Breaches must be notified to the regulator."),
            "incident response")


class TestParseRegulationText(unittest.TestCase):
    def test_sections_split(self):
        text = ("Section 1.1 — Encryption\n"
                "Personal data must be encrypted.\n"
                "Section 2.1 — Access\n"
                "Access requires multi-factor authentication.")
        reg = parse_regulation_text(text, "TST", "Test Reg")
        self.assertEqual(len(reg.requirements), 2)
        self.assertEqual(reg.requirements[0].id, "TST-1.1")
        self.assertEqual(reg.requirements[1].id, "TST-2.1")
        self.assertEqual(reg.requirements[0].domain, "data protection")
        self.assertEqual(reg.requirements[1].domain, "access control")

    def test_no_headings_single_requirement(self):
        reg = parse_regulation_text("Encrypt everything.", "TST", "T")
        self.assertEqual(len(reg.requirements), 1)
        self.assertEqual(reg.requirements[0].id, "TST-1")

    def test_article_headings(self):
        text = "Article 3: Logging\nAll events must be logged."
        reg = parse_regulation_text(text, "TST", "T")
        self.assertEqual(reg.requirements[0].id, "TST-3")

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            parse_regulation_text("   ", "TST", "T")

    def test_preamble_kept(self):
        text = ("This regulation protects data.\n"
                "Section 1.1 — Encryption\nEncrypt personal data.")
        reg = parse_regulation_text(text, "TST", "T")
        self.assertEqual(reg.requirements[0].section, "Preamble")
        self.assertEqual(len(reg.requirements), 2)


class TestFrameworks(unittest.TestCase):
    def test_fdpa_has_8_requirements(self):
        self.assertEqual(len(framework_fdpa().requirements), 8)

    def test_ags1_has_7_requirements(self):
        self.assertEqual(len(framework_ags1().requirements), 7)

    def test_csb_has_8_requirements(self):
        self.assertEqual(len(framework_csb2026().requirements), 8)

    def test_all_requirements_have_keywords(self):
        for fw in list_frameworks():
            for req in fw.requirements:
                self.assertTrue(req.keywords, req.id)

    def test_all_requirements_have_domain(self):
        for fw in list_frameworks():
            for req in fw.requirements:
                self.assertIn(req.domain,
                              ["access control", "data protection",
                               "logging & monitoring", "incident response",
                               "vendor management", "AI governance"])

    def test_get_framework_case_insensitive(self):
        self.assertEqual(get_framework("fdpa").id, "FDPA")

    def test_get_framework_unknown(self):
        with self.assertRaises(ValueError):
            get_framework("GDPR")

    def test_list_frameworks(self):
        self.assertEqual({f.id for f in list_frameworks()},
                         {"FDPA", "AGS-1", "CSB-2026"})

    def test_requirement_ids_unique_per_framework(self):
        for fw in list_frameworks():
            ids = [r.id for r in fw.requirements]
            self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
