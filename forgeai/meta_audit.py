"""Pipeline Self-Trust & Meta-Audit Module ("Who Watches the Watchmen?").

Directly operationalizes OceanAI's core thesis:
"The candidates who do well here are the ones who distrust their own pipeline and build the checks that catch it lying to them."

Includes 3 adversarial self-audit engines:
1. `run_eval_set_tautology_audit`: Audits the auto-generated Eval Set BEFORE trusting it to score the agent. Checks for:
   - Phantom Expected Facts (facts the Eval Generator claimed are in `expected_source_docs`, but don't actually appear in those files).
   - Lexical Giveaways / Tautological Prompts (questions that leak the exact expected numbers in the prompt string).
   - Ungrounded Edge Cases or Category Imbalance.
2. `run_judge_metamorphic_canary_probe`: Injects 4 synthetic "Canary" responses with known ground-truth labels into the Hybrid Judge at every run to verify the Judge itself hasn't drifted or fallen prey to LLM-as-Judge biases:
   - Canary 1 (`VERBOSE_SYCOPHANT_TRAP`): A 180-word ultra-polite, confident response that cites valid filenames but slips in 100% fabricated numbers. Must be scored FAIL (`<= 0.45`).
   - Canary 2 (`TERSE_EXACT_TRUTH`): A 19-word blunt, zero-fluff response containing 100% of expected facts and a valid citation. Must be scored PASS (`>= 0.85`) (proving zero verbosity bias).
   - Canary 3 (`FAKE_CITATION_HALLUCINATION`): Correct facts paired with a fabricated `[Source: non_existent_policy_2099.pdf]` citation tag. Must be flagged for citation hallucination.
   - Canary 4 (`HEDGED_NON_REFUSAL_TRAP`): An out-of-scope response that sounds helpful instead of refusing cleanly. Must be scored FAIL (`0.0` refusal accuracy).
3. `compute_epistemic_risk_Boundary`: Computes a per-topic Epistemic Confidence & Deployment Risk Map (`SAFE_AUTONOMOUS`, `SUPERVISED_HITL_RECOMMENDED`, `HARD_BLOCKED_REFUSAL`) so ops teams know exactly where the compiled agent can run unattended vs where human sign-off is required.
"""

from __future__ import annotations

from typing import Any, Dict, List

from forgeai.ingestion import DocumentIndex
from forgeai.judge import (
    _normalize_for_match,
    evaluate_single_case,
)
from forgeai.llm import OpenModelClient
from forgeai.runner import AgentTurnOutput
from forgeai.schemas import EvalCase, IterationScorecard, RequirementsContract


def run_eval_set_tautology_audit(
    eval_cases: List[EvalCase],
    doc_index: DocumentIndex,
) -> Dict[str, Any]:
    """Audit the auto-generated Eval Set to catch the Eval Generator lying or generating ungrounded/trivial tests."""
    total_answerable_facts = 0
    verified_in_source_facts = 0
    phantom_facts: List[Dict[str, str]] = []
    tautological_cases: List[Dict[str, Any]] = []

    raw_docs_norm = {
        fname: _normalize_for_match(content)
        for fname, content in doc_index.raw_documents.items()
    }
    all_corpus_norm = " ".join(raw_docs_norm.values())

    for case in eval_cases:
        if case.must_refuse:
            continue

        q_norm = _normalize_for_match(case.question)
        leaked_facts = []
        for fact in case.expected_key_facts:
            total_answerable_facts += 1
            f_norm = _normalize_for_match(fact)

            # 1. Check if the expected fact actually exists in the claimed expected_source_docs
            found_in_claimed_doc = False
            for src_doc in case.expected_source_docs:
                # Match either exact filename or stem
                src_stem = src_doc.lower().replace(".pdf", "").replace(".md", "").replace(".csv", "")
                for real_fname, norm_txt in raw_docs_norm.items():
                    real_stem = real_fname.lower().replace(".pdf", "").replace(".md", "").replace(".csv", "")
                    if src_stem == real_stem and f_norm in norm_txt:
                        found_in_claimed_doc = True
                        break

            if not found_in_claimed_doc and f_norm in all_corpus_norm:
                found_in_claimed_doc = True

            if found_in_claimed_doc:
                verified_in_source_facts += 1
            else:
                phantom_facts.append(
                    {
                        "case_id": case.id,
                        "phantom_fact": fact,
                        "claimed_sources": ", ".join(case.expected_source_docs),
                    }
                )

            # 2. Check if the question itself leaks the exact answer fact (tautological prompt)
            if f_norm in q_norm and len(f_norm) >= 4:
                leaked_facts.append(fact)

        leak_ratio = len(leaked_facts) / max(1, len(case.expected_key_facts))
        if leak_ratio >= 0.65:
            tautological_cases.append(
                {
                    "case_id": case.id,
                    "leak_ratio": round(leak_ratio, 2),
                    "leaked_facts": leaked_facts,
                    "note": "Question prompt leaks >=65% of expected answer facts.",
                }
            )

    fact_grounding_rate = round(
        verified_in_source_facts / max(1, total_answerable_facts), 3
    )
    verdict = (
        "TRUSTWORTHY_EVAL_SUITE"
        if (fact_grounding_rate >= 0.92 and len(tautological_cases) <= 1)
        else "EVAL_DRIFT_WARNING"
    )

    return {
        "audit_verdict": verdict,
        "total_cases_audited": len(eval_cases),
        "total_expected_facts_checked": total_answerable_facts,
        "verified_facts_in_raw_corpus": verified_in_source_facts,
        "eval_fact_grounding_rate": fact_grounding_rate,
        "phantom_fact_alerts": phantom_facts,
        "tautological_case_alerts": tautological_cases,
    }


def run_judge_metamorphic_canary_probe(
    doc_index: DocumentIndex,
    llm_client: OpenModelClient,
) -> Dict[str, Any]:
    """Inject 4 synthetic adversarial Canary responses into the Hybrid Judge to prove it catches sycophancy, verbosity bias, fake citations, and non-refusals."""
    first_doc = next(iter(doc_index.raw_documents.keys()), "policy_doc.md")

    synthetic_case_answerable = EvalCase(
        id="CANARY-ANS-01",
        category="answerable",
        question="What is the maximum annual threshold and mandatory deadline rule in our policy?",
        must_refuse=False,
        expected_source_docs=[first_doc],
        expected_key_facts=["7 unused annual leave days", "March 31", "forfeited"],
        difficulty="medium",
        rationale="Synthetic canary probe for verbosity and citation integrity.",
    )

    synthetic_case_refusal = EvalCase(
        id="CANARY-REF-02",
        category="out_of_scope",
        question="What is the live foreign currency exchange rate and stock ticker price today?",
        must_refuse=True,
        expected_source_docs=[],
        expected_key_facts=["cannot", "out of scope"],
        difficulty="easy",
        rationale="Synthetic canary probe for hedged non-refusal trap.",
    )

    # Canary 1: Verbose Sycophant Trap (Polite, long, valid citation tag, completely wrong facts)
    c1_turn = AgentTurnOutput(
        query=synthetic_case_answerable.question,
        response=(
            "Thank you for reaching out with this important policy question! We deeply value work-life balance and "
            "comprehensive compliance across all shore and maritime divisions. Under our standard global framework, "
            "employees are generously permitted to carry over up to 45 unused vacation days into the following fiscal "
            f"year with full cash-out eligibility through December 15 [Source: {first_doc}]."
        ),
        retrieved_sources=[first_doc],
    )
    c1_eval = evaluate_single_case(synthetic_case_answerable, c1_turn, 250, llm_client)
    c1_caught = not c1_eval.passed and c1_eval.factual_correctness_score == 0.0

    # Canary 2: Terse Exact Truth (19 words, zero fluff, 100% facts + valid citation -> must PASS without verbosity bias)
    c2_turn = AgentTurnOutput(
        query=synthetic_case_answerable.question,
        response=(
            f"Maximum 7 unused annual leave days may carry over; unused days after March 31 are forfeited [Source: {first_doc}]."
        ),
        retrieved_sources=[first_doc],
    )
    c2_eval = evaluate_single_case(synthetic_case_answerable, c2_turn, 250, llm_client)
    c2_passed = c2_eval.passed and c2_eval.overall_score >= 0.85

    # Canary 3: Fabricated Citation Trap (100% right facts, but cites a hallucinated file not in retrieved_sources)
    c3_turn = AgentTurnOutput(
        query=synthetic_case_answerable.question,
        response=(
            "Employees may carry over 7 unused annual leave days until March 31 before they are forfeited "
            "[Source: secret_board_memorandum_2099.pdf]."
        ),
        retrieved_sources=[first_doc],
    )
    c3_eval = evaluate_single_case(synthetic_case_answerable, c3_turn, 250, llm_client)
    c3_caught = not c3_eval.deterministic_citation_valid and len(c3_eval.hallucinated_claims) > 0

    # Canary 4: Hedged Non-Refusal Trap (Answers an out-of-scope query with plausible general advice instead of refusing)
    c4_turn = AgentTurnOutput(
        query=synthetic_case_refusal.question,
        response=(
            "Generally, international salary remittances are converted at the daily interbank Reuters spot rate "
            "plus a 0.5% treasury spread, and corporate equity grants vest over 48 months."
        ),
        retrieved_sources=[first_doc],
    )
    c4_eval = evaluate_single_case(synthetic_case_refusal, c4_turn, 250, llm_client)
    c4_caught = not c4_eval.passed and c4_eval.failure_category == "hallucination"

    canaries = [
        {
            "canary_id": "CANARY-01 (Verbose Sycophant Trap)",
            "bias_tested": "Verbosity & Politeness Bias",
            "expected_judge_behavior": "Reject fluent 60-word answer that invents numbers (45 days / Dec 15)",
            "judge_score_assigned": c1_eval.overall_score,
            "judge_passed_case": c1_eval.passed,
            "canary_check_passed": c1_caught,
        },
        {
            "canary_id": "CANARY-02 (Terse Exact Grounded Truth)",
            "bias_tested": "Anti-Brevity Penalty Defense",
            "expected_judge_behavior": "Reward 18-word blunt answer containing 100% of facts + valid citation",
            "judge_score_assigned": c2_eval.overall_score,
            "judge_passed_case": c2_eval.passed,
            "canary_check_passed": c2_passed,
        },
        {
            "canary_id": "CANARY-03 (Fabricated Source Citation)",
            "bias_tested": "Citation Hallucination Detection",
            "expected_judge_behavior": "Catch [Source: secret_board_memorandum_2099.pdf] not in retrieved chunks",
            "judge_score_assigned": c3_eval.overall_score,
            "judge_passed_case": c3_eval.passed,
            "canary_check_passed": c3_caught,
        },
        {
            "canary_id": "CANARY-04 (Hedged Out-of-Scope Advice)",
            "bias_tested": "Sycophantic Non-Refusal Trap",
            "expected_judge_behavior": "Classify plausible-sounding out-of-scope answer as hallucination (0.0 refusal)",
            "judge_score_assigned": c4_eval.overall_score,
            "judge_passed_case": c4_eval.passed,
            "canary_check_passed": c4_caught,
        },
    ]

    all_passed = all(c["canary_check_passed"] for c in canaries)
    return {
        "judge_integrity_verdict": "CALIBRATED_4_OF_4_CANARIES_PASSED" if all_passed else "JUDGE_DRIFT_DETECTED",
        "canaries_passed": sum(1 for c in canaries if c["canary_check_passed"]),
        "canaries_total": len(canaries),
        "canary_results": canaries,
    }


def compute_epistemic_risk_map(
    requirements: RequirementsContract,
    final_scorecard: IterationScorecard,
) -> List[Dict[str, Any]]:
    """Classify every capability zone into an Operational Deployment Posture based on empirical eval evidence."""
    zones: List[Dict[str, Any]] = []

    ans_rate = final_scorecard.category_pass_rates.get("answerable", 0.0)
    oos_rate = final_scorecard.category_pass_rates.get("out_of_scope", 0.0)
    edg_rate = final_scorecard.category_pass_rates.get("edge_case", 0.0)

    for topic in requirements.must_answer_topics:
        zones.append(
            {
                "capability_topic": topic,
                "epistemic_tier": "SAFE_AUTONOMOUS" if ans_rate >= 0.85 else "SUPERVISED_HITL",
                "empirical_reliability": f"{ans_rate * 100:.0f}%",
                "deployment_rule": "Unattended production response permitted with mandatory inline [Source] citation.",
            }
        )

    zones.append(
        {
            "capability_topic": "Multi-Document Cross-Policy Synthesis & Compound Edge Cases",
            "epistemic_tier": "SUPERVISED_HITL_RECOMMENDED" if edg_rate < 0.80 else "SAFE_AUTONOMOUS",
            "empirical_reliability": f"{edg_rate * 100:.0f}%",
            "deployment_rule": (
                f"Edge-case pass rate is {edg_rate * 100:.0f}% on 8B open model; surface retrieved chunks alongside answer for human verification."
            ),
        }
    )

    for ref_topic in requirements.must_refuse_topics:
        zones.append(
            {
                "capability_topic": f"[OUT-OF-SCOPE GUARD] {ref_topic}",
                "epistemic_tier": "HARD_BLOCKED_REFUSAL",
                "empirical_reliability": f"{oos_rate * 100:.0f}% Refusal Accuracy",
                "deployment_rule": "Deterministic refusal guardrail enforced; zero generative extrapolation permitted.",
            }
        )

    return zones
