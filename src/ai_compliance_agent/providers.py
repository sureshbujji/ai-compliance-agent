"""LLM providers for ai-compliance-agent.

The provider is used only for *suggestions* — draft requirement-to-
control mappings and draft remediation wording. Every suggestion is
validated against the rule-based engine, so a provider failure can
never silently invent coverage.

* :class:`FakeProvider` — deterministic, offline. Its mapping
  suggestions are computed from the same keyword overlap the
  rule-based mapper uses, so results are reproducible.
* :class:`OpenAICompatibleLLM` — posts to any OpenAI-compatible
  ``/chat/completions`` endpoint. Credentials come from env vars
  only; never required. Raises :class:`ProviderError` on failure so
  callers can fall back honestly.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Protocol


class ProviderError(RuntimeError):
    """An LLM provider call failed (outage, timeout, bad response)."""


class LLMProvider(Protocol):
    """Generates short text completions for compliance work."""

    name: str

    def complete(self, prompt: str) -> str:
        """Return completion text for the given prompt."""
        ...


# ------------------------------------------------------------------- fake

class FakeProvider:
    """Deterministic offline provider.

    Recognises two prompt shapes and answers them deterministically:

    * ``MAP <req-id>: <keywords>`` — returns control ids whose
      keywords overlap the requirement keywords, from the control
      library passed at construction.
    * ``REMEDIATE <req-id>: <text>`` — returns a one-line draft
      remediation action.
    * anything else — returns a short template summary.

    ``fail=True`` makes every call raise :class:`ProviderError`, to
    exercise the honest-degradation path.
    """

    name = "fake"

    def __init__(self, control_keywords: dict[str, list[str]] | None = None,
                 fail: bool = False):
        self.control_keywords = control_keywords or {}
        self.fail = fail

    def complete(self, prompt: str) -> str:
        if self.fail:
            raise ProviderError("fake provider unavailable (simulated)")
        prompt = prompt.strip()
        if prompt.startswith("MAP "):
            return self._map(prompt[4:])
        if prompt.startswith("REMEDIATE "):
            return self._remediate(prompt[10:])
        return ("Compliance note: review the requirement text, confirm the "
                "mapped controls, and record the evidence source.")

    def _map(self, body: str) -> str:
        # "REQ-ID: kw1, kw2, ..." -> "CONTROL-IDS: AC-01, DP-02"
        try:
            _, kw_text = body.split(":", 1)
        except ValueError:
            return "CONTROL-IDS: "
        keywords = {w.strip().lower() for w in kw_text.split(",") if w.strip()}
        scored: list[tuple[int, str]] = []
        for control_id, control_kws in self.control_keywords.items():
            overlap = len(keywords & {k.lower() for k in control_kws})
            if overlap:
                scored.append((overlap, control_id))
        scored.sort(key=lambda item: (-item[0], item[1]))
        ids = [cid for _, cid in scored[:4]]
        return "CONTROL-IDS: " + ", ".join(ids)

    def _remediate(self, body: str) -> str:
        req_id = body.split(":", 1)[0].strip() or "REQ"
        return (f"Draft remediation for {req_id}: assign an owner, "
                "implement the missing control, collect fresh evidence, "
                "and re-run the assessment to confirm coverage.")


# ------------------------------------------------- OpenAI-compatible API

class OpenAICompatibleLLM:
    """Adapter for any OpenAI-compatible chat-completions endpoint.

    Built with ``urllib`` (stdlib only). Raises
    :class:`ProviderError` on HTTP/network errors or unexpected
    response shapes — callers catch it and fall back to the
    rule-based path, flagging the assessment as degraded.
    """

    name = "openai"

    def __init__(self, base_url: str, api_key: str, model: str,
                 timeout: float = 30.0):
        if not api_key:
            raise ValueError("OpenAICompatibleLLM needs an api_key")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system",
                 "content": "You are a compliance assistant. Suggest "
                            "control mappings and remediation wording for "
                            "fictional regulations. Reply with plain text "
                            "only."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.0,
        }
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise ProviderError(
                f"LLM API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"LLM API unreachable: {exc}") from exc
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"unexpected LLM response shape: {body!r}") from exc


def build_provider(provider: str, base_url: str, api_key: str,
                   model: str, control_keywords: dict[str, list[str]]
                   | None = None) -> LLMProvider:
    """Build the configured provider (``fake`` or ``openai``)."""
    if provider == "fake":
        return FakeProvider(control_keywords=control_keywords)
    if provider == "openai":
        return OpenAICompatibleLLM(base_url, api_key, model)
    raise ValueError(f"unknown provider {provider!r}")
