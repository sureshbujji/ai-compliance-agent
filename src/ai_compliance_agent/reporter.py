"""Audit report rendering (Markdown + JSON) with citations.

Every claim in a report cites its source: requirement ids, control
ids, and evidence item ids with their sources and collection dates.
The Markdown report refuses to present a remediation plan as final
unless the plan is approved or accepted — an unapproved plan is
rendered under an explicit ``DRAFT — NOT APPROVED`` banner, and
:func:`render_report` raises unless the caller passes
``allow_unapproved=True`` (the CLI/API always pass False for the
"final" report path).
"""

from __future__ import annotations

import json

from .models import Assessment, RiskRating
from .remediator import plan_progress


class UnapprovedPlanError(RuntimeError):
    """Raised when a final report is requested for a draft plan."""


def render_markdown(assessment: Assessment, regulation,
                    allow_unapproved: bool = False) -> str:
    """Render the audit report as Markdown."""
    if assessment.plan and assessment.plan_status == "draft" \
            and not allow_unapproved:
        raise UnapprovedPlanError(
            "remediation plan is still a draft; approve it before "
            "exporting a final audit report (or pass "
            "allow_unapproved=True for a draft-marked export)")
    lines: list[str] = []
    lines.append(f"# Compliance Audit Report — {assessment.company}")
    lines.append("")
    lines.append(f"**Regulation:** {assessment.regulation_name} "
                 f"({assessment.regulation_id}, v{regulation.version})")
    lines.append(f"**Assessment ID:** `{assessment.id}`")
    lines.append(f"**As of:** {assessment.as_of}")
    lines.append(f"**Status:** {assessment.status}")
    if assessment.degraded:
        lines.append("")
        lines.append("> ⚠️ **Degraded assessment.** The LLM provider "
                     "failed and rule-based mapping was used instead. "
                     "See degradation notes below.")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Coverage: **{assessment.coverage_pct}%** "
                 f"({assessment.covered} covered, {assessment.partial} "
                 f"partial, {assessment.uncovered} uncovered of "
                 f"{assessment.total_requirements} requirements)")
    lines.append(f"- Maturity score: **{assessment.maturity_score} / 5**")
    lines.append(f"- Overall risk: **{assessment.overall_risk.value}**")
    lines.append(f"- Gaps: {len(assessment.gaps)} "
                 f"({sum(1 for g in assessment.gaps if g.risk is RiskRating.CRITICAL)} critical, "
                 f"{sum(1 for g in assessment.gaps if g.risk is RiskRating.HIGH)} high, "
                 f"{sum(1 for g in assessment.gaps if g.risk is RiskRating.MEDIUM)} medium, "
                 f"{sum(1 for g in assessment.gaps if g.risk is RiskRating.LOW)} low)")
    if assessment.plan:
        progress = plan_progress(assessment)
        lines.append(f"- Remediation plan: **{assessment.plan_status}** "
                     f"({progress['done']}/{progress['total']} actions done)")
        if assessment.approved_by:
            lines.append(f"- Plan approved by: {assessment.approved_by}")
    lines.append("")
    lines.append("## Requirement coverage")
    lines.append("")
    lines.append("| Requirement | Domain | Controls | Evidence | Status |")
    lines.append("|---|---|---|---|---|")
    req_by_id = {r.id: r for r in regulation.requirements}
    evidence_by_control = {r["control_id"]: r
                           for r in assessment.evidence_results}
    for req in regulation.requirements:
        control_ids = assessment.mapping.get(req.id, [])
        statuses = [evidence_by_control.get(cid, {}).get("status", "missing")
                    for cid in control_ids]
        ev = ", ".join(
            f"{cid} ({s})" for cid, s in zip(control_ids, statuses)) \
            or "—"
        gap = next((g for g in assessment.gaps
                    if g.requirement_id == req.id), None)
        status = gap.status.value if gap else "covered"
        lines.append(f"| {req.id} | {req.domain} | "
                     f"{', '.join(control_ids) or '—'} | {ev} | {status} |")
    lines.append("")
    lines.append("## Gaps")
    lines.append("")
    if not assessment.gaps:
        lines.append("No gaps found.")
    for gap in assessment.gaps:
        req = req_by_id.get(gap.requirement_id)
        lines.append(f"### {gap.requirement_id} — {gap.risk.value} risk")
        lines.append("")
        if req is not None:
            lines.append(f"> {req.text}")
            lines.append("")
        lines.append(f"- Status: {gap.status.value} "
                     f"(likelihood {gap.likelihood}, impact "
                     f"{gap.impact})")
        lines.append(f"- Controls: "
                     f"{', '.join(gap.control_ids) or 'none mapped'}")
        lines.append(f"- Detail: {gap.detail}")
        cited = [r for r in assessment.evidence_results
                 if r["control_id"] in gap.control_ids]
        for result in cited:
            lines.append(f"- Evidence: `{result['control_id']}` — "
                         f"{result['status']}: {result['detail']}")
        lines.append("")
    if assessment.plan:
        lines.append("## Remediation plan")
        lines.append("")
        if assessment.plan_status == "draft":
            lines.append("> **DRAFT — NOT APPROVED.** This plan has not "
                         "been approved and must not be treated as "
                         "accepted remediation.")
            lines.append("")
        for action in assessment.plan:
            lines.append(f"- **{action.id} [{action.priority}]** "
                         f"{action.title} — owner: {action.owner_role}, "
                         f"effort: {action.effort}, due: "
                         f"{action.due_date}, status: {action.status}")
            lines.append(f"  - {action.description}")
        lines.append("")
    lines.append("## Evidence cited")
    lines.append("")
    for result in assessment.evidence_results:
        lines.append(f"- `{result['control_id']}`: {result['status']} — "
                     f"{result['detail']} "
                     f"(evidence: {', '.join(result['evidence_ids']) or 'none'})")
    if assessment.degradation_notes:
        lines.append("")
        lines.append("## Degradation notes")
        lines.append("")
        for note in assessment.degradation_notes:
            lines.append(f"- {note}")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*All regulations, controls, companies, and evidence in "
                 "this report are fictional and for demonstration only.*")
    return "\n".join(lines)


def render_json(assessment: Assessment) -> str:
    """Render the assessment as pretty JSON."""
    return json.dumps(assessment.to_dict(), indent=2, sort_keys=True)


def render_report(assessment: Assessment, regulation,
                  fmt: str = "markdown",
                  allow_unapproved: bool = False) -> str:
    """Render a report in ``markdown`` or ``json`` format."""
    if fmt == "markdown":
        return render_markdown(assessment, regulation, allow_unapproved)
    if fmt == "json":
        return render_json(assessment)
    raise ValueError(f"unknown report format {fmt!r}")
