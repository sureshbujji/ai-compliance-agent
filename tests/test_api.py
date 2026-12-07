"""Tests for the HTTP API (real requests against a live server)."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from ai_compliance_agent.api import make_server
from ai_compliance_agent.config import Config


def _request(port, method, path, body=None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()


class TestApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Config.from_env(data_dir=self.tmp.name, port=0)
        self.server = make_server(self.config)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmp.cleanup()

    def _assess(self, scenario="bluepeak-fdpa"):
        status, body = _request(self.port, "POST", "/assessments",
                                {"scenario": scenario})
        self.assertEqual(status, 201, body)
        return json.loads(body)

    def test_console_html(self):
        status, body = _request(self.port, "GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("AI Compliance Agent", body)
        self.assertIn("Assess", body)

    def test_controls_list(self):
        status, body = _request(self.port, "GET", "/controls")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)), 31)

    def test_controls_domain_filter(self):
        status, body = _request(self.port, "GET",
                                "/controls?domain=AI%20governance")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)), 7)

    def test_assess_scenario(self):
        data = self._assess()
        self.assertEqual(data["coverage_pct"], 62.5)
        self.assertEqual(data["plan_status"], "none")

    def test_assess_unknown_scenario_400(self):
        status, body = _request(self.port, "POST", "/assessments",
                                {"scenario": "nope"})
        self.assertEqual(status, 400)

    def test_get_assessment(self):
        data = self._assess()
        status, body = _request(self.port, "GET",
                                f"/assessments/{data['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["id"], data["id"])

    def test_get_missing_404(self):
        status, _ = _request(self.port, "GET", "/assessments/nope")
        self.assertEqual(status, 404)

    def test_list_assessments(self):
        data = self._assess()
        status, body = _request(self.port, "GET", "/assessments")
        self.assertEqual(status, 200)
        self.assertIn(data["id"], json.loads(body)["assessments"])

    def test_approve_plan_gate(self):
        data = self._assess()
        aid = data["id"]
        # Approve before drafting -> 409.
        status, _ = _request(self.port, "POST",
                             f"/assessments/{aid}/approve-plan",
                             {"by": "suresh"})
        self.assertEqual(status, 409)
        # Draft, approve, then report exports.
        status, _ = _request(self.port, "POST",
                             f"/assessments/{aid}/remediate",
                             {"draft": True})
        self.assertEqual(status, 200)
        status, body = _request(self.port, "GET",
                                f"/assessments/{aid}/report")
        self.assertEqual(status, 409)
        status, body = _request(self.port, "POST",
                                f"/assessments/{aid}/approve-plan",
                                {"by": "suresh"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["plan_status"], "approved")
        status, body = _request(self.port, "GET",
                                f"/assessments/{aid}/report")
        self.assertEqual(status, 200)
        self.assertIn("Compliance Audit Report", body)

    def test_remediate_action_tracking(self):
        data = self._assess()
        aid = data["id"]
        _request(self.port, "POST", f"/assessments/{aid}/remediate",
                 {"draft": True})
        _request(self.port, "POST", f"/assessments/{aid}/approve-plan",
                 {"by": "suresh"})
        status, body = _request(
            self.port, "POST", f"/assessments/{aid}/remediate",
            {"action": "REM-01", "status": "done"})
        self.assertEqual(status, 200)
        plan = json.loads(body)["plan"]
        self.assertEqual(plan[0]["status"], "done")

    def test_unknown_route_404(self):
        status, _ = _request(self.port, "GET", "/nope")
        self.assertEqual(status, 404)

    def test_report_draft_marked_export(self):
        data = self._assess()
        aid = data["id"]
        _request(self.port, "POST", f"/assessments/{aid}/remediate",
                 {"draft": True})
        status, body = _request(
            self.port, "GET",
            f"/assessments/{aid}/report?allow_unapproved=1")
        self.assertEqual(status, 200)
        self.assertIn("DRAFT — NOT APPROVED", body)


if __name__ == "__main__":
    unittest.main()
