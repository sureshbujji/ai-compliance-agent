# ai-compliance-agent

A production-grade **AI compliance copilot**: it takes a regulation
or policy (free text, or a built-in fictional framework) and
produces an audit-ready compliance assessment. It parses the
regulation into requirements, maps each requirement to a control
library, checks evidence for every mapped control, scores gaps and
risk, drafts a remediation plan behind an explicit human approval
gate, tracks remediation, and exports an audit report with
citations. Standard library only — no pip dependencies, no network
calls on the default path. **All data is fictional** (invented
regulations, controls, companies, and evidence); nothing here is a
real law, a real company, or a real control environment, and nothing
is presented as one.

## What it does

Assessing a fictional company against the fictional Fictional Data
Protection Act (FDPA) produces a coverage score (a requirement is
covered only if at least one mapped control has *passing* evidence —
partial evidence is partial coverage, never silently counted as
covered), a gap list with likelihood × impact risk ratings, a
maturity score (0–5), and per-domain rollups. A remediation plan is
then drafted — one action per gap, with owner role, effort, due
date, and priority — but it stays a **draft** until a human
approves it: the final audit report refuses to export while the
plan is unapproved, and remediation actions cannot be tracked
until the plan is approved. Evidence older than its validity
window is flagged expired and never counts as passing. If the LLM
provider fails, mapping falls back to the rule-based engine and the
assessment is flagged **degraded** — a failure is never a silent
success. Re-assessing the same inputs yields the same result
(deterministic ids, deterministic FakeProvider).

## Architecture

```
regulation text / framework ──► policies (parse + 3 fictional frameworks)
                                     │
                     controls (31)   │  mapper (keyword overlap + validated
                     (6 domains)     │   LLM suggestions, never invented)
                                     ▼
                     evidence ──► assessor (coverage rule, risk matrix,
                     (staleness)      maturity, per-domain rollups)
                                     │
                     providers        ▼
                     (FakeProvider /  remediator (plan + approval gate +
                      OpenAI LLM)      tracking)
                                     │
                                     ▼
                     reporter: Markdown + JSON audit report with citations
                                     │  (refuses final export for draft plans)
                                     ▼
                     store: atomic JSON state + JSONL audit trail
                                     ▼
                     api: stdlib http.server — /assessments /approve-plan
                          /remediate /report /controls + HTML console
                                     ▼
                     eval: golden harness on seeded scenarios
                     cli: assess/show/approve-plan/remediate/report/
                          eval/serve/demo
```

| Module | Responsibility |
|---|---|
| `config` | `AI_COMPLIANCE_AGENT_*` env vars; kwargs win over env; all state under `data_dir` |
| `models` | `Regulation`, `Requirement`, `Control`, `EvidenceItem`, `Gap`, `RemediationAction`, `Assessment`, `RiskRating` |
| `policies` | Regulation-text parsing (section/keyword extraction); built-in fictional frameworks FDPA, AGS-1, CSB-2026 |
| `controls` | Control library: 31 controls across access control, data protection, logging & monitoring, incident response, vendor management, AI governance |
| `mapper` | Requirement → control mapping by keyword overlap; LLM suggestions validated against the same threshold |
| `evidence` | Evidence checks (pass/fail/partial/expired/missing) with validity-window staleness |
| `assessor` | Coverage rule, risk matrix (likelihood × impact), maturity score, domain rollups, deterministic assessment ids |
| `remediator` | Remediation plan generation + approval gate (draft → approved → accepted) + action tracking |
| `reporter` | Markdown + JSON audit reports with citations; refuses final export for draft plans |
| `store` | Atomic JSON state per assessment + JSONL audit trail |
| `scenarios` | Seeded fictional companies: Northgate (strong), Bluepeak (mixed), Copperline (weak), Vantage (minimal) |
| `providers` | `LLMProvider` protocol; deterministic `FakeProvider` + `OpenAICompatibleLLM` (env-configured, never required) |
| `api` | stdlib HTTP API + JSONL query log |
| `eval` | Golden eval harness (`eval/golden.json`, 6 cases) |
| `cli` | `assess`, `show`, `approve-plan`, `remediate`, `report`, `eval`, `serve`, `demo` |

## Quick start

```bash
# Run the offline demo (fictional data; state lives in /tmp and is removed)
PYTHONPATH=src python3 -m ai_compliance_agent demo

# Assess a fictional company, then draft/approve a plan and export the report
PYTHONPATH=src python3 -m ai_compliance_agent assess --scenario bluepeak-fdpa --data-dir /tmp/compliance-data
PYTHONPATH=src python3 -m ai_compliance_agent show <id> --data-dir /tmp/compliance-data
PYTHONPATH=src python3 -m ai_compliance_agent remediate <id> --draft --data-dir /tmp/compliance-data
PYTHONPATH=src python3 -m ai_compliance_agent approve-plan <id> --by suresh --data-dir /tmp/compliance-data
PYTHONPATH=src python3 -m ai_compliance_agent report <id> --data-dir /tmp/compliance-data

# Track remediation (only after approval)
PYTHONPATH=src python3 -m ai_compliance_agent remediate <id> --action REM-01 --status done --data-dir /tmp/compliance-data

# Assess from regulation text or a framework with no evidence
PYTHONPATH=src python3 -m ai_compliance_agent assess --text "Section 1.1 — Encryption
Personal data must be encrypted at rest." --regulation-id TST --data-dir /tmp/compliance-data
PYTHONPATH=src python3 -m ai_compliance_agent assess --framework AGS-1 --company "Test Co (fictional)" --data-dir /tmp/compliance-data

# Golden eval harness
PYTHONPATH=src python3 -m ai_compliance_agent eval

# HTTP API + console on http://127.0.0.1:8768
PYTHONPATH=src python3 -m ai_compliance_agent serve --data-dir /tmp/compliance-data
```

Scenarios: `northgate-fdpa` / `northgate-ags1` (strong posture,
100% coverage), `bluepeak-fdpa` / `bluepeak-csb` (mixed, with
partial and expired evidence), `copperline-ags1` (weak, expired and
failing evidence), `vantage-fdpa` (minimal evidence).

Configuration is via `AI_COMPLIANCE_AGENT_*` env vars
(`AI_COMPLIANCE_AGENT_DATA_DIR`,
`AI_COMPLIANCE_AGENT_EVIDENCE_VALIDITY_DAYS`,
`AI_COMPLIANCE_AGENT_MIN_COVERAGE_FOR_PASS`,
`AI_COMPLIANCE_AGENT_PROVIDER`,
`AI_COMPLIANCE_AGENT_OPENAI_API_KEY`,
`AI_COMPLIANCE_AGENT_OPENAI_BASE_URL`,
`AI_COMPLIANCE_AGENT_OPENAI_MODEL`,
`AI_COMPLIANCE_AGENT_HOST`, `AI_COMPLIANCE_AGENT_PORT`); explicit
kwargs and `--data-dir` win over env vars. To use a real LLM for
mapping suggestions, set `AI_COMPLIANCE_AGENT_PROVIDER=openai` and
`AI_COMPLIANCE_AGENT_OPENAI_API_KEY`; keys are never hardcoded, and
the LLM only ever *suggests* mappings — suggestions that fail the
keyword-overlap threshold are dropped.

## Example output (demo)

```
=== ai-compliance-agent demo: fictional compliance audit ===
All data is fictional — invented regulations, controls, companies, and evidence. Runs fully offline.

Assessment ad0cf4ff6ae0: Bluepeak Logistics (fictional)
  regulation: Fictional Data Protection Act (FDPA)
  as of: 2026-11-09  status: complete
  coverage: 62.5% (5 covered, 1 partial, 2 uncovered of 8)
  maturity: 3.44 / 5   overall risk: Critical
  gaps by severity: Critical 2, High 0, Medium 1, Low 0
  plan: none

Assessment 039a36984e1f: Northgate Health (fictional)
  regulation: Fictional Data Protection Act (FDPA)
  as of: 2026-11-09  status: complete
  coverage: 100.0% (8 covered, 0 partial, 0 uncovered of 8)
  maturity: 5.0 / 5   overall risk: Low
  gaps by severity: Critical 0, High 0, Medium 0, Low 0
  plan: none

Draft remediation plan for ad0cf4ff6ae0: 3 actions, status draft.
Final report refused (expected): remediation plan is still a draft; approve it before exporting a final audit report (or pass allow_unapproved=True for a draft-marked export)
Plan approved by demo-user; report now exports (4990 chars).

Demo complete. Say the word and I'll push it to GitHub.
```

## Test results

Run the suite from the project root:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -t .
```

| Suite | Tests | Result |
|---|---|---|
| `test_config` | 11 | pass |
| `test_models` | 12 | pass |
| `test_policies` | 21 | pass |
| `test_controls` | 14 | pass |
| `test_mapper` | 17 | pass |
| `test_evidence` | 17 | pass |
| `test_assessor` | 28 | pass |
| `test_providers` | 14 | pass |
| `test_remediator` | 16 | pass |
| `test_reporter` | 10 | pass |
| `test_store` | 8 | pass |
| `test_api` (real HTTP) | 12 | pass |
| `test_cli` | 12 | pass |
| `test_eval` + scenarios | 11 | pass |
| **Total** | **203** | **all pass (~6.3 s)** |

## Eval results

```bash
PYTHONPATH=src python3 -m ai_compliance_agent eval
```

```
AI Compliance Agent — golden eval
Passed 6/6 cases
[PASS] northgate-fdpa-fully-covered: coverage 100.0% (8 covered, 0 partial, 0 uncovered), risk Low, 0 gaps
[PASS] northgate-ags1-fully-covered: coverage 100.0% (7 covered, 0 partial, 0 uncovered), risk Low, 0 gaps
[PASS] bluepeak-fdpa-mixed: coverage 62.5% (5 covered, 1 partial, 2 uncovered), risk Critical, 3 gaps
[PASS] bluepeak-csb-mixed: coverage 37.5% (3 covered, 2 partial, 3 uncovered), risk Critical, 5 gaps
[PASS] copperline-ags1-weak: coverage 0.0% (0 covered, 0 partial, 7 uncovered), risk Critical, 7 gaps
[PASS] vantage-fdpa-minimal: coverage 0.0% (0 covered, 1 partial, 7 uncovered), risk Critical, 8 gaps
```

The Bluepeak cases show the interesting paths: FDPA-3.2 is partial
(MFA evidence covers staff but not contractors), FDPA-4.1 is
uncovered (no DSAR evidence at all), and the CSB case has an
expired access-review (collected 2026-04-15, 180-day validity)
that correctly does not count as passing. Copperline's evidence is
mostly expired or failing, so it scores 0% — expired evidence is
never silently counted.

## Honest limitations

- **Fictional data only.** Every regulation, control, company, and
  evidence item is invented; the system assesses nothing real and
  must never be presented as legal or compliance advice.
- **Heuristic mapping.** The mapper is keyword overlap plus a
  domain bonus; it does not understand regulation semantics. LLM
  suggestions are validated against the same threshold, so the LLM
  can never invent coverage — but a genuinely novel requirement
  may map to no control at all (reported as uncovered, not hidden).
- **The risk matrix is a judgement call.** Likelihood and impact
  are derived from coverage status and whether the requirement is
  mandatory (1–3 each); real risk assessment needs human judgement.
- **Evidence is self-asserted.** The evidence store is supplied by
  the user; the system checks dates and recorded results, it does
  not verify that the underlying evidence is genuine.
- **Single-assessor model.** Assessments are deterministic given
  the same inputs, but there is no multi-reviewer workflow or
  change history beyond the JSONL audit trail.

## License

MIT — see `LICENSE`.
