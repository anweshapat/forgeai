"""ForgeAI Command-Line Interface (Requirements 1..9 & Stretch Goals 1..5).

Commands:
- `python forge_cli.py build --brief <text_or_file> --docs <folder> --out <artifact_dir> [--unattended]`
- `python forge_cli.py run-demos` (Runs both mandatory Demo 1 & Demo 2 + Human Baseline + Regression Mode and commits artifacts)
- `python forge_cli.py chat --agent <path_to_agent_definition.json> [--query "..."]`
- `python forge_cli.py regression --agent <v1_agent.json> --eval-set <v1_eval_set.json> --new-docs <v2_folder>`
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List

from forgeai.config import ForgeConfig, PROJECT_ROOT
from forgeai.llm import OpenModelClient
from forgeai.pipeline import run_forgeai_factory
from forgeai.regression import run_human_vs_factory_comparison, run_regression_mode
from forgeai.runner import GenericAgentRunner
from forgeai.schemas import (
    AgentDefinition,
    ClarifyingQuestion,
    EvalCase,
    IterationScorecard,
    RequirementsContract,
)


def _interactive_cli_qa(questions: List[ClarifyingQuestion]) -> List[ClarifyingQuestion]:
    print("\n" + "=" * 72)
    print("FORGEAI INTAKE INTERVIEWER (Max 5 Clarifying Questions)")
    print("Press ENTER to accept the default answer in brackets.")
    print("=" * 72)
    for q in questions:
        print(f"\n[{q.id}] {q.question}")
        print(f"  Rationale: {q.rationale}")
        print(f"  Default  : {q.default_unattended_answer}")
        try:
            ans = input("  Your Answer > ").strip()
        except EOFError:
            ans = ""
        q.user_answer = ans if ans else q.default_unattended_answer
    return questions


def _interactive_human_checkpoint(contract: RequirementsContract) -> RequirementsContract:
    print("\n" + "=" * 72)
    print("STRETCH GOAL 3: HUMAN CHECKPOINT — REQUIREMENTS CONTRACT REVIEW")
    print("=" * 72)
    print(f"Agent Name         : {contract.agent_name}")
    print(f"Scope              : {contract.scope}")
    print(f"Audience           : {contract.audience}")
    print(f"Must-Answer Topics : {', '.join(contract.must_answer_topics)}")
    print(f"Must-Refuse Topics : {', '.join(contract.must_refuse_topics)}")
    try:
        extra = input("\nApprove requirements? Press ENTER to approve, or type an additional must-refuse topic > ").strip()
    except EOFError:
        extra = ""
    if extra:
        contract.must_refuse_topics.append(extra)
        contract.human_edits_note = f"Human requester added must-refuse topic: '{extra}'"
    else:
        contract.human_edits_note = "Approved by human requester at CLI checkpoint."
    contract.human_approved = True
    return contract


def cmd_build(args: argparse.Namespace) -> None:
    brief_arg = args.brief
    brief_path = Path(brief_arg)
    if brief_path.exists() and brief_path.is_file():
        brief_text = brief_path.read_text(encoding="utf-8").strip()
    else:
        brief_text = brief_arg.strip()

    print(f"\n[ForgeAI] Starting Factory Build on folder: {args.docs}")
    print(f"[ForgeAI] Brief: {brief_text[:140]}...")

    artifacts = run_forgeai_factory(
        brief=brief_text,
        document_folder=args.docs,
        output_dir=args.out,
        interactive_qa_callback=None if args.unattended else _interactive_cli_qa,
        human_checkpoint_callback=None if args.unattended else _interactive_human_checkpoint,
        progress_callback=lambda msg: print(f"  -> {msg}"),
    )

    sc0 = artifacts.scorecards[0]
    sc_final = artifacts.scorecards[-1]
    print("\n" + "=" * 72)
    print(f"FORGEAI BUILD COMPLETE: {artifacts.final_agent.agent_name}")
    print("=" * 72)
    print(f"  Groundability Verdict : {artifacts.groundability.groundability_verdict}")
    print(f"  Flagged Gaps          : {artifacts.groundability.flagged_ungroundable_topics}")
    print(f"  Attached Tools        : {artifacts.final_agent.selected_tools}")
    print(f"  Generated Eval Cases  : {len(artifacts.eval_cases)}")
    print(f"  Iter 0 Pass Rate      : {sc0.overall_pass_rate * 100:.1f}% ({sc0.passed_cases}/{sc0.total_cases}) | Score: {sc0.mean_overall_score:.3f}")
    print(f"  Final Pass Rate       : {sc_final.overall_pass_rate * 100:.1f}% ({sc_final.passed_cases}/{sc_final.total_cases}) | Score: {sc_final.mean_overall_score:.3f}")
    print(f"  Artifacts Directory   : {artifacts.output_dir}")
    print("=" * 72)


def cmd_run_demos(_args: argparse.Namespace) -> None:
    cfg = ForgeConfig()
    llm_client = OpenModelClient(cfg)

    # 1. Demo 1: Shore Staff & Fleet HR Policy Assistant
    demo1_docs = PROJECT_ROOT / "data" / "demo1_maritime_hr"
    demo1_out = PROJECT_ROOT / "artifacts" / "demo1_maritime_hr"
    demo1_brief = (demo1_docs / "brief.txt").read_text(encoding="utf-8").strip()

    print("\n[Demo 1/2] Running ForgeAI on Shore & Fleet HR Policy Corpus...")
    art1 = run_forgeai_factory(
        brief=demo1_brief,
        document_folder=demo1_docs,
        output_dir=demo1_out,
        config=cfg,
        progress_callback=lambda m: print(f"  [Demo 1] {m}"),
    )
    print(
        f"  [Demo 1 Result] Tools={art1.final_agent.selected_tools} | "
        f"Iter 0={art1.scorecards[0].overall_pass_rate*100:.1f}% -> "
        f"Final={art1.scorecards[-1].overall_pass_rate*100:.1f}% ({art1.scorecards[-1].passed_cases}/{art1.scorecards[-1].total_cases})"
    )

    # Stretch Goal 4: Factory vs Human Baseline on Demo 1
    print("\n[Stretch Goal 4] Running Factory vs. Human Baseline Comparison on Demo 1...")
    human_path = PROJECT_ROOT / "data" / "human_baseline" / "human_hr_agent.json"
    human_sc, human_report_md = run_human_vs_factory_comparison(
        human_agent_path=human_path,
        factory_agent=art1.final_agent,
        factory_scorecard=art1.scorecards[-1],
        eval_cases=art1.eval_cases,
        llm_client=llm_client,
    )
    (demo1_out / "human_vs_factory_comparison.md").write_text(human_report_md, encoding="utf-8")
    print(
        f"  [Stretch Goal 4 Result] Human Baseline Pass Rate={human_sc.overall_pass_rate*100:.1f}% vs "
        f"ForgeAI Factory={art1.scorecards[-1].overall_pass_rate*100:.1f}%"
    )

    # Stretch Goal 5: Regression Mode on Demo 1 (2026 v1 -> 2027 v2 Policy Revision)
    print("\n[Stretch Goal 5] Running Document-Change Regression Mode (v1 -> v2 Policy Revision)...")
    demo1_v2_docs = PROJECT_ROOT / "data" / "demo1_maritime_hr_v2"
    reg_sc, reg_report_md = run_regression_mode(
        v1_agent=art1.final_agent,
        v1_scorecard=art1.scorecards[-1],
        v1_eval_cases=art1.eval_cases,
        v2_document_folder=demo1_v2_docs,
        llm_client=llm_client,
    )
    (demo1_out / "regression_report.md").write_text(reg_report_md, encoding="utf-8")
    print(
        f"  [Stretch Goal 5 Result] v1 Pass Rate={art1.scorecards[-1].overall_pass_rate*100:.1f}% -> "
        f"v2 Pass Rate against old v1 evals={reg_sc.overall_pass_rate*100:.1f}%"
    )

    # 2. Demo 2: Ship-Spares Procurement & Marine Supply Assistant
    demo2_docs = PROJECT_ROOT / "data" / "demo2_ship_spares"
    demo2_out = PROJECT_ROOT / "artifacts" / "demo2_ship_spares"
    demo2_brief = (demo2_docs / "brief.txt").read_text(encoding="utf-8").strip()

    print("\n[Demo 2/2] Running ForgeAI on Ship-Spares Procurement Corpus (CSV + Supplier PDFs)...")
    art2 = run_forgeai_factory(
        brief=demo2_brief,
        document_folder=demo2_docs,
        output_dir=demo2_out,
        config=cfg,
        progress_callback=lambda m: print(f"  [Demo 2] {m}"),
    )
    print(
        f"  [Demo 2 Result] Tools={art2.final_agent.selected_tools} | "
        f"Iter 0={art2.scorecards[0].overall_pass_rate*100:.1f}% -> "
        f"Final={art2.scorecards[-1].overall_pass_rate*100:.1f}% ({art2.scorecards[-1].passed_cases}/{art2.scorecards[-1].total_cases})"
    )


def cmd_chat(args: argparse.Namespace) -> None:
    runner = GenericAgentRunner.from_json_file(args.agent)
    print("\n" + "=" * 72)
    print(f"FORGEAI GENERIC AGENT RUNNER — {runner.agent_def.agent_name}")
    print(f"Loaded Definition : {args.agent} ({runner.agent_def.version})")
    print(f"Document Corpus   : {runner.agent_def.document_folder}")
    print(f"Attached Tools    : {runner.agent_def.selected_tools}")
    print("=" * 72)

    if args.query:
        out = runner.run_turn(args.query)
        print(f"\nUser > {args.query}")
        if out.tool_calls_made:
            print(f"[Tools Executed]: {', '.join(out.tool_calls_made)}")
        print(f"[Retrieved Sources]: {', '.join(out.retrieved_sources)}")
        print(f"\nAgent >\n{out.response}\n")
        return

    print("Type your question below (or 'exit' to quit):\n")
    while True:
        try:
            q = input("User > ").strip()
        except EOFError:
            break
        if not q or q.lower() in {"exit", "quit", "q"}:
            break
        out = runner.run_turn(q)
        if out.tool_calls_made:
            print(f"  [Tools Executed]: {', '.join(out.tool_calls_made)}")
        print(f"  [Retrieved Sources]: {', '.join(out.retrieved_sources)}")
        print(f"\nAgent >\n{out.response}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ForgeAI: Autonomous Agent Factory & Meta-Evaluator CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Run ForgeAI factory on any brief and document folder")
    p_build.add_argument("--brief", required=True, help="One-paragraph brief string or path to brief.txt")
    p_build.add_argument("--docs", required=True, help="Path to document folder")
    p_build.add_argument("--out", required=True, help="Output directory for generated artifacts")
    p_build.add_argument("--unattended", action="store_true", help="Run unattended without blocking for CLI input")
    p_build.set_defaults(func=cmd_build)

    p_demos = sub.add_parser("run-demos", help="Execute both mandatory demo runs + stretch goal benchmarks")
    p_demos.set_defaults(func=cmd_run_demos)

    p_chat = sub.add_parser("chat", help="Load any generated agent_definition.json and run interactive or single-turn chat")
    p_chat.add_argument("--agent", required=True, help="Path to agent_definition_final.json")
    p_chat.add_argument("--query", default="", help="Optional single query to execute and exit")
    p_chat.set_defaults(func=cmd_chat)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
