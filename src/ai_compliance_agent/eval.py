"""Golden eval harness for ai-compliance-agent.

Each case in ``eval/golden.json`` names a scenario and the expected
outcome (coverage %, covered / partial / uncovered counts, overall
risk, and whether a plan is expected). The harness runs the
assessment with the deterministic FakeProvider and reports
PASS/FAIL per case. Golden values were produced by running the
engine and reviewed for plausibility — they pin the behaviour so
regressions show up immediately.
"""

from __future__ import annotations

import json
import os

from .assessor import run_assessment
from .policies import get_framework
from .providers import FakeProvider
from .controls import control_keywords
from .scenarios import AS_OF, get_scenario, scenario_evidence

GOLDEN_PATH = os.path.join(os.path.dirname(__file__), "..", "..",
                           "eval", "golden.json")


def load_golden(path: str | None = None) -> list[dict]:
    """Load golden cases from JSON."""
    with open(path or GOLDEN_PATH, encoding="utf-8") as handle:
        return json.load(handle)["cases"]


def run_case(case: dict) -> dict:
    """Run one golden case; returns the case plus actuals and pass."""
    scenario = get_scenario(case["scenario"])
    framework = get_framework(scenario["framework"])
    provider = FakeProvider(control_keywords=control_keywords())
    assessment = run_assessment(
        scenario["company"], framework,
        scenario_evidence(case["scenario"]), AS_OF, provider)
    expected = case["expected"]
    actual = {
        "coverage_pct": assessment.coverage_pct,
        "covered": assessment.covered,
        "partial": assessment.partial,
        "uncovered": assessment.uncovered,
        "overall_risk": assessment.overall_risk.value,
        "gaps": len(assessment.gaps),
    }
    passed = all(actual[k] == v for k, v in expected.items())
    return {"name": case["name"], "scenario": case["scenario"],
            "expected": expected, "actual": actual, "passed": passed}


def run_eval(path: str | None = None) -> dict:
    """Run all golden cases; returns a summary dict."""
    results = [run_case(case) for case in load_golden(path)]
    passed = sum(1 for r in results if r["passed"])
    return {"total": len(results), "passed": passed,
            "failed": len(results) - passed, "results": results}


def format_eval(summary: dict) -> str:
    """Human-readable eval output."""
    lines = ["AI Compliance Agent — golden eval",
             f"Passed {summary['passed']}/{summary['total']} cases"]
    for result in summary["results"]:
        mark = "PASS" if result["passed"] else "FAIL"
        actual = result["actual"]
        lines.append(
            f"[{mark}] {result['name']}: coverage "
            f"{actual['coverage_pct']}% "
            f"({actual['covered']} covered, {actual['partial']} partial, "
            f"{actual['uncovered']} uncovered), risk "
            f"{actual['overall_risk']}, {actual['gaps']} gaps")
        if not result["passed"]:
            lines.append(f"       expected: {result['expected']}")
            lines.append(f"       actual:   {actual}")
    return "\n".join(lines)
