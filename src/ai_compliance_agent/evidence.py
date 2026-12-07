"""Evidence collection and staleness checks.

Evidence lives in a fictional evidence store: a dict of
``control_id -> list[EvidenceItem]`` per company. A check result is
one of ``pass`` / ``fail`` / ``partial`` / ``expired`` / ``missing``:

* no evidence at all for a control -> ``missing``
* evidence exists but its validity window has lapsed relative to the
  assessment date -> ``expired`` (it never counts as passing)
* otherwise the worst recorded result wins: a failing item beats a
  passing one, a partial item beats a pass.

Staleness uses a plain date comparison so tests can anchor on a
fixed ``as_of`` date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .models import EvidenceItem, EvidenceStatus


def parse_date(value: str) -> date:
    """Parse an ISO date (``YYYY-MM-DD``); raise ValueError otherwise."""
    return date.fromisoformat(value)


def is_expired(item: EvidenceItem, as_of: str,
               validity_days: int | None = None) -> bool:
    """True when ``as_of`` is past the item's validity window.

    ``validity_days`` overrides the item's own window when given.
    """
    window = validity_days if validity_days is not None \
        else item.validity_days
    collected = parse_date(item.collected_date)
    expires = collected + timedelta(days=window)
    return parse_date(as_of) > expires


def check_control(control_id: str,
                  evidence: list[EvidenceItem],
                  as_of: str) -> dict[str, object]:
    """Check one control against its evidence.

    Returns a dict with ``control_id``, ``status`` (an
    :class:`EvidenceStatus` value), ``evidence_ids`` (all items
    considered), ``expired_ids``, and a human-readable ``detail``.
    """
    items = [e for e in evidence if e.control_id == control_id]
    if not items:
        return {"control_id": control_id,
                "status": EvidenceStatus.MISSING.value,
                "evidence_ids": [], "expired_ids": [],
                "detail": "No evidence on file for this control."}
    live = [e for e in items if not is_expired(e, as_of)]
    expired_ids = [e.id for e in items if is_expired(e, as_of)]
    if not live:
        return {"control_id": control_id,
                "status": EvidenceStatus.EXPIRED.value,
                "evidence_ids": [e.id for e in items],
                "expired_ids": expired_ids,
                "detail": f"All {len(items)} evidence item(s) expired; "
                          "fresh evidence is required."}
    results = {e.result.lower() for e in live}
    if "fail" in results:
        status, detail = (EvidenceStatus.FAIL,
                          "At least one evidence item failed.")
    elif "partial" in results:
        status, detail = (EvidenceStatus.PARTIAL,
                          "Evidence is partial; the control is not fully "
                          "demonstrated.")
    else:
        status, detail = (EvidenceStatus.PASS,
                          "Evidence supports the control.")
    if expired_ids:
        detail += (f" ({len(expired_ids)} older item(s) expired and "
                   "were ignored.)")
    return {"control_id": control_id, "status": status.value,
            "evidence_ids": [e.id for e in live],
            "expired_ids": expired_ids, "detail": detail}


def check_controls(control_ids: list[str],
                   evidence: list[EvidenceItem],
                   as_of: str) -> list[dict[str, object]]:
    """Check every control in ``control_ids`` (deduped, order kept)."""
    seen: list[str] = []
    for cid in control_ids:
        if cid not in seen:
            seen.append(cid)
    return [check_control(cid, evidence, as_of) for cid in seen]


def evidence_store_from_dict(data: dict[str, list[dict]]) -> list[EvidenceItem]:
    """Flatten a ``{control_id: [evidence dict, ...]}`` store."""
    items: list[EvidenceItem] = []
    for control_id, entries in data.items():
        for entry in entries:
            item = dict(entry)
            item.setdefault("control_id", control_id)
            items.append(EvidenceItem.from_dict(item))
    return items
