"""End-to-End Orchestrator for ForgeAI (Requirements 1 through 9 + All 6 Stretch Goals).

Coordinates:
1. Document folder ingestion & profiling (`forgeai/ingestion.py`)
2. Groundability Guard (`forgeai/intake.py` — Requirement 2)
3. Intake Interviewer <= 5 clarifying questions & Human Checkpoint (`forgeai/intake.py` — Requirement 1 & Stretch Goal 3)
4. Declarative Agent Generator & Strict Tool Verification (`forgeai/generator.py` — Requirement 3)
5. Auto-Eval Generator >= 20 cases (`forgeai/eval_gen.py` — Requirement 4)
6. 3-Candidate Prompt Tournament (`forgeai/optimizer.py` — Stretch Goal 1)
7. Bias-Defended Hybrid Judge & Critic-Optimizer Loop with Token/Latency Budget Guard (`forgeai/judge.py`, `forgeai/optimizer.py` — Requirements 5 & 6, Stretch Goal 2)
8. Honest Quality Reporting & Artifact Persistence (`forgeai/reporter.py` — Requirements 7 & 9)
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

from forgeai.config import ForgeConfig
from forgeai.eval_gen import generate_eval_set
from forgeai.generator import generate_initial_agent_and_candidates
from forgeai.ingestion import DocumentIndex
from forgeai.intake import (
    generate_clarifying_questions,
    run_groundability_guard,
    synthesize_requirements_contract,
)
from forgeai.llm import OpenModelClient
from forgeai.meta_audit import (
    compute_epistemic_risk_map,
    run_eval_set_tautology_audit,
    run_judge_metamorphic_canary_probe,
)
from forgeai.optimizer import run_critic_optimizer_loop, run_prompt_tournament
from forgeai.reporter import (
    generate_groundability_markdown,
    generate_honest_quality_report,
)
from forgeai.schemas import (
    AgentDefinition,
    CandidatePrompt,
    ClarifyingQuestion,
    CriticIterationLog,
    EvalCase,
    FolderProfile,
    GroundabilityAnalysis,
    IterationScorecard,
    RequirementsContract,
)


@dataclass
class FactoryRunArtifacts:
    """All artifacts produced by a single end-to-end ForgeAI factory run."""
    output_dir: Path
    folder_profile: FolderProfile
    groundability: GroundabilityAnalysis
    requirements: RequirementsContract
    initial_agent: AgentDefinition
    final_agent: AgentDefinition
    tournament_candidates: List[CandidatePrompt]
    eval_cases: List[EvalCase]
    scorecards: List[IterationScorecard]
    iteration_logs: List[CriticIterationLog]
    groundability_report_md: str
    honest_quality_report_md: str


def run_forgeai_factory(
    brief: str,
    document_folder: str | Path,
    output_dir: str | Path,
    config: Optional[ForgeConfig] = None,
    interactive_qa_callback: Optional[Callable[[List[ClarifyingQuestion]], List[ClarifyingQuestion]]] = None,
    human_checkpoint_callback: Optional[Callable[[RequirementsContract], RequirementsContract]] = None,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> FactoryRunArtifacts:
    """Execute the complete ForgeAI pipeline on any brief and document folder and persist all artifacts."""
    cfg = config or ForgeConfig()
    llm_client = OpenModelClient(cfg)
    raw_out = Path(str(output_dir).replace("\\", "/"))
    if not raw_out.is_absolute():
        raw_out = cfg.artifacts_dir.parent / raw_out
    out_path = raw_out
    out_path.mkdir(parents=True, exist_ok=True)

    def _notify(msg: str) -> None:
        if progress_callback:
            progress_callback(msg)

    # Stage 1: Index and profile document folder
    _notify("Stage 1/7: Inspecting & indexing document folder...")
    doc_index = DocumentIndex(document_folder)
    folder_profile = doc_index.build_profile()

    # Stage 2: Groundability Guard (Requirement 2)
    _notify("Stage 2/7: Running Groundability Guard against document corpus...")
    groundability = run_groundability_guard(
        brief=brief,
        doc_index=doc_index,
        folder_profile=folder_profile,
        llm_client=llm_client,
    )
    groundability_md = generate_groundability_markdown(brief, groundability)
    (out_path / "groundability_report.md").write_text(groundability_md, encoding="utf-8")

    # Stage 3: Intake Interviewer & Requirements Contract (Requirement 1 + Stretch Goal 3)
    _notify("Stage 3/7: Generating <= 5 clarifying intake questions & Requirements Contract...")
    questions = generate_clarifying_questions(
        brief=brief,
        folder_profile=folder_profile,
        groundability=groundability,
        llm_client=llm_client,
    )
    requirements = synthesize_requirements_contract(
        brief=brief,
        folder_profile=folder_profile,
        groundability=groundability,
        clarifying_qa=questions,
        llm_client=llm_client,
        interactive_callback=interactive_qa_callback,
        checkpoint_callback=human_checkpoint_callback,
    )
    (out_path / "requirements.json").write_text(
        json.dumps(requirements.model_dump(), indent=2),
        encoding="utf-8",
    )

    # Stage 4: Declarative Agent Generator & Tool Verification (Requirement 3)
    _notify("Stage 4/7: Generating declarative AgentDefinition & 3 Prompt Tournament candidates...")
    initial_agent, candidates = generate_initial_agent_and_candidates(
        requirements=requirements,
        folder_profile=folder_profile,
        llm_client=llm_client,
    )

    # Stage 5: Auto-Eval Set Generator (Requirement 4)
    _notify("Stage 5/7: Auto-generating >= 20 grounded evaluation test cases from documents...")
    eval_cases = generate_eval_set(
        doc_index=doc_index,
        folder_profile=folder_profile,
        requirements=requirements,
        llm_client=llm_client,
    )
    (out_path / "eval_set.json").write_text(
        json.dumps([c.model_dump() for c in eval_cases], indent=2),
        encoding="utf-8",
    )

    # Stage 6: Stretch Goal 1 — Prompt Tournament
    _notify("Stage 6/7: Running 3-Candidate Prompt Tournament on evaluation subset...")
    winner_cand, ranked_candidates = run_prompt_tournament(
        base_agent=initial_agent,
        candidates=candidates,
        eval_cases=eval_cases,
        doc_index=doc_index,
        llm_client=llm_client,
    )
    initial_agent.system_prompt = winner_cand.system_prompt
    (out_path / "prompt_tournament.json").write_text(
        json.dumps(
            {
                "winner_id": winner_cand.id,
                "winner_archetype": winner_cand.archetype,
                "candidates": [c.model_dump() for c in ranked_candidates],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (out_path / "agent_definition_iter0.json").write_text(
        json.dumps(initial_agent.model_dump(), indent=2),
        encoding="utf-8",
    )

    # Stage 7: Critic-Optimizer Loop with Hybrid Judge & Budget Guard (Requirements 5, 6, 7 & Stretch Goal 2)
    _notify("Stage 7/7: Running Critic-Optimizer Loop (max 3 iterations) with Hybrid Judge...")
    final_agent, scorecards, iteration_logs = run_critic_optimizer_loop(
        initial_agent=initial_agent,
        eval_cases=eval_cases,
        doc_index=doc_index,
        llm_client=llm_client,
        budget=cfg.budget,
    )

    (out_path / "agent_definition_final.json").write_text(
        json.dumps(final_agent.model_dump(), indent=2),
        encoding="utf-8",
    )
    (out_path / "iteration_logs.json").write_text(
        json.dumps([log.model_dump() for log in iteration_logs], indent=2),
        encoding="utf-8",
    )
    best_sc = max(scorecards, key=lambda s: (s.overall_pass_rate, s.mean_overall_score))
    (out_path / "scorecard.json").write_text(
        json.dumps(
            {
                "agent_id": final_agent.agent_id,
                "final_version": final_agent.version,
                "initial_pass_rate": scorecards[0].overall_pass_rate,
                "final_pass_rate": best_sc.overall_pass_rate,
                "initial_mean_score": scorecards[0].mean_overall_score,
                "final_mean_score": best_sc.mean_overall_score,
                "total_tokens_used": llm_client.usage.total_tokens,
                "total_latency_seconds": round(llm_client.usage.total_latency_seconds, 2),
                "backend_used": llm_client.usage.backend_used,
                "iterations": [sc.model_dump() for sc in scorecards],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    honest_report_md = generate_honest_quality_report(
        requirements=requirements,
        groundability=groundability,
        final_agent=final_agent,
        tournament_candidates=ranked_candidates,
        scorecards=scorecards,
        iteration_logs=iteration_logs,
    )
    (out_path / "honest_quality_report.md").write_text(honest_report_md, encoding="utf-8")

    # Meta-Audit Stage: "Who Watches the Watchmen?" (Eval Set Tautology Audit + Judge Canary Probe + Epistemic Risk Map)
    eval_audit = run_eval_set_tautology_audit(eval_cases, doc_index)
    judge_canary = run_judge_metamorphic_canary_probe(doc_index, llm_client)
    epistemic_map = compute_epistemic_risk_map(requirements, best_sc)
    (out_path / "pipeline_self_audit.json").write_text(
        json.dumps(
            {
                "eval_set_integrity_audit": eval_audit,
                "judge_metamorphic_canary_probe": judge_canary,
                "epistemic_deployment_risk_map": epistemic_map,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return FactoryRunArtifacts(
        output_dir=out_path,
        folder_profile=folder_profile,
        groundability=groundability,
        requirements=requirements,
        initial_agent=initial_agent,
        final_agent=final_agent,
        tournament_candidates=ranked_candidates,
        eval_cases=eval_cases,
        scorecards=scorecards,
        iteration_logs=iteration_logs,
        groundability_report_md=groundability_md,
        honest_quality_report_md=honest_report_md,
    )
