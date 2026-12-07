"""Fictional demo data: companies and their evidence stores.

Every company, person, and evidence item is invented. Evidence
sets are designed to exercise the assessment paths:

* ``northgate`` — strong posture: mostly passing, fresh evidence.
* ``bluepeak`` — mixed posture: some passing, some partial, one
  expired item.
* ``copperline`` — weak posture: thin evidence, several expired
  items, one failing control.
* ``vantage`` — minimal posture: almost no evidence at all.
"""

from __future__ import annotations

from .evidence import evidence_store_from_dict
from .models import EvidenceItem

AS_OF = "2026-11-09"


def _ev(item_id: str, source: str, summary: str, collected: str,
        result: str = "pass", validity_days: int = 365) -> dict:
    return {"id": item_id, "source": source, "summary": summary,
            "collected_date": collected, "validity_days": validity_days,
            "result": result}


# -- Northgate Health: strong -----------------------------------------
NORTHGATE_EVIDENCE: dict[str, list[dict]] = {
    "DP-01": [_ev("EV-NG-01", "KMS key rotation report",
                  "Keys rotated quarterly; last rotation 2026-09-01",
                  "2026-09-01")],
    "DP-02": [_ev("EV-NG-02", "TLS scan report",
                  "All endpoints TLS 1.2+; scan 2026-10-12", "2026-10-12")],
    "DP-03": [_ev("EV-NG-03", "Retention policy + deletion log",
                  "Retention schedule approved; 214 records deleted Q3",
                  "2026-10-01")],
    "DP-04": [_ev("EV-NG-04", "DSAR register",
                  "41 requests fulfilled in 2026, all within 30 days",
                  "2026-10-20")],
    "DP-05": [_ev("EV-NG-05", "Data catalogue export",
                  "98% of stores classified and labelled", "2026-09-15")],
    "AC-01": [_ev("EV-NG-06", "Quarterly access review minutes",
                  "Q3 review complete; 12 orphaned accounts removed",
                  "2026-10-05")],
    "AC-02": [_ev("EV-NG-07", "IdP MFA enforcement report",
                  "MFA enforced for 100% of remote logins", "2026-10-10")],
    "AC-04": [_ev("EV-NG-08", "Access recertification log",
                  "All managers recertified Q3", "2026-10-05")],
    "LM-01": [_ev("EV-NG-09", "SIEM log completeness check",
                  "Central log store complete for Q3", "2026-10-15")],
    "LM-03": [_ev("EV-NG-10", "Log retention config",
                  "12-month retention verified", "2026-09-20")],
    "IR-01": [_ev("EV-NG-11", "Incident response plan v4",
                  "Plan approved 2026-06-01", "2026-06-01")],
    "IR-02": [_ev("EV-NG-12", "Breach notification procedure",
                  "Procedure tested in tabletop, June 2026", "2026-06-15")],
    "IR-03": [_ev("EV-NG-13", "Tabletop exercise report",
                  "June tabletop complete; 3 findings closed",
                  "2026-06-20")],
    "VM-01": [_ev("EV-NG-14", "Vendor risk register",
                  "All vendors assessed; 2 high-risk reassessed",
                  "2026-09-30")],
    "VM-02": [_ev("EV-NG-15", "DPA register",
                  "DPAs on file for all 18 processors", "2026-09-30")],
    "AG-01": [_ev("EV-NG-16", "AI system register",
                  "14 systems registered with owners", "2026-10-01")],
    "AG-02": [_ev("EV-NG-17", "AI risk assessments",
                  "Risk assessments for 3 high-risk systems", "2026-09-25")],
    "AG-03": [_ev("EV-NG-18", "Human review log",
                  "Override path tested monthly", "2026-10-08")],
    "AG-05": [_ev("EV-NG-19", "AI disclosure copy",
                  "Disclosure shown on all customer-facing AI",
                  "2026-08-20")],
    "LM-05": [_ev("EV-NG-20", "Model monitoring dashboard",
                  "Drift checks weekly; no violations Q3", "2026-10-12")],
    "AG-07": [_ev("EV-NG-21", "AI incident log",
                  "2 AI incidents triaged in Q3", "2026-10-10")],
    "AG-04": [_ev("EV-NG-22", "Training-data provenance log",
                  "Provenance documented for 6 datasets", "2026-09-18")],
    "AG-06": [_ev("EV-NG-23", "Model registry export",
                  "Versions tracked; rollback tested", "2026-09-22")],
    "AC-03": [_ev("EV-NG-24", "PAM vault report",
                  "Privileged sessions vaulted and time-boxed",
                  "2026-10-03")],
    "AC-05": [_ev("EV-NG-25", "Provisioning tickets sample",
                  "All elevations ticketed and approved", "2026-10-06")],
    "DP-06": [_ev("EV-NG-26", "Backup restore test",
                  "Quarterly restore test passed", "2026-09-28")],
    "LM-02": [_ev("EV-NG-27", "Alerting rules review",
                  "Anomaly alerts tested monthly", "2026-10-11")],
    "LM-04": [_ev("EV-NG-28", "Vulnerability scan report",
                  "Weekly scans; no criticals open", "2026-10-13")],
    "IR-04": [_ev("EV-NG-29", "Forensic runbook",
                  "Chain-of-custody procedure documented", "2026-07-01")],
    "VM-03": [_ev("EV-NG-30", "Vendor access review",
                  "Vendor access reviewed monthly", "2026-10-07")],
    "VM-04": [_ev("EV-NG-31", "Vendor contract clause extract",
                  "24-hour notification clause in all contracts",
                  "2026-09-30")],
}

# -- Bluepeak Logistics: mixed ----------------------------------------
BLUEPEAK_EVIDENCE: dict[str, list[dict]] = {
    "DP-01": [_ev("EV-BP-01", "KMS key rotation report",
                  "Keys rotated; last rotation 2026-08-15", "2026-08-15")],
    "DP-02": [_ev("EV-BP-02", "TLS scan report",
                  "Two legacy endpoints still on TLS 1.1",
                  "2026-10-12", result="partial")],
    "DP-03": [_ev("EV-BP-03", "Retention policy",
                  "Policy exists; deletion log incomplete",
                  "2026-09-10", result="partial")],
    "AC-02": [_ev("EV-BP-04", "IdP MFA report",
                  "MFA enforced for staff; contractors exempt",
                  "2026-10-02", result="partial")],
    "AC-01": [_ev("EV-BP-05", "Access review minutes",
                  "Q2 review complete; Q3 review overdue",
                  "2026-04-15", validity_days=180)],
    "LM-01": [_ev("EV-BP-06", "SIEM log completeness check",
                  "Central logging live for core systems", "2026-10-01")],
    "LM-04": [_ev("EV-BP-07", "Vulnerability scan report",
                  "3 critical findings open past 14 days",
                  "2026-10-13", result="fail")],
    "IR-01": [_ev("EV-BP-08", "Incident response plan v2",
                  "Plan approved 2025-11-01; review overdue",
                  "2025-11-01", validity_days=365)],
    "VM-02": [_ev("EV-BP-09", "DPA register",
                  "DPAs on file for 11 of 14 processors",
                  "2026-09-15", result="partial")],
    "AG-01": [_ev("EV-BP-10", "AI system register",
                  "9 of 12 systems registered", "2026-09-20",
                  result="partial")],
    "DP-06": [_ev("EV-BP-11", "Backup restore test",
                  "Restore test passed 2026-08-30", "2026-08-30")],
}

# -- Copperline Analytics: weak ---------------------------------------
COPPERLINE_EVIDENCE: dict[str, list[dict]] = {
    "DP-01": [_ev("EV-CL-01", "KMS key rotation report",
                  "Keys last rotated 2024-12-01; rotation overdue",
                  "2024-12-01", validity_days=365)],
    "AC-02": [_ev("EV-CL-02", "IdP MFA report",
                  "MFA enforced for admins only",
                  "2026-10-02", result="partial")],
    "LM-01": [_ev("EV-CL-03", "SIEM log export",
                  "Logs collected for 2 of 5 systems",
                  "2026-09-01", result="partial")],
    "IR-01": [_ev("EV-CL-04", "Incident response plan draft",
                  "Draft plan, never approved",
                  "2026-01-15", result="fail")],
    "AG-02": [_ev("EV-CL-05", "AI risk assessment",
                  "One assessment for a high-risk model, 2025",
                  "2025-06-01", validity_days=365)],
    "DP-02": [_ev("EV-CL-06", "TLS scan report",
                  "Scan failed; endpoints unreachable",
                  "2026-10-12", result="fail")],
}

# -- Vantage Retail: minimal ------------------------------------------
VANTAGE_EVIDENCE: dict[str, list[dict]] = {
    "AC-02": [_ev("EV-VR-01", "IdP MFA report",
                  "MFA enforced for head-office staff only",
                  "2026-10-02", result="partial")],
}

SCENARIOS: dict[str, dict] = {
    "northgate-fdpa": {
        "company": "Northgate Health (fictional)",
        "framework": "FDPA",
        "evidence": NORTHGATE_EVIDENCE,
        "description": "Strong posture against the FDPA.",
    },
    "northgate-ags1": {
        "company": "Northgate Health (fictional)",
        "framework": "AGS-1",
        "evidence": NORTHGATE_EVIDENCE,
        "description": "Strong posture against AGS-1.",
    },
    "bluepeak-fdpa": {
        "company": "Bluepeak Logistics (fictional)",
        "framework": "FDPA",
        "evidence": BLUEPEAK_EVIDENCE,
        "description": "Mixed posture against the FDPA.",
    },
    "bluepeak-csb": {
        "company": "Bluepeak Logistics (fictional)",
        "framework": "CSB-2026",
        "evidence": BLUEPEAK_EVIDENCE,
        "description": "Mixed posture against CSB-2026.",
    },
    "copperline-ags1": {
        "company": "Copperline Analytics (fictional)",
        "framework": "AGS-1",
        "evidence": COPPERLINE_EVIDENCE,
        "description": "Weak posture against AGS-1.",
    },
    "vantage-fdpa": {
        "company": "Vantage Retail (fictional)",
        "framework": "FDPA",
        "evidence": VANTAGE_EVIDENCE,
        "description": "Minimal evidence against the FDPA.",
    },
}


def get_scenario(name: str) -> dict:
    """Return a scenario by name; raises ValueError if unknown."""
    if name not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {name!r}; known: "
            f"{', '.join(sorted(SCENARIOS))}")
    return SCENARIOS[name]


def scenario_evidence(name: str) -> list[EvidenceItem]:
    """Evidence items for a scenario, flattened."""
    return evidence_store_from_dict(get_scenario(name)["evidence"])


def list_scenarios() -> list[str]:
    """Scenario names, sorted."""
    return sorted(SCENARIOS)
