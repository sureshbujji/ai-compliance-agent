"""Data models for ai-compliance-agent.

All types are plain dataclasses with ``to_dict`` / ``from_dict``
round-trips so assessments persist as JSON. Every regulation,
control, company, and piece of evidence in this package is
fictional; nothing here describes a real law, a real company, or a
real control environment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RiskRating(str, Enum):
    """Overall risk rating for a gap or an assessment."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


class EvidenceStatus(str, Enum):
    """Outcome of a single evidence check."""

    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"
    EXPIRED = "expired"
    MISSING = "missing"


class CoverageStatus(str, Enum):
    """Coverage state of one requirement."""

    COVERED = "covered"
    PARTIAL = "partial"
    UNCOVERED = "uncovered"


@dataclass
class Requirement:
    """One requirement extracted from a regulation or policy."""

    id: str                       # e.g. "FDPA-3.2"
    section: str                  # e.g. "Article 3 — Data minimisation"
    text: str
    domain: str                   # e.g. "data protection"
    keywords: list[str] = field(default_factory=list)
    mandatory: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "section": self.section, "text": self.text,
                "domain": self.domain, "keywords": list(self.keywords),
                "mandatory": self.mandatory}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Requirement":
        return cls(**data)


@dataclass
class Regulation:
    """A regulation or policy: a named framework plus requirements."""

    id: str                       # e.g. "FDPA"
    name: str
    version: str
    description: str
    requirements: list[Requirement] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "version": self.version,
                "description": self.description,
                "requirements": [r.to_dict() for r in self.requirements]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Regulation":
        return cls(id=data["id"], name=data["name"],
                   version=data["version"], description=data["description"],
                   requirements=[Requirement.from_dict(r)
                                 for r in data.get("requirements", [])])


@dataclass
class Control:
    """One control in the control library."""

    id: str                       # e.g. "AC-01"
    title: str
    domain: str
    description: str
    keywords: list[str] = field(default_factory=list)
    control_type: str = "preventive"   # preventive | detective | corrective
    frequency: str = "continuous"      # continuous | monthly | quarterly | annual

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "title": self.title, "domain": self.domain,
                "description": self.description,
                "keywords": list(self.keywords),
                "control_type": self.control_type,
                "frequency": self.frequency}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Control":
        return cls(**data)


@dataclass
class EvidenceItem:
    """One piece of evidence for a control, from the evidence store."""

    id: str
    control_id: str
    source: str                   # e.g. "IAM audit log export"
    summary: str
    collected_date: str           # ISO date, e.g. "2026-08-15"
    validity_days: int = 365
    result: str = "pass"          # pass | fail | partial

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "control_id": self.control_id,
                "source": self.source, "summary": self.summary,
                "collected_date": self.collected_date,
                "validity_days": self.validity_days,
                "result": self.result}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceItem":
        return cls(**data)


@dataclass
class Gap:
    """A compliance gap: a requirement that is not fully covered."""

    requirement_id: str
    control_ids: list[str]
    status: CoverageStatus
    risk: RiskRating
    likelihood: int               # 1..3
    impact: int                   # 1..3
    detail: str
    evidence: list[str] = field(default_factory=list)  # evidence item ids

    def to_dict(self) -> dict[str, Any]:
        return {"requirement_id": self.requirement_id,
                "control_ids": list(self.control_ids),
                "status": self.status.value, "risk": self.risk.value,
                "likelihood": self.likelihood, "impact": self.impact,
                "detail": self.detail, "evidence": list(self.evidence)}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Gap":
        return cls(requirement_id=data["requirement_id"],
                   control_ids=list(data.get("control_ids", [])),
                   status=CoverageStatus(data["status"]),
                   risk=RiskRating(data["risk"]),
                   likelihood=data["likelihood"], impact=data["impact"],
                   detail=data["detail"],
                   evidence=list(data.get("evidence", [])))


@dataclass
class RemediationAction:
    """One remediation action in a remediation plan."""

    id: str
    gap_requirement_id: str
    title: str
    description: str
    owner_role: str
    effort: str                   # low | medium | high
    due_date: str                 # ISO date
    priority: str                 # P1 | P2 | P3
    status: str = "open"          # open | in_progress | done | blocked
    control_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id,
                "gap_requirement_id": self.gap_requirement_id,
                "title": self.title, "description": self.description,
                "owner_role": self.owner_role, "effort": self.effort,
                "due_date": self.due_date, "priority": self.priority,
                "status": self.status,
                "control_ids": list(self.control_ids)}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RemediationAction":
        return cls(**data)


@dataclass
class Assessment:
    """A full compliance assessment for one company + regulation."""

    id: str
    company: str
    regulation_id: str
    regulation_name: str
    as_of: str                    # ISO date the assessment is anchored to
    coverage_pct: float           # 0..100
    covered: int
    partial: int
    uncovered: int
    total_requirements: int
    maturity_score: float         # 0..5
    overall_risk: RiskRating
    gaps: list[Gap] = field(default_factory=list)
    mapping: dict[str, list[str]] = field(default_factory=dict)
    evidence_results: list[dict[str, Any]] = field(default_factory=list)
    plan_status: str = "none"     # none | draft | approved | accepted
    plan: list[RemediationAction] = field(default_factory=list)
    approved_by: str = ""
    degraded: bool = False        # True when a provider fell back
    degradation_notes: list[str] = field(default_factory=list)
    status: str = "complete"      # complete | degraded

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "company": self.company,
                "regulation_id": self.regulation_id,
                "regulation_name": self.regulation_name,
                "as_of": self.as_of, "coverage_pct": self.coverage_pct,
                "covered": self.covered, "partial": self.partial,
                "uncovered": self.uncovered,
                "total_requirements": self.total_requirements,
                "maturity_score": self.maturity_score,
                "overall_risk": self.overall_risk.value,
                "gaps": [g.to_dict() for g in self.gaps],
                "mapping": {k: list(v) for k, v in self.mapping.items()},
                "evidence_results": self.evidence_results,
                "plan_status": self.plan_status,
                "plan": [a.to_dict() for a in self.plan],
                "approved_by": self.approved_by,
                "degraded": self.degraded,
                "degradation_notes": list(self.degradation_notes),
                "status": self.status}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Assessment":
        return cls(
            id=data["id"], company=data["company"],
            regulation_id=data["regulation_id"],
            regulation_name=data["regulation_name"], as_of=data["as_of"],
            coverage_pct=data["coverage_pct"], covered=data["covered"],
            partial=data["partial"], uncovered=data["uncovered"],
            total_requirements=data["total_requirements"],
            maturity_score=data["maturity_score"],
            overall_risk=RiskRating(data["overall_risk"]),
            gaps=[Gap.from_dict(g) for g in data.get("gaps", [])],
            mapping={k: list(v) for k, v in
                     data.get("mapping", {}).items()},
            evidence_results=list(data.get("evidence_results", [])),
            plan_status=data.get("plan_status", "none"),
            plan=[RemediationAction.from_dict(a)
                  for a in data.get("plan", [])],
            approved_by=data.get("approved_by", ""),
            degraded=data.get("degraded", False),
            degradation_notes=list(data.get("degradation_notes", [])),
            status=data.get("status", "complete"))
