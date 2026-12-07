"""Persistence: JSON state per assessment + JSONL audit trail.

All state lives under ``data_dir`` (from :class:`Config`). Writes
are atomic (temp file + rename) so a crash cannot leave a half-
written assessment.
"""

from __future__ import annotations

import json
import os
import time

from .config import Config
from .models import Assessment


def _atomic_write(path: str, content: str) -> None:
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(content)
    os.replace(tmp, path)


def assessment_path(config: Config, assessment_id: str) -> str:
    return os.path.join(config.assessments_dir,
                        f"{assessment_id}.json")


def audit_path(config: Config, assessment_id: str) -> str:
    return os.path.join(config.assessments_dir,
                        f"{assessment_id}.audit.jsonl")


def save_assessment(config: Config, assessment: Assessment) -> str:
    """Persist an assessment; returns the file path."""
    config.ensure_data_dir()
    path = assessment_path(config, assessment.id)
    _atomic_write(path, json.dumps(assessment.to_dict(), indent=2,
                                   sort_keys=True))
    return path


def load_assessment(config: Config, assessment_id: str) -> Assessment:
    """Load an assessment by id; raises FileNotFoundError if absent."""
    path = assessment_path(config, assessment_id)
    with open(path, encoding="utf-8") as handle:
        return Assessment.from_dict(json.load(handle))


def list_assessments(config: Config) -> list[str]:
    """Ids of all stored assessments, sorted."""
    if not os.path.isdir(config.assessments_dir):
        return []
    ids = [name[:-5] for name in os.listdir(config.assessments_dir)
           if name.endswith(".json")]
    return sorted(ids)


def append_audit(config: Config, assessment_id: str, event: str,
                 detail: str = "") -> None:
    """Append one JSONL audit entry for an assessment."""
    config.ensure_data_dir()
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "assessment_id": assessment_id, "event": event,
             "detail": detail}
    with open(audit_path(config, assessment_id), "a",
              encoding="utf-8") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")


def read_audit(config: Config, assessment_id: str) -> list[dict]:
    """Read the audit trail for an assessment (empty if none)."""
    path = audit_path(config, assessment_id)
    if not os.path.exists(path):
        return []
    entries = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries
