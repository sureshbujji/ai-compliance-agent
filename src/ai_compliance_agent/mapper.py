"""Requirement → control mapping.

The rule-based mapper scores every control by keyword overlap with
a requirement (domain match counts double). The LLM provider may
suggest extra mappings, but a suggestion is only kept if the
suggested control exists in the library — an LLM can never invent
coverage. When the provider fails, mapping falls back to the
rule-based result and the caller flags the assessment as degraded.
"""

from __future__ import annotations

from .controls import all_controls, get_control
from .models import Control, Requirement
from .providers import LLMProvider, ProviderError


def _keyword_overlap(req_keywords: list[str],
                     control: Control) -> int:
    req = {k.lower() for k in req_keywords}
    ctrl = {k.lower() for k in control.keywords}
    return len(req & ctrl)


def score_control(requirement: Requirement, control: Control) -> float:
    """Overlap score: keyword hits + 1 if the domains match.

    A same-domain control needs at least one keyword hit to map
    (score >= 2); a cross-domain control needs at least two.
    """
    score = float(_keyword_overlap(requirement.keywords, control))
    if control.domain.lower() == requirement.domain.lower():
        score += 1.0
    return score


def map_requirement(requirement: Requirement,
                    controls: list[Control] | None = None,
                    min_score: float = 2.0) -> list[Control]:
    """Rule-based mapping: controls scoring >= ``min_score``.

    Sorted by score (desc), then control id. Returns an empty list
    when nothing reaches the threshold — an uncovered requirement,
    not an error.
    """
    controls = controls if controls is not None else all_controls()
    scored = [(score_control(requirement, c), c) for c in controls]
    kept = [(s, c) for s, c in scored if s >= min_score]
    kept.sort(key=lambda item: (-item[0], item[1].id))
    return [c for _, c in kept]


def map_regulation(requirements: list[Requirement],
                   controls: list[Control] | None = None,
                   min_score: float = 2.0) -> dict[str, list[str]]:
    """Map every requirement; returns {requirement_id: [control ids]}."""
    return {req.id: [c.id for c in map_requirement(req, controls, min_score)]
            for req in requirements}


def llm_suggest_mapping(requirement: Requirement,
                        provider: LLMProvider,
                        min_score: float = 2.0) -> list[str]:
    """Ask the provider for extra control ids for one requirement.

    Only ids that exist in the control library *and* pass the same
    keyword-overlap threshold as the rule-based mapper are returned;
    unknown or too-weak ids are dropped. Raises
    :class:`ProviderError` when the provider fails.
    """
    prompt = (f"MAP {requirement.id}: "
              f"{', '.join(requirement.keywords)}")
    reply = provider.complete(prompt)
    ids: list[str] = []
    if "CONTROL-IDS:" in reply:
        raw = reply.split("CONTROL-IDS:", 1)[1]
        for token in raw.replace("\n", ",").split(","):
            token = token.strip()
            control = get_control(token) if token else None
            if control is None or token in ids:
                continue
            if score_control(requirement, control) >= min_score:
                ids.append(token)
    return ids


def map_with_provider(requirements: list[Requirement],
                      provider: LLMProvider | None,
                      controls: list[Control] | None = None,
                      min_score: float = 2.0) -> tuple[dict[str, list[str]],
                                                       list[str]]:
    """Rule-based mapping plus validated LLM suggestions.

    Returns ``(mapping, notes)``. ``notes`` records provider
    failures only — a successful suggestion is not degradation.
    The rule-based mapping is always the floor: a provider failure
    never removes a mapping.
    """
    mapping = map_regulation(requirements, controls, min_score)
    notes: list[str] = []
    if provider is None:
        return mapping, notes
    for req in requirements:
        try:
            suggested = llm_suggest_mapping(req, provider, min_score)
        except ProviderError as exc:
            notes.append(f"provider failed for {req.id}: {exc}; "
                         "used rule-based mapping only")
            continue
        for control_id in suggested:
            if control_id not in mapping[req.id]:
                mapping[req.id].append(control_id)
    return mapping, notes


def coverage_summary(mapping: dict[str, list[str]],
                     total: int) -> dict[str, int | float]:
    """How many requirements have at least one mapped control."""
    mapped = sum(1 for ids in mapping.values() if ids)
    return {"total": total, "mapped": mapped,
            "unmapped": total - mapped,
            "mapping_pct": round(100.0 * mapped / total, 2) if total else 0.0}
