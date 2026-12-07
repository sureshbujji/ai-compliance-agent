"""Configuration for ai-compliance-agent.

Every setting is overridable through ``AI_COMPLIANCE_AGENT_*``
environment variables; explicit keyword arguments win over env vars.
All on-disk state lives under ``data_dir``; the library never writes
anywhere else (in particular, never under the user's home directory).
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def _env_str(name: str, default: str) -> str:
    return os.environ.get(name) or default


@dataclass(frozen=True)
class Config:
    """Runtime configuration. Use :meth:`from_env` to build from env vars."""

    data_dir: str = "./data"
    provider: str = "fake"          # "fake" | "openai"
    evidence_validity_days: int = 365   # default evidence validity window
    min_coverage_for_pass: float = 0.8  # overall coverage to be "compliant"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""        # from env only, never hardcoded
    openai_model: str = "gpt-4o-mini"
    host: str = "127.0.0.1"
    port: int = 8768

    @classmethod
    def from_env(cls, **overrides) -> "Config":
        """Build from env vars; explicit kwargs win over env vars."""
        known = {
            "data_dir": _env_str("AI_COMPLIANCE_AGENT_DATA_DIR", "./data"),
            "provider": _env_str("AI_COMPLIANCE_AGENT_PROVIDER", "fake"),
            "evidence_validity_days": _env_int(
                "AI_COMPLIANCE_AGENT_EVIDENCE_VALIDITY_DAYS", 365),
            "min_coverage_for_pass": _env_float(
                "AI_COMPLIANCE_AGENT_MIN_COVERAGE_FOR_PASS", 0.8),
            "openai_base_url": _env_str(
                "AI_COMPLIANCE_AGENT_OPENAI_BASE_URL",
                "https://api.openai.com/v1"),
            "openai_api_key": _env_str(
                "AI_COMPLIANCE_AGENT_OPENAI_API_KEY", "")
            or _env_str("OPENAI_API_KEY", ""),
            "openai_model": _env_str(
                "AI_COMPLIANCE_AGENT_OPENAI_MODEL", "gpt-4o-mini"),
            "host": _env_str("AI_COMPLIANCE_AGENT_HOST", "127.0.0.1"),
            "port": _env_int("AI_COMPLIANCE_AGENT_PORT", 8768),
        }
        for key, value in overrides.items():
            if key not in known:
                raise ValueError(f"unknown config key {key!r}")
            known[key] = value
        return cls(**known)

    def validate(self) -> None:
        """Raise ValueError on any nonsensical setting."""
        if self.evidence_validity_days <= 0:
            raise ValueError("evidence_validity_days must be positive")
        if not 0.0 < self.min_coverage_for_pass <= 1.0:
            raise ValueError(
                "min_coverage_for_pass must be in (0, 1]")
        if self.provider not in ("fake", "openai"):
            raise ValueError(f"unknown provider {self.provider!r}")
        if self.provider == "openai" and not self.openai_api_key:
            raise ValueError(
                "provider 'openai' needs AI_COMPLIANCE_AGENT_OPENAI_API_KEY "
                "(or OPENAI_API_KEY) set")
        if not (0 < self.port < 65536):
            raise ValueError("port must be in (0, 65536)")

    # -- paths: everything lives under data_dir -------------------------
    @property
    def assessments_dir(self) -> str:
        return os.path.join(self.data_dir, "assessments")

    @property
    def stats_path(self) -> str:
        return os.path.join(self.data_dir, "stats.json")

    def ensure_data_dir(self) -> str:
        os.makedirs(self.assessments_dir, exist_ok=True)
        return self.data_dir
