"""Control library for ai-compliance-agent.

Thirty-one controls across six domains. All controls are fictional —
they describe a generic control catalogue, not any real organisation's
control environment.
"""

from __future__ import annotations

from .models import Control

DOMAINS = [
    "access control",
    "data protection",
    "logging & monitoring",
    "incident response",
    "vendor management",
    "AI governance",
]

_CONTROLS: list[Control] = [
    # -- access control -------------------------------------------------
    Control("AC-01", "Role-based access control",
            "access control",
            "Access to systems and data is granted by role, reviewed "
            "quarterly, and revoked on departure.",
            ["access", "role", "permission", "privilege", "authorisation",
             "authorization", "least privilege"],
            "preventive", "quarterly"),
    Control("AC-02", "Multi-factor authentication",
            "access control",
            "MFA is enforced for all remote and privileged access.",
            ["authentication", "mfa", "multi-factor", "login", "credential",
             "password"],
            "preventive", "continuous"),
    Control("AC-03", "Privileged access management",
            "access control",
            "Privileged accounts are vaulted, time-boxed, and their use "
            "is logged.",
            ["privileged", "admin", "access", "vault", "elevation"],
            "preventive", "continuous"),
    Control("AC-04", "Access review and recertification",
            "access control",
            "Managers recertify their teams' access every quarter; "
            "orphaned accounts are disabled.",
            ["access review", "recertification", "orphaned", "dormant",
             "review"],
            "detective", "quarterly"),
    Control("AC-05", "Least-privilege provisioning",
            "access control",
            "New accounts start with minimum permissions; elevation "
            "requires a ticket and an approver.",
            ["least privilege", "provisioning", "access", "approval"],
            "preventive", "continuous"),
    # -- data protection ------------------------------------------------
    Control("DP-01", "Encryption at rest",
            "data protection",
            "Sensitive data is encrypted at rest with managed keys.",
            ["encryption", "encrypt", "at rest", "key", "cryptography",
             "storage", "personal data"],
            "preventive", "continuous"),
    Control("DP-02", "Encryption in transit",
            "data protection",
            "All traffic carrying personal data uses TLS 1.2 or higher.",
            ["encryption", "encrypt", "tls", "in transit", "transport",
             "network", "personal data"],
            "preventive", "continuous"),
    Control("DP-03", "Data minimisation",
            "data protection",
            "Only the personal data needed for a stated purpose is "
            "collected, and it is deleted when no longer needed.",
            ["minimisation", "minimization", "retention", "deletion",
             "purpose", "collection", "personal data", "consent"],
            "preventive", "continuous"),
    Control("DP-04", "Data subject rights handling",
            "data protection",
            "Access, correction, and erasure requests are fulfilled "
            "within the regulatory deadline and logged.",
            ["data subject", "access request", "erasure", "correction",
             "rights", "dsar", "consent", "personal data"],
            "corrective", "continuous"),
    Control("DP-05", "Data classification and labelling",
            "data protection",
            "Data is classified (public / internal / confidential / "
            "restricted) and labelled at creation.",
            ["classification", "labelling", "labeling", "sensitive",
             "inventory", "personal data"],
            "preventive", "continuous"),
    Control("DP-06", "Backup and recovery",
            "data protection",
            "Backups run daily, are encrypted, and are restore-tested "
            "quarterly.",
            ["backup", "recovery", "restore", "resilience", "availability"],
            "corrective", "quarterly"),
    # -- logging & monitoring -------------------------------------------
    Control("LM-01", "Centralised audit logging",
            "logging & monitoring",
            "Security-relevant events are written to a central, "
            "tamper-evident log store.",
            ["logging", "audit log", "centralised", "centralized", "event",
             "tamper"],
            "detective", "continuous"),
    Control("LM-02", "Alerting on anomalous activity",
            "logging & monitoring",
            "Rules alert on anomalous logins, bulk exports, and "
            "privilege changes within minutes.",
            ["alert", "anomaly", "monitoring", "detection", "siem"],
            "detective", "continuous"),
    Control("LM-03", "Log retention",
            "logging & monitoring",
            "Logs are retained for at least 12 months and are "
            "searchable for investigations.",
            ["retention", "log", "archive", "investigation"],
            "preventive", "continuous"),
    Control("LM-04", "Vulnerability scanning",
            "logging & monitoring",
            "Systems are scanned weekly; critical findings are "
            "remediated within 14 days.",
            ["vulnerability", "scanning", "patch", "remediation", "cve"],
            "detective", "continuous"),
    Control("LM-05", "Model output monitoring",
            "logging & monitoring",
            "AI model outputs are sampled and reviewed for drift, "
            "bias, and policy violations.",
            ["model", "monitoring", "drift", "output", "ai", "bias"],
            "detective", "continuous"),
    # -- incident response ----------------------------------------------
    Control("IR-01", "Incident response plan",
            "incident response",
            "A documented incident response plan names roles, "
            "escalation paths, and communication templates.",
            ["incident", "response plan", "escalation", "playbook"],
            "corrective", "annual"),
    Control("IR-02", "Breach notification procedure",
            "incident response",
            "Personal-data breaches are assessed and notified to the "
            "regulator and affected people within the required window.",
            ["breach", "notification", "regulator", "disclosure",
             "incident"],
            "corrective", "continuous"),
    Control("IR-03", "Incident tabletop exercises",
            "incident response",
            "Tabletop exercises run twice a year and findings are "
            "tracked to closure.",
            ["tabletop", "exercise", "drill", "incident", "simulation"],
            "detective", "annual"),
    Control("IR-04", "Forensic evidence preservation",
            "incident response",
            "Incident evidence is preserved with chain of custody for "
            "investigation.",
            ["forensic", "evidence", "chain of custody", "preservation",
             "incident"],
            "corrective", "continuous"),
    # -- vendor management ----------------------------------------------
    Control("VM-01", "Vendor risk assessment",
            "vendor management",
            "New vendors are risk-assessed before onboarding; high-risk "
            "vendors are reassessed annually.",
            ["vendor", "third party", "risk assessment", "onboarding",
             "supplier"],
            "preventive", "annual"),
    Control("VM-02", "Data processing agreements",
            "vendor management",
            "Every processor signs a data processing agreement covering "
            "purpose, security, and sub-processors.",
            ["processor", "agreement", "contract", "dpa", "sub-processor",
             "vendor"],
            "preventive", "continuous"),
    Control("VM-03", "Vendor access controls",
            "vendor management",
            "Vendor access is scoped, time-boxed, and reviewed monthly.",
            ["vendor", "access", "third party", "remote access"],
            "preventive", "monthly"),
    Control("VM-04", "Vendor incident notification",
            "vendor management",
            "Contracts require vendors to notify us of incidents within "
            "24 hours.",
            ["vendor", "incident", "notification", "contract", "sla"],
            "detective", "continuous"),
    # -- AI governance --------------------------------------------------
    Control("AG-01", "AI system inventory",
            "AI governance",
            "Every AI system is registered with owner, purpose, data "
            "sources, and risk tier.",
            ["ai", "inventory", "register", "system", "model"],
            "preventive", "continuous"),
    Control("AG-02", "AI risk assessment",
            "AI governance",
            "High-risk AI systems get a documented risk assessment "
            "before deployment and on material change.",
            ["ai", "risk assessment", "impact assessment", "deployment",
             "high-risk"],
            "preventive", "continuous"),
    Control("AG-03", "Human oversight of AI decisions",
            "AI governance",
            "High-impact AI decisions have a named human reviewer and "
            "an override path.",
            ["ai", "human oversight", "override", "review", "decision",
             "human-in-the-loop"],
            "preventive", "continuous"),
    Control("AG-04", "AI training-data governance",
            "AI governance",
            "Training data provenance, consent basis, and bias checks "
            "are documented per dataset.",
            ["ai", "training data", "provenance", "bias", "dataset",
             "consent"],
            "preventive", "continuous"),
    Control("AG-05", "AI transparency and disclosure",
            "AI governance",
            "People are told when they are interacting with an AI system "
            "and what data it uses.",
            ["ai", "transparency", "disclosure", "notice", "explainability"],
            "preventive", "continuous"),
    Control("AG-06", "AI model versioning and rollback",
            "AI governance",
            "Model versions are tracked and can be rolled back; "
            "deployments are recorded.",
            ["ai", "versioning", "rollback", "deployment", "model",
             "change"],
            "corrective", "continuous"),
    Control("AG-07", "AI incident handling",
            "AI governance",
            "Harmful or non-compliant AI outputs are logged, triaged, "
            "and reported like security incidents.",
            ["ai", "incident", "harm", "output", "triage"],
            "corrective", "continuous"),
]


def all_controls() -> list[Control]:
    """Return a copy of the full control library."""
    return list(_CONTROLS)


def controls_by_domain(domain: str) -> list[Control]:
    """Controls in one domain (case-insensitive)."""
    return [c for c in _CONTROLS if c.domain.lower() == domain.lower()]


def search_controls(query: str) -> list[Control]:
    """Keyword search over title, description, domain, and keywords."""
    q = query.strip().lower()
    if not q:
        return list(_CONTROLS)
    terms = q.split()
    out = []
    for control in _CONTROLS:
        haystack = " ".join([control.title, control.description,
                             control.domain, *control.keywords]).lower()
        if all(t in haystack for t in terms):
            out.append(control)
    return out


def get_control(control_id: str) -> Control | None:
    """Look up a control by id, or ``None``."""
    for control in _CONTROLS:
        if control.id == control_id:
            return control
    return None


def control_keywords() -> dict[str, list[str]]:
    """Map control id -> keywords (feeds the FakeProvider)."""
    return {c.id: list(c.keywords) for c in _CONTROLS}
