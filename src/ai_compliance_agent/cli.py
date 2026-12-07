"""Command-line interface for ai-compliance-agent.

Subcommands:

* ``assess`` — run an assessment from a scenario, a framework, or
  regulation text; persists it and prints a summary.
* ``show`` — print a stored assessment.
* ``approve-plan`` — approve a draft remediation plan (the gate).
* ``remediate`` — draft a plan, or update one action's status.
* ``report`` — render the audit report (markdown/json).
* ``eval`` — run the golden eval harness.
* ``serve`` — start the HTTP API + console.
* ``demo`` — end-to-end offline demo (data in /tmp, removed after).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile

from . import __version__
from .api import serve
from .assessor import run_assessment
from .config import Config
from .controls import control_keywords
from .eval import format_eval, run_eval
from .models import Assessment
from .policies import get_framework, list_frameworks, parse_regulation_text
from .providers import FakeProvider, OpenAICompatibleLLM, ProviderError
from .remediator import (accept_plan, approve_plan, draft_plan,
                         plan_progress, update_action)
from .reporter import UnapprovedPlanError, render_report
from .scenarios import AS_OF, list_scenarios, scenario_evidence, get_scenario
from .store import (append_audit, list_assessments, load_assessment,
                    save_assessment)


def _build_provider(config: Config):
    if config.provider == "fake":
        return FakeProvider(control_keywords=control_keywords())
    if config.provider == "openai":
        return OpenAICompatibleLLM(config.openai_base_url,
                                   config.openai_api_key,
                                   config.openai_model)
    raise ValueError(f"unknown provider {config.provider!r}")


def _config_from_args(args) -> Config:
    overrides = {}
    if getattr(args, "data_dir", None):
        overrides["data_dir"] = args.data_dir
    return Config.from_env(**overrides)


def _print_summary(assessment: Assessment) -> None:
    print(f"Assessment {assessment.id}: {assessment.company}")
    print(f"  regulation: {assessment.regulation_name}")
    print(f"  as of: {assessment.as_of}  status: {assessment.status}")
    print(f"  coverage: {assessment.coverage_pct}% "
          f"({assessment.covered} covered, {assessment.partial} partial, "
          f"{assessment.uncovered} uncovered of "
          f"{assessment.total_requirements})")
    print(f"  maturity: {assessment.maturity_score} / 5   "
          f"overall risk: {assessment.overall_risk.value}")
    counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for gap in assessment.gaps:
        counts[gap.risk.value] += 1
    print("  gaps by severity: " +
          ", ".join(f"{k} {v}" for k, v in counts.items()))
    print(f"  plan: {assessment.plan_status}"
          + (f" (approved by {assessment.approved_by})"
             if assessment.approved_by else ""))
    if assessment.degraded:
        print("  ⚠️  degraded: " +
              "; ".join(assessment.degradation_notes))


def _cmd_assess(args) -> int:
    config = _config_from_args(args)
    config.validate()
    if args.scenario:
        scenario = get_scenario(args.scenario)
        framework = get_framework(scenario["framework"])
        evidence = scenario_evidence(args.scenario)
        company = scenario["company"]
    elif args.framework:
        framework = get_framework(args.framework)
        evidence = []
        company = args.company or "Unnamed Company (fictional)"
        if args.evidence:
            with open(args.evidence, encoding="utf-8") as handle:
                from .evidence import evidence_store_from_dict
                evidence = evidence_store_from_dict(json.load(handle))
    elif args.text:
        framework = parse_regulation_text(
            args.text, args.regulation_id or "CUSTOM",
            args.regulation_name or "Custom regulation")
        evidence = []
        company = args.company or "Unnamed Company (fictional)"
    else:
        print("assess needs --scenario, --framework, or --text",
              file=sys.stderr)
        return 2
    as_of = args.as_of or AS_OF
    provider = _build_provider(config)
    try:
        assessment = run_assessment(company, framework, evidence,
                                    as_of, provider)
    except ProviderError as exc:  # pragma: no cover - defensive
        print(f"provider failed: {exc}", file=sys.stderr)
        return 1
    save_assessment(config, assessment)
    append_audit(config, assessment.id, "assessed",
                 f"{framework.id} as of {as_of}; "
                 f"coverage {assessment.coverage_pct}%")
    _print_summary(assessment)
    return 0


def _load_or_fail(config: Config, assessment_id: str) -> Assessment | None:
    try:
        return load_assessment(config, assessment_id)
    except FileNotFoundError:
        print(f"no assessment {assessment_id!r} under "
              f"{config.assessments_dir}", file=sys.stderr)
        return None


def _cmd_show(args) -> int:
    config = _config_from_args(args)
    assessment = _load_or_fail(config, args.assessment_id)
    if assessment is None:
        return 1
    if args.json:
        print(json.dumps(assessment.to_dict(), indent=2, sort_keys=True))
        return 0
    _print_summary(assessment)
    for gap in assessment.gaps:
        print(f"  GAP {gap.requirement_id} [{gap.risk.value}] "
              f"{gap.status.value}: {gap.detail}")
    return 0


def _cmd_approve_plan(args) -> int:
    config = _config_from_args(args)
    assessment = _load_or_fail(config, args.assessment_id)
    if assessment is None:
        return 1
    try:
        approve_plan(assessment, args.by)
    except ValueError as exc:
        print(f"cannot approve plan: {exc}", file=sys.stderr)
        return 1
    save_assessment(config, assessment)
    append_audit(config, assessment.id, "plan-approved",
                 f"approved by {args.by}")
    print(f"Plan for assessment {assessment.id} approved by {args.by}.")
    return 0


def _cmd_remediate(args) -> int:
    config = _config_from_args(args)
    assessment = _load_or_fail(config, args.assessment_id)
    if assessment is None:
        return 1
    framework = get_framework(assessment.regulation_id)
    if args.draft:
        draft_plan(assessment, framework)
        save_assessment(config, assessment)
        append_audit(config, assessment.id, "plan-drafted",
                     f"{len(assessment.plan)} actions")
        print(f"Draft plan created: {len(assessment.plan)} actions "
              f"(status: draft — approval required).")
        for action in assessment.plan:
            print(f"  {action.id} [{action.priority}] {action.title} — "
                  f"{action.owner_role}, due {action.due_date}")
        return 0
    if args.accept:
        try:
            accept_plan(assessment)
        except ValueError as exc:
            print(f"cannot accept plan: {exc}", file=sys.stderr)
            return 1
        save_assessment(config, assessment)
        append_audit(config, assessment.id, "plan-accepted")
        print(f"Plan for assessment {assessment.id} accepted.")
        return 0
    if args.action and args.status:
        try:
            action = update_action(assessment, args.action, args.status)
        except ValueError as exc:
            print(f"cannot update action: {exc}", file=sys.stderr)
            return 1
        save_assessment(config, assessment)
        append_audit(config, assessment.id, "action-updated",
                     f"{action.id} -> {action.status}")
        progress = plan_progress(assessment)
        print(f"{action.id} -> {action.status} "
              f"({progress['done']}/{progress['total']} done).")
        return 0
    print("remediate needs --draft, --accept, or --action + --status",
          file=sys.stderr)
    return 2


def _cmd_report(args) -> int:
    config = _config_from_args(args)
    assessment = _load_or_fail(config, args.assessment_id)
    if assessment is None:
        return 1
    framework = get_framework(assessment.regulation_id)
    try:
        text = render_report(assessment, framework, args.format,
                             allow_unapproved=args.allow_unapproved)
    except UnapprovedPlanError as exc:
        print(f"report refused: {exc}", file=sys.stderr)
        return 1
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        print(f"Report written to {args.out}")
    else:
        print(text)
    return 0


def _cmd_eval(_args) -> int:
    summary = run_eval()
    print(format_eval(summary))
    return 0 if summary["failed"] == 0 else 1


def _cmd_serve(args) -> int:
    config = _config_from_args(args)
    config.validate()
    print(f"ai-compliance-agent console on "
          f"http://{config.host}:{config.port} (Ctrl-C to stop)")
    serve(config)
    return 0


def _cmd_demo(_args) -> int:
    print("=== ai-compliance-agent demo: fictional compliance audit ===")
    print("All data is fictional — invented regulations, controls, "
          "companies, and evidence. Runs fully offline.")
    print()
    data_dir = tempfile.mkdtemp(prefix="ai-compliance-demo-")
    try:
        config = Config.from_env(data_dir=data_dir)
        provider = FakeProvider(control_keywords=control_keywords())
        for name in ("bluepeak-fdpa", "northgate-fdpa"):
            scenario = get_scenario(name)
            framework = get_framework(scenario["framework"])
            assessment = run_assessment(
                scenario["company"], framework,
                scenario_evidence(name), AS_OF, provider)
            save_assessment(config, assessment)
            _print_summary(assessment)
            print()
        # Show the approval gate in action on the bluepeak assessment
        # (the one with gaps — a zero-gap assessment has no plan).
        assessment = None
        for aid in list_assessments(config):
            candidate = load_assessment(config, aid)
            if candidate.gaps:
                assessment = candidate
                break
        assert assessment is not None
        framework = get_framework(assessment.regulation_id)
        draft_plan(assessment, framework)
        save_assessment(config, assessment)
        print(f"Draft remediation plan for {assessment.id}: "
              f"{len(assessment.plan)} actions, status "
              f"{assessment.plan_status}.")
        try:
            render_report(assessment, framework, "markdown")
        except UnapprovedPlanError as exc:
            print(f"Final report refused (expected): {exc}")
        approve_plan(assessment, "demo-user")
        save_assessment(config, assessment)
        print(f"Plan approved by demo-user; report now exports "
              f"({len(render_report(assessment, framework, 'markdown'))} "
              f"chars).")
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)
    print()
    print("Demo complete. Say the word and I'll push it to GitHub.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-compliance-agent",
        description="AI compliance copilot (fictional data, offline).")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("assess", help="run an assessment")
    p.add_argument("--scenario", choices=list_scenarios())
    p.add_argument("--framework",
                   choices=[f.id for f in list_frameworks()])
    p.add_argument("--text", help="regulation text to parse")
    p.add_argument("--regulation-id", default="CUSTOM")
    p.add_argument("--regulation-name", default="Custom regulation")
    p.add_argument("--company")
    p.add_argument("--evidence", help="JSON evidence store file")
    p.add_argument("--as-of", default=None)
    p.add_argument("--data-dir")
    p.set_defaults(func=_cmd_assess)

    p = sub.add_parser("show", help="show a stored assessment")
    p.add_argument("assessment_id")
    p.add_argument("--json", action="store_true")
    p.add_argument("--data-dir")
    p.set_defaults(func=_cmd_show)

    p = sub.add_parser("approve-plan",
                       help="approve a draft remediation plan")
    p.add_argument("assessment_id")
    p.add_argument("--by", required=True, help="approver name")
    p.add_argument("--data-dir")
    p.set_defaults(func=_cmd_approve_plan)

    p = sub.add_parser("remediate",
                       help="draft a plan, accept it, or update an action")
    p.add_argument("assessment_id")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--accept", action="store_true")
    p.add_argument("--action", help="remediation action id, e.g. REM-01")
    p.add_argument("--status",
                   choices=["open", "in_progress", "done", "blocked"])
    p.add_argument("--data-dir")
    p.set_defaults(func=_cmd_remediate)

    p = sub.add_parser("report", help="render the audit report")
    p.add_argument("assessment_id")
    p.add_argument("--format", choices=["markdown", "json"],
                   default="markdown")
    p.add_argument("--out", help="write report to this file")
    p.add_argument("--allow-unapproved", action="store_true",
                   help="export a draft-marked report (not final)")
    p.add_argument("--data-dir")
    p.set_defaults(func=_cmd_report)

    p = sub.add_parser("eval", help="run the golden eval harness")
    p.set_defaults(func=_cmd_eval)

    p = sub.add_parser("serve", help="start the HTTP API + console")
    p.add_argument("--data-dir")
    p.set_defaults(func=_cmd_serve)

    p = sub.add_parser("demo", help="offline end-to-end demo")
    p.set_defaults(func=_cmd_demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
