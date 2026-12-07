"""Tests for evidence checks and staleness."""

import unittest

from ai_compliance_agent.evidence import (
    check_control, check_controls, evidence_store_from_dict, is_expired,
    parse_date)
from ai_compliance_agent.models import EvidenceItem


def _item(item_id="EV-1", control_id="AC-01", collected="2026-06-01",
          result="pass", validity_days=365):
    return EvidenceItem(id=item_id, control_id=control_id, source="log",
                        summary="ok", collected_date=collected,
                        validity_days=validity_days, result=result)


class TestIsExpired(unittest.TestCase):
    def test_fresh(self):
        self.assertFalse(is_expired(_item(), "2026-11-09"))

    def test_expired(self):
        self.assertFalse(is_expired(_item(), "2027-06-01"))
        self.assertTrue(is_expired(_item(), "2027-06-02"))

    def test_boundary_not_expired_on_expiry_date(self):
        # collected 2026-06-01 + 365 days = 2027-06-01: still valid.
        self.assertFalse(is_expired(_item(), "2027-06-01"))

    def test_validity_override(self):
        self.assertTrue(is_expired(_item(), "2026-09-01",
                                   validity_days=30))

    def test_bad_date_raises(self):
        with self.assertRaises(ValueError):
            parse_date("not-a-date")


class TestCheckControl(unittest.TestCase):
    def test_missing(self):
        result = check_control("AC-01", [], "2026-11-09")
        self.assertEqual(result["status"], "missing")
        self.assertEqual(result["evidence_ids"], [])

    def test_pass(self):
        result = check_control("AC-01", [_item()], "2026-11-09")
        self.assertEqual(result["status"], "pass")

    def test_fail(self):
        result = check_control("AC-01", [_item(result="fail")],
                               "2026-11-09")
        self.assertEqual(result["status"], "fail")

    def test_partial(self):
        result = check_control("AC-01", [_item(result="partial")],
                               "2026-11-09")
        self.assertEqual(result["status"], "partial")

    def test_fail_beats_pass(self):
        items = [_item("EV-1"), _item("EV-2", result="fail")]
        result = check_control("AC-01", items, "2026-11-09")
        self.assertEqual(result["status"], "fail")

    def test_partial_beats_pass(self):
        items = [_item("EV-1"), _item("EV-2", result="partial")]
        result = check_control("AC-01", items, "2026-11-09")
        self.assertEqual(result["status"], "partial")

    def test_expired_does_not_count_as_pass(self):
        item = _item(collected="2024-01-01")
        result = check_control("AC-01", [item], "2026-11-09")
        self.assertEqual(result["status"], "expired")
        self.assertEqual(result["expired_ids"], ["EV-1"])

    def test_expired_ignored_when_live_pass_exists(self):
        items = [_item("EV-1", collected="2024-01-01"),
                 _item("EV-2", collected="2026-10-01")]
        result = check_control("AC-01", items, "2026-11-09")
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["expired_ids"], ["EV-1"])
        self.assertIn("expired", result["detail"])

    def test_wrong_control_ignored(self):
        item = _item(control_id="DP-01")
        result = check_control("AC-01", [item], "2026-11-09")
        self.assertEqual(result["status"], "missing")


class TestCheckControls(unittest.TestCase):
    def test_dedupes(self):
        results = check_controls(["AC-01", "AC-01", "DP-01"], [_item()],
                                 "2026-11-09")
        self.assertEqual([r["control_id"] for r in results],
                         ["AC-01", "DP-01"])

    def test_empty(self):
        self.assertEqual(check_controls([], [], "2026-11-09"), [])


class TestEvidenceStoreFromDict(unittest.TestCase):
    def test_flattens(self):
        items = evidence_store_from_dict({
            "AC-01": [{"id": "EV-1", "source": "s", "summary": "x",
                       "collected_date": "2026-01-01"}]})
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].control_id, "AC-01")


if __name__ == "__main__":
    unittest.main()
