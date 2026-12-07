"""Tests for the CLI (assess/show/approve/remediate/report/eval/demo)."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

from ai_compliance_agent.cli import main
from ai_compliance_agent.store import load_assessment
from ai_compliance_agent.config import Config


def run_cli(argv):
    """Run main() capturing stdout; returns (exit_code, stdout)."""
    buf = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(err):
        code = main(argv)
    return code, buf.getvalue()


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _assess(self, scenario="bluepeak-fdpa"):
        code, out = run_cli(["assess", "--scenario", scenario,
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0, out)
        return out

    def test_assess_scenario(self):
        out = self._assess()
        self.assertIn("Assessment", out)
        self.assertIn("62.5%", out)
        self.assertIn("gaps by severity", out)

    def test_assess_unknown_scenario_exits_2(self):
        with self.assertRaises(SystemExit) as ctx:
            run_cli(["assess", "--scenario", "nope",
                     "--data-dir", self.data_dir])
        self.assertEqual(ctx.exception.code, 2)

    def test_assess_framework_no_evidence(self):
        code, out = run_cli(["assess", "--framework", "FDPA",
                             "--company", "Test Co (fictional)",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("0.0%", out)

    def test_assess_custom_text(self):
        text = ("Section 1.1 — Encryption\n"
                "Personal data must be encrypted at rest.")
        code, out = run_cli(["assess", "--text", text,
                             "--regulation-id", "TST",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("Custom regulation", out)

    def test_show_and_json(self):
        self._assess()
        from ai_compliance_agent.store import list_assessments
        aid = list_assessments(Config.from_env(data_dir=self.data_dir))[0]
        code, out = run_cli(["show", aid, "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("GAP FDPA-4.1", out)
        code, out = run_cli(["show", aid, "--json",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["id"], aid)

    def test_show_missing(self):
        code, out = run_cli(["show", "nope", "--data-dir", self.data_dir])
        self.assertEqual(code, 1)

    def test_approve_plan_gate(self):
        self._assess()
        from ai_compliance_agent.store import list_assessments
        aid = list_assessments(Config.from_env(data_dir=self.data_dir))[0]
        # Approve before drafting -> refused.
        code, _ = run_cli(["approve-plan", aid, "--by", "suresh",
                           "--data-dir", self.data_dir])
        self.assertEqual(code, 1)
        # Draft, then approve.
        code, out = run_cli(["remediate", aid, "--draft",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("Draft plan created", out)
        code, out = run_cli(["approve-plan", aid, "--by", "suresh",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("approved by suresh", out)
        # Accept, then track an action.
        code, _ = run_cli(["remediate", aid, "--accept",
                           "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        code, out = run_cli(["remediate", aid, "--action", "REM-01",
                             "--status", "done",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("REM-01 -> done", out)

    def test_report_refuses_draft(self):
        self._assess()
        from ai_compliance_agent.store import list_assessments
        aid = list_assessments(Config.from_env(data_dir=self.data_dir))[0]
        run_cli(["remediate", aid, "--draft", "--data-dir", self.data_dir])
        code, _ = run_cli(["report", aid, "--data-dir", self.data_dir])
        self.assertEqual(code, 1)
        code, out = run_cli(["report", aid, "--allow-unapproved",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertIn("DRAFT — NOT APPROVED", out)

    def test_report_json_and_file(self):
        self._assess()
        from ai_compliance_agent.store import list_assessments
        aid = list_assessments(Config.from_env(data_dir=self.data_dir))[0]
        code, out = run_cli(["report", aid, "--format", "json",
                             "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["id"], aid)
        out_path = f"{self.data_dir}/report.md"
        code, _ = run_cli(["report", aid, "--out", out_path,
                           "--data-dir", self.data_dir])
        self.assertEqual(code, 0)
        with open(out_path) as handle:
            self.assertIn("Compliance Audit Report", handle.read())

    def test_eval_command(self):
        code, out = run_cli(["eval"])
        self.assertEqual(code, 0)
        self.assertIn("Passed 6/6", out)

    def test_demo_runs_offline(self):
        code, out = run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("Assessment", out)
        self.assertIn("Final report refused (expected)", out)
        self.assertIn("Plan approved by demo-user", out)
        self.assertIn("Demo complete", out)

    def test_remediate_needs_mode(self):
        self._assess()
        from ai_compliance_agent.store import list_assessments
        aid = list_assessments(Config.from_env(data_dir=self.data_dir))[0]
        code, _ = run_cli(["remediate", aid, "--data-dir", self.data_dir])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
