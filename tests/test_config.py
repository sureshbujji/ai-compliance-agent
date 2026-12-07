"""Tests for config."""

import os
import unittest

from ai_compliance_agent.config import Config


class TestConfig(unittest.TestCase):
    def test_defaults(self):
        cfg = Config.from_env()
        self.assertEqual(cfg.provider, "fake")
        self.assertEqual(cfg.evidence_validity_days, 365)
        self.assertEqual(cfg.min_coverage_for_pass, 0.8)
        self.assertEqual(cfg.port, 8768)
        self.assertEqual(cfg.host, "127.0.0.1")

    def test_env_vars(self):
        env = dict(os.environ)
        try:
            os.environ["AI_COMPLIANCE_AGENT_PROVIDER"] = "openai"
            os.environ["AI_COMPLIANCE_AGENT_PORT"] = "9001"
            os.environ["AI_COMPLIANCE_AGENT_OPENAI_API_KEY"] = "k"
            cfg = Config.from_env()
            self.assertEqual(cfg.provider, "openai")
            self.assertEqual(cfg.port, 9001)
            cfg.validate()
        finally:
            os.environ.clear()
            os.environ.update(env)

    def test_kwargs_win_over_env(self):
        env = dict(os.environ)
        try:
            os.environ["AI_COMPLIANCE_AGENT_PORT"] = "9001"
            cfg = Config.from_env(port=1234)
            self.assertEqual(cfg.port, 1234)
        finally:
            os.environ.clear()
            os.environ.update(env)

    def test_unknown_kwarg_rejected(self):
        with self.assertRaises(ValueError):
            Config.from_env(nope=1)

    def test_bad_int_env_rejected(self):
        env = dict(os.environ)
        try:
            os.environ["AI_COMPLIANCE_AGENT_PORT"] = "abc"
            with self.assertRaises(ValueError):
                Config.from_env()
        finally:
            os.environ.clear()
            os.environ.update(env)

    def test_validate_unknown_provider(self):
        with self.assertRaises(ValueError):
            Config.from_env(provider="wat").validate()

    def test_validate_openai_needs_key(self):
        with self.assertRaises(ValueError):
            Config.from_env(provider="openai").validate()

    def test_validate_bad_port(self):
        with self.assertRaises(ValueError):
            Config.from_env(port=0).validate()
        with self.assertRaises(ValueError):
            Config.from_env(port=70000).validate()

    def test_validate_bad_coverage_threshold(self):
        with self.assertRaises(ValueError):
            Config.from_env(min_coverage_for_pass=1.5).validate()
        with self.assertRaises(ValueError):
            Config.from_env(min_coverage_for_pass=0.0).validate()

    def test_validate_bad_validity(self):
        with self.assertRaises(ValueError):
            Config.from_env(evidence_validity_days=0).validate()

    def test_paths_under_data_dir(self):
        cfg = Config.from_env(data_dir="/tmp/x")
        self.assertTrue(cfg.assessments_dir.startswith("/tmp/x"))
        self.assertTrue(cfg.stats_path.startswith("/tmp/x"))


if __name__ == "__main__":
    unittest.main()
