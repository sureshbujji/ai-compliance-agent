"""Regulation parsing and built-in fictional frameworks.

All frameworks here are invented for demonstration: the Fictional
Data Protection Act (FDPA), the AI Governance Standard (AGS-1), and
the Cloud Security Baseline (CSB-2026). They are not real laws or
standards, and no requirement text is copied from any real
regulation.

:func:`parse_regulation_text` turns free-form regulation text into
:class:`~ai_compliance_agent.models.Requirement` objects by splitting
on section headings and extracting keywords.
"""

from __future__ import annotations

import re

from .models import Regulation, Requirement

# Domain keyword table used both for parsing and for mapping.
DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "data protection": ["personal data", "privacy", "data subject",
                        "consent", "minimisation", "minimization",
                        "retention", "erasure", "encryption", "encrypt",
                        "breach", "processor", "purpose", "lawful basis",
                        "processing", "backup", "recovery", "restore"],
    "access control": ["access", "authentication", "mfa", "privilege",
                       "role", "credential", "login", "authorisation",
                       "authorization"],
    "logging & monitoring": ["log", "logging", "audit", "monitor",
                             "alert", "vulnerability", "scan"],
    "incident response": ["incident", "breach", "notification",
                          "notified", "escalation", "forensic",
                          "response"],
    "vendor management": ["vendor", "third party", "supplier",
                          "processor", "contract", "sub-processor"],
    "AI governance": ["ai", "model", "algorithm", "training data",
                      "bias", "transparency", "human oversight",
                      "high-risk", "deployment", "register", "system"],
}

# A flat keyword vocabulary for extraction (word -> canonical keyword).
_KEYWORD_VOCAB = sorted(
    {kw for kws in DOMAIN_KEYWORDS.values() for kw in kws},
    key=len, reverse=True)


def extract_keywords(text: str) -> list[str]:
    """Return the vocabulary keywords present in *text* (lowercased).

    Short keywords (<= 3 chars, e.g. ``ai``) are matched on word
    boundaries only, so "ai" does not match "daily" or "retained".
    """
    lowered = text.lower()
    found = []
    for kw in _KEYWORD_VOCAB:
        if len(kw) <= 3:
            if re.search(r"\b" + re.escape(kw) + r"\b", lowered):
                found.append(kw)
        elif kw in lowered:
            found.append(kw)
    return found


def infer_domain(text: str, keywords: list[str] | None = None) -> str:
    """Pick the domain whose keywords match *text* best."""
    keywords = keywords if keywords is not None else extract_keywords(text)
    kw_set = set(keywords)
    best_domain, best_score = "data protection", 0
    for domain, domain_kws in DOMAIN_KEYWORDS.items():
        score = len(kw_set & set(domain_kws))
        if score > best_score:
            best_domain, best_score = domain, score
    return best_domain


_SECTION_RE = re.compile(
    r"^(?:Section|Article|Clause|§)\s+([\d.]+)\s*[—\-:]\s*(.+)$",
    re.IGNORECASE | re.MULTILINE)


def parse_regulation_text(text: str, regulation_id: str,
                          name: str, version: str = "1.0") -> Regulation:
    """Parse regulation text into a :class:`Regulation`.

    Sections are detected by lines like ``Section 3.2 — Title`` or
    ``Article 4: Title``. Text before the first heading becomes an
    unnumbered preamble requirement only if it is non-empty; text
    with no headings at all becomes a single requirement. Each
    requirement gets keywords and an inferred domain.
    """
    text = (text or "").strip()
    if not text:
        raise ValueError("regulation text must not be empty")
    matches = list(_SECTION_RE.finditer(text))
    requirements: list[Requirement] = []
    if not matches:
        keywords = extract_keywords(text)
        requirements.append(Requirement(
            id=f"{regulation_id}-1", section="General",
            text=text, domain=infer_domain(text, keywords),
            keywords=keywords))
    else:
        preamble = text[:matches[0].start()].strip()
        if preamble:
            keywords = extract_keywords(preamble)
            requirements.append(Requirement(
                id=f"{regulation_id}-0", section="Preamble",
                text=preamble, domain=infer_domain(preamble, keywords),
                keywords=keywords))
        for i, match in enumerate(matches):
            number, title = match.group(1), match.group(2).strip()
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            body = text[start:end].strip()
            full = f"{title}. {body}" if body else title
            keywords = extract_keywords(full)
            requirements.append(Requirement(
                id=f"{regulation_id}-{number}",
                section=f"{number} — {title}",
                text=full, domain=infer_domain(full, keywords),
                keywords=keywords))
    return Regulation(id=regulation_id, name=name, version=version,
                      description=f"Parsed from supplied text "
                                  f"({len(requirements)} requirements).",
                      requirements=requirements)


def _req(reg_id: str, number: str, title: str, text: str,
         mandatory: bool = True) -> Requirement:
    keywords = extract_keywords(f"{title}. {text}")
    return Requirement(id=f"{reg_id}-{number}",
                       section=f"{number} — {title}", text=text,
                       domain=infer_domain(text, keywords),
                       keywords=keywords, mandatory=mandatory)


def framework_fdpa() -> Regulation:
    """Fictional Data Protection Act (FDPA) — invented, 8 requirements."""
    rid = "FDPA"
    return Regulation(
        id=rid, name="Fictional Data Protection Act (FDPA)",
        version="2026.1",
        description="Invented data-protection framework for demonstration.",
        requirements=[
            _req(rid, "1.1", "Lawful basis for processing",
                 "Personal data must only be processed on a documented "
                 "lawful basis, with consent recorded where consent is "
                 "the basis."),
            _req(rid, "2.1", "Data minimisation and retention",
                 "Only personal data needed for the stated purpose is "
                 "collected; data is deleted when the retention period "
                 "ends."),
            _req(rid, "3.1", "Encryption of personal data",
                 "Personal data must be encrypted at rest and in transit "
                 "using current cryptographic standards."),
            _req(rid, "3.2", "Access control for personal data",
                 "Access to personal data is limited to authorised roles, "
                 "protected by multi-factor authentication, and reviewed "
                 "quarterly."),
            _req(rid, "4.1", "Data subject rights",
                 "Data subject access, correction, and erasure requests "
                 "must be fulfilled within 30 days and logged."),
            _req(rid, "5.1", "Breach notification",
                 "Personal-data breaches must be notified to the "
                 "regulator within 72 hours and to affected people "
                 "without undue delay."),
            _req(rid, "6.1", "Processor agreements",
                 "Every vendor processing personal data must sign a data "
                 "processing agreement covering purpose, security, and "
                 "sub-processors."),
            _req(rid, "7.1", "Audit logging",
                 "Access to personal data and changes to it must be "
                 "written to a central audit log retained for 12 months."),
        ])


def framework_ags1() -> Regulation:
    """AI Governance Standard (AGS-1) — invented, 7 requirements."""
    rid = "AGS-1"
    return Regulation(
        id=rid, name="AI Governance Standard (AGS-1)", version="1.0",
        description="Invented AI-governance framework for demonstration.",
        requirements=[
            _req(rid, "1.1", "AI system inventory",
                 "Every AI system must be registered with owner, purpose, "
                 "data sources, and risk tier."),
            _req(rid, "2.1", "AI risk assessment",
                 "High-risk AI systems must have a documented risk "
                 "assessment before deployment and on material change."),
            _req(rid, "2.2", "Training-data governance",
                 "Training data provenance, consent basis, and bias "
                 "checks must be documented per dataset."),
            _req(rid, "3.1", "Human oversight",
                 "High-impact AI decisions must have a named human "
                 "reviewer and an override path."),
            _req(rid, "3.2", "Transparency and disclosure",
                 "People must be told when they are interacting with an "
                 "AI system and what data it uses."),
            _req(rid, "4.1", "Model monitoring",
                 "AI model outputs must be monitored for drift, bias, "
                 "and policy violations, with findings logged."),
            _req(rid, "4.2", "AI incident handling",
                 "Harmful or non-compliant AI outputs must be logged, "
                 "triaged, and reported like security incidents."),
        ])


def framework_csb2026() -> Regulation:
    """Cloud Security Baseline (CSB-2026) — invented, 8 requirements."""
    rid = "CSB-2026"
    return Regulation(
        id=rid, name="Cloud Security Baseline (CSB-2026)", version="2026",
        description="Invented cloud-security baseline for demonstration.",
        requirements=[
            _req(rid, "1.1", "Multi-factor authentication",
                 "Multi-factor authentication is enforced for all remote "
                 "and privileged access to cloud consoles."),
            _req(rid, "1.2", "Privileged access management",
                 "Privileged cloud accounts are vaulted, time-boxed, and "
                 "their use is logged."),
            _req(rid, "2.1", "Encryption at rest and in transit",
                 "Cloud data is encrypted at rest with managed keys and "
                 "in transit with TLS 1.2 or higher."),
            _req(rid, "2.2", "Backup and recovery",
                 "Cloud backups run daily, are encrypted, and are "
                 "restore-tested quarterly."),
            _req(rid, "3.1", "Centralised audit logging",
                 "Cloud control-plane events are written to a central, "
                 "tamper-evident log store retained for 12 months."),
            _req(rid, "3.2", "Vulnerability scanning",
                 "Cloud workloads are scanned weekly; critical findings "
                 "are remediated within 14 days."),
            _req(rid, "4.1", "Vendor risk assessment",
                 "Cloud vendors are risk-assessed before onboarding and "
                 "reassessed annually."),
            _req(rid, "5.1", "Incident response plan",
                 "A documented incident response plan covers cloud "
                 "incidents, with tabletop exercises twice a year."),
        ])


FRAMEWORKS: dict[str, Regulation] = {
    "FDPA": framework_fdpa(),
    "AGS-1": framework_ags1(),
    "CSB-2026": framework_csb2026(),
}


def get_framework(framework_id: str) -> Regulation:
    """Return a built-in framework by id (case-insensitive)."""
    for key, framework in FRAMEWORKS.items():
        if key.lower() == framework_id.lower():
            return framework
    raise ValueError(
        f"unknown framework {framework_id!r}; known: "
        f"{', '.join(sorted(FRAMEWORKS))}")


def list_frameworks() -> list[Regulation]:
    """All built-in fictional frameworks."""
    return list(FRAMEWORKS.values())
