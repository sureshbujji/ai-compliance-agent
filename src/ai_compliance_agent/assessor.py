"""Assessment engine: coverage, gaps, risk, maturity.

Coverage rule (the one that matters): a requirement is **covered**
only if at least one mapped control has *passing* evidence. Partial
evidence gives partial coverage; expired or missing evidence never
counts as passing. Nothing is silently counted as covered.

Risk matrix (likelihood x impact, each 1..3):

    impact \\ likelihood   1        2        3
    1                     Low      Low      Medium
    2                     Low      Medium   High
    3                     Medium   High     Critical

So high likelihood + high impact = Critical, and the matrix is
tested exhaustively.

Maturity is a 0..5 score: covered requirements count 1, partial
0.5, uncovered 0, averaged over all requirements and scaled to 5.
"""

from __future__ import annotations

import hashlib

from .controls import all_controls
from .evidence import check_controls
from .mapper import map_with_provider
from .models import (Assessment, CoverageStatus, EvidenceStatus, Gap,
                     Regulation, RiskRating)
from .providers import LLMProvider


def risk_rating(likelihood: int, impact: int) -> RiskRating:
    """Risk rating for a likelihood x impact pair (each 1..3)."""
    if likelihood not in (1, 2, 3) or impact not in (1, 2, 3):
        raise ValueError("likelihood and impact must each be 1, 2, or 3")
    score = likelihood * impact
    if score >= 9:
        return RiskRating.CRITICAL
    if score >= 6:
        return RiskRating.HIGH
    if score >= 3:
        return RiskRating.MEDIUM
    return RiskRating.LOW


# Likelihood/impact heuristics for a gap, keyed by coverage status
# and whether the requirement is mandatory.
def _likelihood_for(status: CoverageStatus, mandatory: bool) -> int:
    if status is CoverageStatus.UNCOVERED:
        return 3 if mandatory else 2
    return 2 if mandatory else 1


def _impact_for(status: CoverageStatus, mandatory: bool) -> int:
    if status is CoverageStatus.UNCOVERED:
        return 3 if mandatory else 2
    return 2 if mandatory else 1


def requirement_coverage(requirement_id: str,
                         control_ids: list[str],
                         evidence_results: list[dict]) -> CoverageStatus:
    """Coverage of one requirement from its controls' evidence."""
    if not control_ids:
        return CoverageStatus.UNCOVERED
    results = {r["control_id"]: r["status"]
               for r in evidence_results}
    statuses = [results.get(cid, EvidenceStatus.MISSING.value)
                for cid in control_ids]
    if any(s == EvidenceStatus.PASS.value for s in statuses):
        return CoverageStatus.COVERED
    if any(s == EvidenceStatus.PARTIAL.value for s in statuses):
        return CoverageStatus.PARTIAL
    return CoverageStatus.UNCOVERED


def maturity_score(covered: int, partial: int, total: int) -> float:
    """0..5 maturity: covered=1, partial=0.5, uncovered=0."""
    if total == 0:
        return 0.0
    return round(5.0 * (covered + 0.5 * partial) / total, 2)


def domain_rollups(regulation: Regulation,
                   coverage: dict[str, CoverageStatus]) -> dict[str, dict]:
    """Per-domain coverage: {domain: {total, covered, partial,
    uncovered, coverage_pct}}."""
    rollups: dict[str, dict] = {}
    for req in regulation.requirements:
        entry = rollups.setdefault(
            req.domain, {"total": 0, "covered": 0, "partial": 0,
                         "uncovered": 0})
        entry["total"] += 1
        entry[coverage[req.id].value] += 1
    for entry in rollups.values():
        entry["coverage_pct"] = round(
            100.0 * entry["covered"] / entry["total"], 2) \
            if entry["total"] else 0.0
    return rollups


def assessment_id(company: str, regulation_id: str, as_of: str,
                  evidence_ids: list[str]) -> str:
    """Deterministic id: same inputs -> same id (re-assessment is
    stable)."""
    payload = "|".join([company, regulation_id, as_of,
                        ",".join(sorted(evidence_ids))])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def run_assessment(company: str, regulation: Regulation,
                   evidence: list, as_of: str,
                   provider: LLMProvider | None = None,
                   min_score: float = 2.0) -> Assessment:
    """Run a full assessment.

    1. Map requirements to controls (rule-based + validated LLM
       suggestions; provider failure degrades honestly).
    2. Check evidence per mapped control (staleness-aware).
    3. Score coverage, build gaps with risk ratings, compute
       maturity and overall risk.
    """
    from .models import EvidenceItem  # local import to avoid a cycle
    evidence_items: list[EvidenceItem] = list(evidence)
    mapping, notes = map_with_provider(regulation.requirements, provider,
                                       all_controls(), min_score)
    all_control_ids = sorted({cid for ids in mapping.values()
                              for cid in ids})
    evidence_results = check_controls(all_control_ids, evidence_items,
                                      as_of)
    coverage: dict[str, CoverageStatus] = {}
    for req in regulation.requirements:
        coverage[req.id] = requirement_coverage(
            req.id, mapping[req.id], evidence_results)

    covered = sum(1 for s in coverage.values()
                  if s is CoverageStatus.COVERED)
    partial = sum(1 for s in coverage.values()
                  if s is CoverageStatus.PARTIAL)
    uncovered = sum(1 for s in coverage.values()
                    if s is CoverageStatus.UNCOVERED)
    total = len(regulation.requirements)
    coverage_pct = round(100.0 * covered / total, 2) if total else 0.0

    gaps: list[Gap] = []
    for req in regulation.requirements:
        status = coverage[req.id]
        if status is CoverageStatus.COVERED:
            continue
        likelihood = _likelihood_for(status, req.mandatory)
        impact = _impact_for(status, req.mandatory)
        if status is CoverageStatus.PARTIAL:
            detail = ("Partially covered: mapped control(s) have "
                      "partial or failing evidence.")
        elif not mapping[req.id]:
            detail = ("Uncovered: no control in the library maps to "
                      "this requirement.")
        else:
            detail = ("Uncovered: mapped control(s) have no passing "
                      "evidence (missing or expired).")
        gaps.append(Gap(
            requirement_id=req.id, control_ids=list(mapping[req.id]),
            status=status, risk=risk_rating(likelihood, impact),
            likelihood=likelihood, impact=impact, detail=detail,
            evidence=[r["control_id"] for r in evidence_results
                      if r["control_id"] in mapping[req.id]]))

    # Overall risk is the worst gap risk; no gaps -> Low.
    risk_order = [RiskRating.LOW, RiskRating.MEDIUM, RiskRating.HIGH,
                  RiskRating.CRITICAL]
    overall = RiskRating.LOW
    for gap in gaps:
        if risk_order.index(gap.risk) > risk_order.index(overall):
            overall = gap.risk

    degraded = bool(notes)
    assessment = Assessment(
        id=assessment_id(company, regulation.id, as_of,
                         [e.id for e in evidence_items]),
        company=company, regulation_id=regulation.id,
        regulation_name=regulation.name, as_of=as_of,
        coverage_pct=coverage_pct, covered=covered, partial=partial,
        uncovered=uncovered, total_requirements=total,
        maturity_score=maturity_score(covered, partial, total),
        overall_risk=overall, gaps=gaps, mapping=mapping,
        evidence_results=[dict(r) for r in evidence_results],
        degraded=degraded,
        degradation_notes=notes,
        status="degraded" if degraded else "complete")
    return assessment
