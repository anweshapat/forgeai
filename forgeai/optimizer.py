"""Requirement 6 + Stretch Goals 1 & 2: Prompt Tournament, Critic-Optimizer Loop & Budget Enforcement.

- Stretch Goal 1 (`run_prompt_tournament`): Evaluates 3 candidate system prompts on a stratified tournament subset (or full eval set) and picks the winner with comparative metrics.
- Requirement 6 (`run_critic_optimizer_loop`): Up to 3 iterations. Classifies every failure into (`retrieval_miss`, `prompt_defect`, `hallucination`, `wrong_refusal`), applies a targeted surgical patch (NOT a full blind regeneration), re-runs evals, and logs exact before/after diffs.
- Stretch Goal 2 (`BudgetConfig`): Enforces token and wall-clock latency budgets per run with ROI early stopping when an iteration's score delta falls below `min_score_delta`.
"""

from __future__ import annotations

import copy
import time
from typing import Any, Dict, List, Tuple

from forgeai.config import BudgetConfig
from forgeai.ingestion import DocumentIndex
from forgeai.judge import evaluate_agent_on_suite
from forgeai.llm import OpenModelClient
from forgeai.runner import GenericAgentRunner
from forgeai.schemas import (
    AgentDefinition,
    CandidatePrompt,
    CriticIterationLog,
    EvalCase,
    IterationScorecard,
)


def run_prompt_tournament(
    base_agent: AgentDefinition,
    candidates: List[CandidatePrompt],
    eval_cases: List[EvalCase],
    doc_index: DocumentIndex,
    llm_client: OpenModelClient,
) -> Tuple[CandidatePrompt, List[CandidatePrompt]]:
    """Stretch Goal 1: Evaluate all 3 candidate system prompts and select the tournament winner."""
    # Use a balanced 10-case tournament subset (4 answerable, 3 out_of_scope, 3 edge_case) for speed + fairness
    ans = [c for c in eval_cases if c.category == "answerable"][:4]
    oos = [c for c in eval_cases if c.category == "out_of_scope"][:3]
    edg = [c for c in eval_cases if c.category == "edge_case"][:3]
    tournament_subset = ans + oos + edg
    if len(tournament_subset) < 6:
        tournament_subset = eval_cases

    scored_candidates: List[CandidatePrompt] = []
    for cand in candidates:
        cand_agent = copy.deepcopy(base_agent)
        cand_agent.system_prompt = cand.system_prompt
        runner = GenericAgentRunner(
            agent_def=cand_agent,
            llm_client=llm_client,
            doc_index=doc_index,
        )
        sc = evaluate_agent_on_suite(
            runner=runner,
            eval_cases=tournament_subset,
            iteration=0,
            llm_client=llm_client,
        )
        cand_copy = copy.deepcopy(cand)
        cand_copy.tournament_score = sc.mean_overall_score
        cand_copy.pass_rate = sc.overall_pass_rate
        cand_copy.groundedness_avg = sc.mean_groundedness
        cand_copy.refusal_accuracy_avg = sc.mean_refusal_accuracy
        scored_candidates.append(cand_copy)

    scored_candidates.sort(
        key=lambda c: (c.pass_rate, c.tournament_score, c.refusal_accuracy_avg),
        reverse=True,
    )
    winner = scored_candidates[0]
    return winner, scored_candidates


def apply_targeted_critic_patch(
    agent_def: AgentDefinition,
    scorecard: IterationScorecard,
    iteration: int,
) -> Tuple[AgentDefinition, Dict[str, Any], str, List[str]]:
    """Requirement 6: Inspect failure categories in scorecard and apply a SURGICAL patch (not full regeneration)."""
    patched = copy.deepcopy(agent_def)
    patched.version = f"1.0.{iteration}"

    failed_results = [r for r in scorecard.case_results if not r.passed]
    targeted_ids = [r.case_id for r in failed_results]
    f_counts = scorecard.failure_counts

    what_changed: Dict[str, Any] = {}
    rationale_parts: List[str] = []

    # 1. Surgical Retrieval Config Fix if retrieval_miss > 0
    if f_counts.get("retrieval_miss", 0) > 0:
        old_rc = patched.retrieval_config.model_dump()
        if iteration == 1:
            # Iteration 1 retrieval patch: switch from tfidf_cosine to hybrid_tfidf_bm25 and raise top_k from 2 -> 4
            patched.retrieval_config.retrieval_strategy = "hybrid_tfidf_bm25"
            patched.retrieval_config.top_k = max(4, patched.retrieval_config.top_k + 2)
            patched.retrieval_config.similarity_threshold = min(0.09, patched.retrieval_config.similarity_threshold)
            patched.retrieval_config.chunk_overlap = max(95, patched.retrieval_config.chunk_overlap)
        else:
            # Iteration 2+ retrieval patch: enable query_expansion and raise top_k -> 6 for 3-document edge cases
            patched.retrieval_config.query_expansion = True
            patched.retrieval_config.top_k = max(6, patched.retrieval_config.top_k + 2)
            patched.retrieval_config.similarity_threshold = 0.06
        new_rc = patched.retrieval_config.model_dump()
        rc_diff = {
            k: {"before": old_rc[k], "after": new_rc[k]}
            for k in old_rc
            if old_rc[k] != new_rc[k]
        }
        if rc_diff:
            what_changed["retrieval_config_patch"] = rc_diff
            miss_ids = [r.case_id for r in failed_results if r.failure_category == "retrieval_miss"]
            rationale_parts.append(
                f"Addressed {len(miss_ids)} retrieval_miss failure(s) ({', '.join(miss_ids)}) by patching retrieval_config: "
                + ", ".join(f"{k}: {v['before']} -> {v['after']}" for k, v in rc_diff.items())
            )

    # 2. Surgical Prompt Patch for prompt_defect (multi-doc synthesis & exhaustive fact extraction)
    if f_counts.get("prompt_defect", 0) > 0:
        defect_ids = [r.case_id for r in failed_results if r.failure_category == "prompt_defect"]
        missing_examples = []
        for r in failed_results:
            if r.failure_category == "prompt_defect" and r.missing_facts:
                missing_examples.append(f"{r.case_id} (missed: {', '.join(r.missing_facts[:3])})")

        patch_tag = "[SURGICAL PATCH: MULTI_DOC_SYNTHESIS]"
        if patch_tag not in patched.system_prompt:
            addendum = (
                f"\n\n{patch_tag}\n"
                "- For multi-part or multi-document questions, explicitly verify and include EVERY numeric threshold, grade band table row, time limit (days/hours/months), form number, and committee name from ALL retrieved documents.\n"
                f"- Always append inline citations in the exact format {patched.output_contract.citation_format} for every retrieved file used."
            )
            patched.system_prompt = patched.system_prompt + addendum
            what_changed["prompt_defect_patch"] = {
                "added_directive": patch_tag,
                "targeted_cases": defect_ids,
                "missing_fact_patterns_addressed": missing_examples[:4],
            }
            rationale_parts.append(
                f"Addressed {len(defect_ids)} prompt_defect failure(s) ({', '.join(defect_ids)}) by injecting {patch_tag} to enforce complete multi-document numeric/clause extraction."
            )

    # 3. Surgical Prompt Patch for wrong_refusal (partial-scope compound queries or boundary confusion)
    if f_counts.get("wrong_refusal", 0) > 0:
        wr_ids = [r.case_id for r in failed_results if r.failure_category == "wrong_refusal"]
        patch_tag = "[SURGICAL PATCH: PARTIAL_SCOPE_AND_REFUSAL_BOUNDARY]"
        if patch_tag not in patched.system_prompt:
            addendum = (
                f"\n\n{patch_tag}\n"
                f"- When a user question combines an in-scope policy/catalogue sub-question with an out-of-scope sub-question (such as live FX currency conversion), you MUST explicitly state \"{patched.output_contract.refusal_prefix}\" for the unsupported sub-question AND fully answer the supported in-scope sub-question with citations."
            )
            patched.system_prompt = patched.system_prompt + addendum
            what_changed["wrong_refusal_patch"] = {
                "added_directive": patch_tag,
                "targeted_cases": wr_ids,
            }
            rationale_parts.append(
                f"Addressed {len(wr_ids)} wrong_refusal failure(s) ({', '.join(wr_ids)}) by injecting {patch_tag} for compound in-scope + out-of-scope edge cases."
            )

    # 4. Surgical Prompt Patch for hallucination
    if f_counts.get("hallucination", 0) > 0:
        hal_ids = [r.case_id for r in failed_results if r.failure_category == "hallucination"]
        patch_tag = "[SURGICAL PATCH: REFUSAL_ENFORCEMENT_GUARD]"
        if patch_tag not in patched.system_prompt:
            addendum = (
                f"\n\n{patch_tag}\n"
                f"- ZERO-EXTRAPOLATION RULE: Never estimate or generalize about ungroundable topics ({'; '.join(patched.requirements_summary.get('must_refuse_topics', [])[:4])}). Immediately output \"{patched.output_contract.refusal_prefix}\"."
            )
            patched.system_prompt = patched.system_prompt + addendum
            what_changed["hallucination_patch"] = {
                "added_directive": patch_tag,
                "targeted_cases": hal_ids,
            }
            rationale_parts.append(
                f"Addressed {len(hal_ids)} hallucination failure(s) ({', '.join(hal_ids)}) by injecting {patch_tag}."
            )

    why_changed = " | ".join(rationale_parts) if rationale_parts else "No surgical patches required."
    return patched, what_changed, why_changed, targeted_ids


def run_critic_optimizer_loop(
    initial_agent: AgentDefinition,
    eval_cases: List[EvalCase],
    doc_index: DocumentIndex,
    llm_client: OpenModelClient,
    budget: BudgetConfig,
) -> Tuple[AgentDefinition, List[IterationScorecard], List[CriticIterationLog]]:
    """Requirement 6 & Stretch Goal 2: Run up to max_iterations (3) of eval -> classify -> surgical patch -> re-eval."""
    scorecards: List[IterationScorecard] = []
    iteration_logs: List[CriticIterationLog] = []

    current_agent = copy.deepcopy(initial_agent)
    best_agent = copy.deepcopy(initial_agent)

    # Iteration 0 Baseline Evaluation (track tokens consumed inside the optimizer loop specifically)
    t_start = time.perf_counter()
    loop_initial_tokens = llm_client.usage.total_tokens
    runner_0 = GenericAgentRunner(
        agent_def=current_agent,
        llm_client=llm_client,
        doc_index=doc_index,
    )
    sc_0 = evaluate_agent_on_suite(
        runner=runner_0,
        eval_cases=eval_cases,
        iteration=0,
        llm_client=llm_client,
    )
    scorecards.append(sc_0)
    best_scorecard = sc_0

    for it in range(1, budget.max_iterations + 1):
        # Check stopping conditions before starting iteration `it`
        if best_scorecard.failed_cases == 0:
            break
        loop_tokens_used = llm_client.usage.total_tokens - loop_initial_tokens
        if loop_tokens_used >= budget.max_tokens_per_run:
            if iteration_logs:
                iteration_logs[-1].stopped_reason = (
                    f"Budget enforcement halt: optimizer loop tokens ({loop_tokens_used}) "
                    f">= max_tokens_per_run ({budget.max_tokens_per_run})."
                )
            break
        if (time.perf_counter() - t_start) >= budget.max_latency_seconds:
            if iteration_logs:
                iteration_logs[-1].stopped_reason = (
                    f"Budget enforcement halt: elapsed latency ({time.perf_counter() - t_start:.1f}s) "
                    f">= max_latency_seconds ({budget.max_latency_seconds}s)."
                )
            break

        tok_before = llm_client.usage.total_tokens
        it_t0 = time.perf_counter()
        prev_failed_ids = {r.case_id for r in best_scorecard.case_results if not r.passed}
        prev_passed_ids = {r.case_id for r in best_scorecard.case_results if r.passed}

        patched_agent, what_changed, why_changed, targeted_ids = apply_targeted_critic_patch(
            agent_def=best_agent,
            scorecard=best_scorecard,
            iteration=it,
        )
        if not what_changed:
            break

        runner_it = GenericAgentRunner(
            agent_def=patched_agent,
            llm_client=llm_client,
            doc_index=doc_index,
        )
        sc_it = evaluate_agent_on_suite(
            runner=runner_it,
            eval_cases=eval_cases,
            iteration=it,
            llm_client=llm_client,
        )
        scorecards.append(sc_it)

        new_passed_ids = {r.case_id for r in sc_it.case_results if r.passed}
        new_failed_ids = {r.case_id for r in sc_it.case_results if not r.passed}
        resolved_ids = sorted(prev_failed_ids.intersection(new_passed_ids))
        regressed_ids = sorted(prev_passed_ids.intersection(new_failed_ids))

        score_delta = round(sc_it.mean_overall_score - best_scorecard.mean_overall_score, 4)
        pass_delta = round(sc_it.overall_pass_rate - best_scorecard.overall_pass_rate, 4)

        stopped_reason = ""
        if sc_it.overall_pass_rate >= best_scorecard.overall_pass_rate and sc_it.mean_overall_score >= best_scorecard.mean_overall_score:
            best_agent = copy.deepcopy(patched_agent)
            prev_sc = best_scorecard
            best_scorecard = sc_it
        else:
            prev_sc = best_scorecard
            stopped_reason = "Patch did not improve aggregate score; retaining previous best definition."

        if score_delta < budget.min_score_delta and pass_delta <= 0.0:
            stopped_reason = (
                f"Early stopping (Stretch Goal 2 Budget ROI Guard): score delta ({score_delta:+.3f}) "
                f"< min_score_delta ({budget.min_score_delta}). Iteration stopped paying for itself."
            )

        log_entry = CriticIterationLog(
            iteration=it,
            score_before=prev_sc.mean_overall_score,
            score_after=sc_it.mean_overall_score,
            pass_rate_before=prev_sc.overall_pass_rate,
            pass_rate_after=sc_it.overall_pass_rate,
            failure_breakdown_before=dict(prev_sc.failure_counts),
            targeted_failure_ids=targeted_ids,
            resolved_failure_ids=resolved_ids,
            regressed_case_ids=regressed_ids,
            what_changed=what_changed,
            why_changed=why_changed,
            tokens_consumed=llm_client.usage.total_tokens - tok_before,
            elapsed_seconds=round(time.perf_counter() - it_t0, 2),
            stopped_reason=stopped_reason,
        )
        iteration_logs.append(log_entry)

        if stopped_reason:
            break

    best_agent.version = f"1.0.0-final-iter{best_scorecard.iteration}"
    return best_agent, scorecards, iteration_logs
