"""HTTP API + single-page console (stdlib http.server only).

Endpoints:

* ``GET /`` — light-theme HTML console.
* ``GET /controls`` — the control library (optional ``?domain=``).
* ``POST /assessments`` — run an assessment.
  Body: ``{"scenario": "..."}`` or
  ``{"framework": "FDPA", "company": "...", "as_of": "2026-11-09"}``.
* ``GET /assessments/<id>`` — one assessment as JSON.
* ``POST /assessments/<id>/approve-plan`` — ``{"by": "name"}``.
* ``POST /assessments/<id>/remediate`` — ``{"draft": true}`` or
  ``{"accept": true}`` or ``{"action": "REM-01", "status": "done"}``.
* ``GET /assessments/<id>/report`` — Markdown report (refuses a
  final export while the plan is a draft; pass
  ``?allow_unapproved=1`` for a draft-marked export).
"""

from __future__ import annotations

import json
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .assessor import run_assessment
from .config import Config
from .controls import all_controls, controls_by_domain, control_keywords
from .policies import get_framework
from .providers import FakeProvider, OpenAICompatibleLLM
from .remediator import accept_plan, approve_plan, draft_plan, update_action
from .reporter import UnapprovedPlanError, render_report
from .scenarios import AS_OF, get_scenario, scenario_evidence
from .store import (append_audit, list_assessments, load_assessment,
                    save_assessment)

CONSOLE_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AI Compliance Agent</title>
<style>
body{font-family:system-ui,sans-serif;background:#f7f8fa;color:#1c2333;
max-width:900px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.5rem}h2{font-size:1.15rem;margin-top:2rem}
.card{background:#fff;border:1px solid #dfe3ea;border-radius:8px;
padding:1rem;margin:0.75rem 0}
button{background:#2563eb;color:#fff;border:0;border-radius:6px;
padding:0.5rem 0.9rem;cursor:pointer}
button:disabled{background:#94a3b8}
input,select{padding:0.45rem;border:1px solid #cbd5e1;border-radius:6px}
pre{background:#0f172a;color:#e2e8f0;padding:1rem;border-radius:8px;
overflow:auto;white-space:pre-wrap}
.badge{display:inline-block;padding:0.15rem 0.5rem;border-radius:999px;
font-size:0.8rem;background:#e0e7ff}
.warn{color:#b45309}.crit{color:#b91c1c;font-weight:700}
</style></head><body>
<h1>AI Compliance Agent</h1>
<p>Assess a fictional company against a fictional regulation.
All data is invented; the system runs fully offline.</p>
<h2>Run an assessment</h2>
<div class="card">
<label>Scenario
<select id="scenario">
<option value="northgate-fdpa">Northgate Health — FDPA (strong)</option>
<option value="northgate-ags1">Northgate Health — AGS-1 (strong)</option>
<option value="bluepeak-fdpa">Bluepeak Logistics — FDPA (mixed)</option>
<option value="bluepeak-csb">Bluepeak Logistics — CSB-2026 (mixed)</option>
<option value="copperline-ags1">Copperline Analytics — AGS-1 (weak)</option>
<option value="vantage-fdpa">Vantage Retail — FDPA (minimal)</option>
</select></label>
<button onclick="assess()">Assess</button>
</div>
<h2>Result</h2>
<div class="card" id="result">No assessment yet.</div>
<div class="card" id="actions" style="display:none">
<label>Approver <input id="approver" value="demo-user"></label>
<button onclick="draftPlan()">Draft plan</button>
<button onclick="approvePlan()">Approve plan</button>
<button onclick="acceptPlan()">Accept plan</button>
<button onclick="showReport()">Show report</button>
</div>
<pre id="output"></pre>
<script>
let currentId = null;
async function api(path, method, body){
  const r = await fetch(path, {method: method || 'GET',
    headers: {'Content-Type': 'application/json'},
    body: body ? JSON.stringify(body) : undefined});
  const text = await r.text();
  let data; try { data = JSON.parse(text); } catch(e) { data = {raw: text}; }
  if (!r.ok) throw new Error(data.error || text);
  return data;
}
async function assess(){
  const scenario = document.getElementById('scenario').value;
  const a = await api('/assessments', 'POST', {scenario});
  currentId = a.id;
  document.getElementById('result').innerHTML =
    '<b>' + a.company + '</b> — ' + a.regulation_name +
    '<br>Coverage <b>' + a.coverage_pct + '%</b> (' + a.covered + ' covered, ' +
    a.partial + ' partial, ' + a.uncovered + ' uncovered of ' +
    a.total_requirements + ')<br>Maturity ' + a.maturity_score + ' / 5 — ' +
    'overall risk <span class="crit">' + a.overall_risk + '</span> — ' +
    'plan: <span class="badge">' + a.plan_status + '</span>' +
    (a.degraded ? '<br><span class="warn">Degraded: provider fallback used.</span>' : '');
  document.getElementById('actions').style.display = 'block';
  document.getElementById('output').textContent = JSON.stringify(a, null, 2);
}
async function refresh(){
  const a = await api('/assessments/' + currentId);
  document.getElementById('output').textContent = JSON.stringify(a, null, 2);
}
async function draftPlan(){
  await api('/assessments/' + currentId + '/remediate', 'POST', {draft: true});
  await refresh();
}
async function approvePlan(){
  const by = document.getElementById('approver').value;
  await api('/assessments/' + currentId + '/approve-plan', 'POST', {by});
  await refresh();
}
async function acceptPlan(){
  await api('/assessments/' + currentId + '/remediate', 'POST', {accept: true});
  await refresh();
}
async function showReport(){
  const r = await fetch('/assessments/' + currentId + '/report');
  document.getElementById('output').textContent = await r.text();
}
</script></body></html>
"""


def _provider(config: Config):
    if config.provider == "fake":
        return FakeProvider(control_keywords=control_keywords())
    return OpenAICompatibleLLM(config.openai_base_url,
                               config.openai_api_key, config.openai_model)


def _run_assessment_from_body(config: Config, body: dict):
    as_of = body.get("as_of") or AS_OF
    provider = _provider(config)
    if "scenario" in body:
        scenario = get_scenario(body["scenario"])
        framework = get_framework(scenario["framework"])
        return run_assessment(scenario["company"], framework,
                              scenario_evidence(body["scenario"]),
                              as_of, provider)
    framework = get_framework(body["framework"])
    company = body.get("company") or "Unnamed Company (fictional)"
    evidence = []
    if body.get("evidence"):
        from .evidence import evidence_store_from_dict
        evidence = evidence_store_from_dict(body["evidence"])
    return run_assessment(company, framework, evidence, as_of, provider)


class Handler(BaseHTTPRequestHandler):
    """Request handler; ``config`` is set on the server object."""

    config: Config

    def log_message(self, *args):  # keep test output quiet
        pass

    # -- helpers ------------------------------------------------------
    def _send_json(self, status: int, payload) -> None:
        body = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, status: int, text: str,
                   content_type: str = "text/plain") -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _load(self, assessment_id: str):
        try:
            return load_assessment(self.config, assessment_id)
        except FileNotFoundError:
            self._send_json(404, {"error": f"no assessment {assessment_id!r}"})
            return None

    # -- routing ------------------------------------------------------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        if path == "/":
            self._send_text(200, CONSOLE_HTML, "text/html")
            return
        if path == "/controls":
            domain = query.get("domain", [None])[0]
            controls = controls_by_domain(domain) if domain \
                else all_controls()
            self._send_json(200, [c.to_dict() for c in controls])
            return
        if path == "/assessments":
            self._send_json(200, {"assessments": list_assessments(self.config)})
            return
        parts = [p for p in path.split("/") if p]
        if len(parts) == 2 and parts[0] == "assessments":
            assessment = self._load(parts[1])
            if assessment is not None:
                self._send_json(200, assessment.to_dict())
            return
        if len(parts) == 3 and parts[0] == "assessments" \
                and parts[2] == "report":
            assessment = self._load(parts[1])
            if assessment is None:
                return
            framework = get_framework(assessment.regulation_id)
            try:
                text = render_report(
                    assessment, framework, "markdown",
                    allow_unapproved=query.get("allow_unapproved",
                                               ["0"])[0] == "1")
            except UnapprovedPlanError as exc:
                self._send_json(409, {"error": str(exc)})
                return
            self._send_text(200, text, "text/markdown")
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path == "/assessments":
            try:
                body = self._read_json()
                assessment = _run_assessment_from_body(self.config, body)
            except (ValueError, KeyError) as exc:
                self._send_json(400, {"error": str(exc)})
                return
            save_assessment(self.config, assessment)
            append_audit(self.config, assessment.id, "assessed",
                         f"via API; coverage {assessment.coverage_pct}%")
            self._send_json(201, assessment.to_dict())
            return
        parts = [p for p in path.split("/") if p]
        if len(parts) == 3 and parts[0] == "assessments" \
                and parts[2] == "approve-plan":
            assessment = self._load(parts[1])
            if assessment is None:
                return
            try:
                approve_plan(assessment, self._read_json().get("by", ""))
            except ValueError as exc:
                self._send_json(409, {"error": str(exc)})
                return
            save_assessment(self.config, assessment)
            append_audit(self.config, assessment.id, "plan-approved",
                         f"approved by {assessment.approved_by}")
            self._send_json(200, assessment.to_dict())
            return
        if len(parts) == 3 and parts[0] == "assessments" \
                and parts[2] == "remediate":
            assessment = self._load(parts[1])
            if assessment is None:
                return
            body = self._read_json()
            framework = get_framework(assessment.regulation_id)
            try:
                if body.get("draft"):
                    draft_plan(assessment, framework)
                elif body.get("accept"):
                    accept_plan(assessment)
                elif body.get("action") and body.get("status"):
                    update_action(assessment, body["action"],
                                  body["status"])
                else:
                    self._send_json(400, {"error": "remediate needs "
                        "'draft', 'accept', or 'action'+'status'"})
                    return
            except ValueError as exc:
                self._send_json(409, {"error": str(exc)})
                return
            save_assessment(self.config, assessment)
            append_audit(self.config, assessment.id, "remediate",
                         json.dumps(body, sort_keys=True))
            self._send_json(200, assessment.to_dict())
            return
        self._send_json(404, {"error": "not found"})


def make_server(config: Config) -> ThreadingHTTPServer:
    """Build (but do not start) the HTTP server."""

    class _Handler(Handler):
        pass

    server = ThreadingHTTPServer((config.host, config.port), _Handler)
    server.daemon_threads = True
    _Handler.config = config
    return server


def serve(config: Config) -> None:
    """Start the HTTP API + console (blocks until interrupted)."""
    config.ensure_data_dir()
    make_server(config).serve_forever()
