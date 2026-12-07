"""Tests for providers."""

import json
import unittest
from unittest.mock import patch

from ai_compliance_agent.controls import control_keywords
from ai_compliance_agent.providers import (
    FakeProvider, OpenAICompatibleLLM, ProviderError, build_provider)


class TestFakeProvider(unittest.TestCase):
    def setUp(self):
        self.provider = FakeProvider(
            control_keywords=control_keywords())

    def test_map_returns_matching_controls(self):
        reply = self.provider.complete(
            "MAP FDPA-3.1: personal data, encryption")
        self.assertIn("DP-01", reply)
        self.assertIn("DP-02", reply)

    def test_map_unknown_keywords_empty(self):
        reply = self.provider.complete("MAP X: zzzqqq")
        self.assertEqual(reply, "CONTROL-IDS: ")

    def test_map_deterministic(self):
        prompt = "MAP FDPA-3.1: personal data, encryption"
        self.assertEqual(self.provider.complete(prompt),
                         self.provider.complete(prompt))

    def test_remediate_shape(self):
        reply = self.provider.complete("REMEDIATE FDPA-1.1: some text")
        self.assertIn("FDPA-1.1", reply)

    def test_generic_prompt_template(self):
        reply = self.provider.complete("hello there")
        self.assertIn("Compliance note", reply)

    def test_fail_flag_raises(self):
        provider = FakeProvider(fail=True)
        with self.assertRaises(ProviderError):
            provider.complete("MAP X: encryption")

    def test_name(self):
        self.assertEqual(self.provider.name, "fake")


class TestOpenAICompatibleLLM(unittest.TestCase):
    def test_needs_api_key(self):
        with self.assertRaises(ValueError):
            OpenAICompatibleLLM("https://x/v1", "", "gpt-4o-mini")

    def test_complete_parses_response(self):
        llm = OpenAICompatibleLLM("https://x/v1", "key", "gpt-4o-mini")

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps(
                    {"choices": [{"message": {"content": "hello"}}]}
                ).encode()

        with patch("ai_compliance_agent.providers.urllib.request.urlopen",
                   return_value=Resp()):
            self.assertEqual(llm.complete("hi"), "hello")

    def test_http_error_becomes_provider_error(self):
        import urllib.error
        llm = OpenAICompatibleLLM("https://x/v1", "key", "gpt-4o-mini")

        def boom(*a, **k):
            raise urllib.error.HTTPError("https://x/v1", 401, "no",
                                         {}, None)

        with patch("ai_compliance_agent.providers.urllib.request.urlopen",
                   side_effect=boom):
            with self.assertRaises(ProviderError):
                llm.complete("hi")

    def test_bad_shape_becomes_provider_error(self):
        llm = OpenAICompatibleLLM("https://x/v1", "key", "gpt-4o-mini")

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b'{"choices": []}'

        with patch("ai_compliance_agent.providers.urllib.request.urlopen",
                   return_value=Resp()):
            with self.assertRaises(ProviderError):
                llm.complete("hi")


class TestBuildProvider(unittest.TestCase):
    def test_fake(self):
        self.assertIsInstance(build_provider("fake", "", "", ""), FakeProvider)

    def test_openai(self):
        provider = build_provider("openai", "https://x/v1", "k", "m")
        self.assertIsInstance(provider, OpenAICompatibleLLM)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            build_provider("wat", "", "", "")


if __name__ == "__main__":
    unittest.main()
