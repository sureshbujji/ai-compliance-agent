"""Tests for persistence."""

import os
import tempfile
import unittest

from ai_compliance_agent.assessor import run_assessment
from ai_compliance_agent.config import Config
from ai_compliance_agent.controls import control_keywords
from ai_compliance_agent.policies import get_framework
from ai_compliance_agent.providers import FakeProvider
from ai_compliance_agent.scenarios import (
    AS_OF, get_scenario, scenario_evidence)
from ai_compliance_agent.store import (
    append_audit, list_assessments, load_assessment, read_audit,
    save_assessment)


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Config.from_env(data_dir=self.tmp.name)
        scenario = get_scenario("bluepeak-fdpa")
        self.assessment = run_assessment(
            scenario["company"], get_framework("FDPA"),
            scenario_evidence("bluepeak-fdpa"), AS_OF,
            FakeProvider(control_keywords=control_keywords()))

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_and_load_round_trip(self):
        save_assessment(self.config, self.assessment)
        loaded = load_assessment(self.config, self.assessment.id)
        self.assertEqual(loaded.to_dict(), self.assessment.to_dict())

    def test_save_returns_path_under_data_dir(self):
        path = save_assessment(self.config, self.assessment)
        self.assertTrue(path.startswith(self.tmp.name))
        self.assertTrue(os.path.exists(path))

    def test_load_missing_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_assessment(self.config, "nope")

    def test_list_assessments(self):
        self.assertEqual(list_assessments(self.config), [])
        save_assessment(self.config, self.assessment)
        self.assertEqual(list_assessments(self.config),
                         [self.assessment.id])

    def test_audit_trail(self):
        save_assessment(self.config, self.assessment)
        append_audit(self.config, self.assessment.id, "assessed", "x")
        append_audit(self.config, self.assessment.id, "plan-approved", "y")
        entries = read_audit(self.config, self.assessment.id)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["event"], "assessed")
        self.assertEqual(entries[1]["event"], "plan-approved")
        self.assertEqual(entries[0]["assessment_id"], self.assessment.id)

    def test_read_audit_empty_when_none(self):
        self.assertEqual(read_audit(self.config, "nope"), [])

    def test_list_empty_when_no_dir(self):
        cfg = Config.from_env(data_dir=os.path.join(self.tmp.name, "n"))
        self.assertEqual(list_assessments(cfg), [])

    def test_save_creates_dirs(self):
        cfg = Config.from_env(
            data_dir=os.path.join(self.tmp.name, "deep", "dir"))
        save_assessment(cfg, self.assessment)
        self.assertTrue(os.path.exists(cfg.assessments_dir))


if __name__ == "__main__":
    unittest.main()
