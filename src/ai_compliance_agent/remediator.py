"""Remediation planning behind an explicit approval gate.

A plan is generated from an assessment's gaps: one action per gap,
with an owner role, effort, due date, and priority derived from the
gap's risk. A plan starts as ``draft``. Nothing in a draft plan is
"accepted": :func:`approve_plan` flips the assessment to
``approved`` and records who approved it, and only an approved plan
may be marked ``accepted`` (remediation tracked to completion).
Attempting to accept or export a final report for an unapproved
plan is refused — the gate is enforced in code, not just in the UI.
"""

from __future__ import annotations

from datetime import date, timedelta

from .models import Assessment, Gap, RemediationAction, RiskRating

# Owner role per domain; remediation ownership is by function, not
# by named person (fictional companies, fictional staff).
OWNER_BY_DOMAIN = {
    "access control": "Identity & Access Manager",
    "data protection": "Data Protection Officer",
    "logging & monitoring": "Security Operations Lead",
    "incident response": "Incident Response Lead",
    "vendor management": "Vendor Risk Manager",
    "AI governance": "AI Governance Lead",
}

_PRIORITY = {RiskRating.CRITICAL: "P1", RiskRating.HIGH: "P1",
             RiskRating.MEDIUM: "P2", RiskRating.LOW: "P3"}
_EFFORT = {RiskRating.CRITICAL: "high", RiskRating.HIGH: "high",
           RiskRating.MEDIUM: "medium", RiskRating.LOW: "low"}
_DUE_DAYS = {RiskRating.CRITICAL: 14, RiskRating.HIGH: 30,
             RiskRating.MEDIUM: 60, RiskRating.LOW: 90}


def _owner_for_gap(gap: Gap, regulation) -> str:
    for req in regulation.requirements:
        if req.id == gap.requirement_id:
            return OWNER_BY_DOMAIN.get(req.domain, "Compliance Manager")
    return "Compliance Manager"


def generate_plan(assessment: Assessment, regulation,
                  as_of: str | None = None) -> list[RemediationAction]:
    """Build a draft remediation plan from the assessment's gaps.

    Gaps are ordered Critical -> High -> Medium -> Low, then by
    requirement id, so the plan is deterministic.
    """
    anchor = date.fromisoformat(as_of or assessment.as_of)
    risk_order = {RiskRating.CRITICAL: 0, RiskRating.HIGH: 1,
                  RiskRating.MEDIUM: 2, RiskRating.LOW: 3}
    gaps = sorted(assessment.gaps,
                  key=lambda g: (risk_order[g.risk], g.requirement_id))
    actions: list[RemediationAction] = []
    for i, gap in enumerate(gaps, start=1):
        due = anchor + timedelta(days=_DUE_DAYS[gap.risk])
        if gap.status.value == "partial":
            title = (f"Complete evidence for {gap.requirement_id}")
            description = ("Collect the missing evidence for the mapped "
                           "control(s) and re-run the assessment to "
                           "confirm full coverage.")
        elif not gap.control_ids:
            title = (f"Define a control for {gap.requirement_id}")
            description = ("No control in the library maps to this "
                           "requirement. Define and approve a new control, "
                           "then collect evidence for it.")
        else:
            title = (f"Implement control(s) for {gap.requirement_id}")
            description = ("Implement or repair the mapped control(s), "
                           "collect fresh evidence, and re-run the "
                           "assessment to confirm coverage.")
        actions.append(RemediationAction(
            id=f"REM-{i:02d}", gap_requirement_id=gap.requirement_id,
            title=title, description=description,
            owner_role=_owner_for_gap(gap, regulation),
            effort=_EFFORT[gap.risk],
            due_date=due.isoformat(), priority=_PRIORITY[gap.risk],
            status="open", control_ids=list(gap.control_ids)))
    return actions


def draft_plan(assessment: Assessment, regulation,
               as_of: str | None = None) -> Assessment:
    """Attach a draft plan to the assessment (status ``draft``)."""
    assessment.plan = generate_plan(assessment, regulation, as_of)
    assessment.plan_status = "draft"
    return assessment


def approve_plan(assessment: Assessment, approver: str) -> Assessment:
    """Approve a draft plan. The gate: only a ``draft`` plan can be
    approved; approving anything else raises ValueError."""
    if assessment.plan_status != "draft":
        raise ValueError(
            f"cannot approve a plan in status "
            f"{assessment.plan_status!r}; expected 'draft'")
    if not approver or not approver.strip():
        raise ValueError("approver name is required")
    assessment.plan_status = "approved"
    assessment.approved_by = approver.strip()
    return assessment


def accept_plan(assessment: Assessment) -> Assessment:
    """Mark an approved plan as accepted (remediation may proceed).

    Refuses unless the plan is ``approved`` — a draft plan is never
    silently accepted.
    """
    if assessment.plan_status != "approved":
        raise ValueError(
            f"cannot accept a plan in status "
            f"{assessment.plan_status!r}; expected 'approved'")
    assessment.plan_status = "accepted"
    return assessment


def update_action(assessment: Assessment, action_id: str,
                  status: str) -> RemediationAction:
    """Move one remediation action to a new status.

    Allowed statuses: open, in_progress, done, blocked. Actions can
    only be tracked once the plan is approved or accepted.
    """
    if status not in ("open", "in_progress", "done", "blocked"):
        raise ValueError(f"unknown action status {status!r}")
    if assessment.plan_status not in ("approved", "accepted"):
        raise ValueError(
            "remediation tracking requires an approved plan; current "
            f"status is {assessment.plan_status!r}")
    for action in assessment.plan:
        if action.id == action_id:
            action.status = status
            return action
    raise ValueError(f"unknown remediation action {action_id!r}")


def plan_progress(assessment: Assessment) -> dict[str, int | float]:
    """Progress summary: counts by status and % done."""
    total = len(assessment.plan)
    done = sum(1 for a in assessment.plan if a.status == "done")
    blocked = sum(1 for a in assessment.plan if a.status == "blocked")
    in_progress = sum(1 for a in assessment.plan
                      if a.status == "in_progress")
    return {"total": total, "done": done, "in_progress": in_progress,
            "blocked": blocked, "open": total - done - in_progress - blocked,
            "pct_done": round(100.0 * done / total, 2) if total else 0.0}
