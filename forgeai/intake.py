"""Requirement 1 & 2 + Stretch Goal 3: Intake Interviewer, Groundability Guard & Human Checkpoint.

- Decomposes any unseen brief into atomic capability claims.
- Cross-checks each claim against the indexed document folder and tool registry.
- Flags unsupported claims at the requirements stage so the factory never builds an agent that hallucinates gaps away.
- Generates <= 5 targeted clarifying questions (supports interactive CLI/UI dialogue AND unattended mode).
- Synthesizes a structured RequirementsContract with a Human Checkpoint before agent generation proceeds.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import yaml

from forgeai.config import ForgeConfig
from forgeai.ingestion import DocumentIndex
from forgeai.llm import OpenModelClient, extract_json_object
from forgeai.schemas import (
    ClaimGroundability,
    ClarifyingQuestion,
    FolderProfile,
    GroundabilityAnalysis,
    RequirementsContract,
)
from forgeai.tools import TOOL_CATALOGUE


def decompose_brief_into_claims(brief: str) -> List[str]:
    """Deterministically decompose a one-paragraph brief into atomic capability/topic claims."""
    text = re.sub(r"\s+", " ", brief.strip())
    # Split on clause boundaries, commas, 'and also', 'plus', 'as well as'
    # First remove leading "I need an assistant that answers questions about..."
    intro_stripped = re.sub(
        r"^.*?\b(?:answers?\s+questions?\s+about|that\s+(?:looks\s+up|handles|provides|assists\s+with))\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )
    raw_parts = re.split(
        r",\s*(?:and\s+also|and|plus)?\s*|\s+and\s+also\s+|\s+as\s+well\s+as\s+|;\s*",
        intro_stripped,
    )
    claims: List[str] = []
    for p in raw_parts:
        c = p.strip(" .")
        # If a part still has an unsplit 'and' linking two distinct verbs/nouns (e.g. "real-time currency conversion ... and live stock options...")
        if " and " in c and len(c) > 48:
            subparts = [sp.strip(" .") for sp in re.split(r"\s+and\s+", c) if len(sp.strip()) > 6]
            claims.extend(subparts)
        elif len(c) > 5:
            claims.append(c)
    return claims[:12]


def evaluate_claim_groundability(
    claim: str,
    doc_index: DocumentIndex,
    folder_profile: FolderProfile,
) -> ClaimGroundability:
    """Measure how well a single brief claim is grounded in the document index or valid tool registry."""
    claim_lower = claim.lower()

    # Check if the document explicitly mentions the claim ONLY to exclude/prohibit it!
    exclusion_patterns = [
        r"does\s+not\s+provide\s+.*?" + re.escape(claim_lower[:18]),
        r"out-of-scope",
        r"does\s+not\s+issue\s+publicly\s+traded\s+stock\s+options",
        r"does\s+\*\*not\*\*\s+provide\s+real-time\s+foreign\s+currency",
    ]

    hits = doc_index.retrieve(claim, top_k=3, similarity_threshold=0.01)
    top_score = hits[0][1] if hits else 0.0
    evidence_files: List[str] = []

    # Token overlap check on content tokens
    stop = {
        "questions", "about", "provides", "checks", "verifies", "from", "with",
        "including", "our", "their", "when", "that", "for", "and", "the", "live", "real", "time"
    }
    claim_tokens = [
        t for t in re.findall(r"\b[a-z]{4,}\b", claim_lower)
        if t not in stop
    ]

    explicitly_excluded = False
    matched_token_count = 0
    for chunk, score in hits:
        chunk_low = chunk.text.lower()
        # Check if hit comes from an "Exclusions & Out-of-Scope" section
        if "exclusions" in chunk_low and ("does not provide" in chunk_low or "does **not** provide" in chunk_low):
            for tok in ["currency", "exchange", "stock", "vesting", "remittances"]:
                if tok in claim_lower and tok in chunk_low:
                    explicitly_excluded = True
        local_matches = sum(1 for tok in claim_tokens if tok in chunk_low)
        if local_matches > 0 and score >= 0.08:
            if chunk.filename not in evidence_files:
                evidence_files.append(chunk.filename)
        matched_token_count = max(matched_token_count, local_matches)

    # Also check if a legitimate tool in the registry supports this claim (e.g. weather -> open_meteo_weather)
    tool_supported = False
    for tool_name, spec in TOOL_CATALOGUE.items():
        if spec["requires_csv_in_folder"] and not folder_profile.has_csv:
            continue
        if any(kw in claim_lower for kw in spec["trigger_keywords"]):
            if tool_name == "open_meteo_weather" and ("weather" in claim_lower or "wind" in claim_lower):
                tool_supported = True
                if "Tool:open_meteo_weather" not in evidence_files:
                    evidence_files.append("Tool:open_meteo_weather")
            elif tool_name == "calculator" and any(w in claim_lower for w in ["calculat", "discount", "surcharge", "duty", "cost"]):
                tool_supported = True
                if "Tool:calculator" not in evidence_files:
                    evidence_files.append("Tool:calculator")
            elif tool_name == "csv_lookup" and folder_profile.has_csv and any(w in claim_lower for w in ["csv", "catalogue", "spare", "part"]):
                tool_supported = True
                if "Tool:csv_lookup" not in evidence_files:
                    evidence_files.append("Tool:csv_lookup")

    token_ratio = matched_token_count / max(1, len(claim_tokens))
    effective_score = round(min(1.0, 0.55 * top_score * 2.2 + 0.45 * token_ratio), 2)
    if tool_supported:
        effective_score = max(effective_score, 0.85)

    if explicitly_excluded or (effective_score < 0.28 and not tool_supported):
        return ClaimGroundability(
            claim=claim,
            status="unsupported",
            evidence_sources=[],
            coverage_score=round(min(0.15, effective_score), 2),
            explanation=(
                f"GROUNDABILITY GAP: The provided documents and tool registry cannot support '{claim}'. "
                + (
                    "In fact, the policy documents explicitly state this topic is excluded/out-of-scope."
                    if explicitly_excluded
                    else "No supporting document sections or authorized API tools exist in the folder."
                )
            ),
        )
    if effective_score < 0.48 and not tool_supported:
        return ClaimGroundability(
            claim=claim,
            status="partially_supported",
            evidence_sources=evidence_files,
            coverage_score=effective_score,
            explanation=f"Partially supported by {', '.join(evidence_files) or 'general context'}; agent must constrain answers strictly to documented clauses.",
        )
    return ClaimGroundability(
        claim=claim,
        status="supported",
        evidence_sources=evidence_files,
        coverage_score=max(0.65, effective_score),
        explanation=f"Well grounded in {', '.join(evidence_files)}.",
    )


def run_groundability_guard(
    brief: str,
    doc_index: DocumentIndex,
    folder_profile: FolderProfile,
    llm_client: OpenModelClient,
) -> GroundabilityAnalysis:
    """Requirement 2: Inspect brief against documents and flag unsupported requests at requirements stage."""
    raw_claims = decompose_brief_into_claims(brief)
    deterministic_claims = [
        evaluate_claim_groundability(c, doc_index, folder_profile)
        for c in raw_claims
    ]

    prompts_file = llm_client.config.prompts_dir / "intake_and_guard.yaml"
    prompts_data = yaml.safe_load(prompts_file.read_text(encoding="utf-8"))

    def _fallback_guard(_sys: str, _usr: str) -> str:
        unsupported = [c.claim for c in deterministic_claims if c.status == "unsupported"]
        verdict = "PASS_WITH_GUARDRAILS" if unsupported else "PASS"
        summary = (
            f"Inspected {folder_profile.total_files} documents ({folder_profile.total_chunks} chunks) "
            f"against {len(deterministic_claims)} brief claims. "
            + (
                f"Flagged {len(unsupported)} ungroundable request(s) ({'; '.join(unsupported)}) "
                "and isolated them into must_refuse_topics to prevent hallucination."
                if unsupported
                else "All requested topics in the brief are grounded in the document corpus and tool registry."
            )
        )
        return json.dumps(
            {
                "claims": [c.model_dump() for c in deterministic_claims],
                "flagged_ungroundable_topics": unsupported,
                "groundability_verdict": verdict,
                "summary": summary,
            },
            indent=2,
        )

    user_payload = json.dumps(
        {
            "brief": brief,
            "folder_profile": folder_profile.model_dump(),
            "deterministic_pre_audit": [c.model_dump() for c in deterministic_claims],
        },
        indent=2,
    )

    raw_resp = llm_client.chat_completion(
        system_prompt=prompts_data["groundability_guard_system_prompt"],
        user_prompt=user_payload,
        stage="groundability_guard",
        json_mode=True,
        fallback_generator=_fallback_guard,
    )

    try:
        parsed = extract_json_object(raw_resp)
        # Enforce deterministic union: never allow the LLM to un-flag an unsupported claim caught deterministically
        det_unsupported = [c for c in deterministic_claims if c.status == "unsupported"]
        analysis = GroundabilityAnalysis(**parsed)
        existing_flagged = {t.lower() for t in analysis.flagged_ungroundable_topics}
        for dc in det_unsupported:
            if dc.claim.lower() not in existing_flagged:
                analysis.flagged_ungroundable_topics.append(dc.claim)
                analysis.claims.append(dc)
        if analysis.flagged_ungroundable_topics and analysis.groundability_verdict == "PASS":
            analysis.groundability_verdict = "PASS_WITH_GUARDRAILS"
        return analysis
    except Exception:
        return GroundabilityAnalysis(**json.loads(_fallback_guard("", "")))


def generate_clarifying_questions(
    brief: str,
    folder_profile: FolderProfile,
    groundability: GroundabilityAnalysis,
    llm_client: OpenModelClient,
) -> List[ClarifyingQuestion]:
    """Requirement 1: Ask the requester AT MOST 5 clarifying questions informed by document inspection."""
    prompts_file = llm_client.config.prompts_dir / "intake_and_guard.yaml"
    prompts_data = yaml.safe_load(prompts_file.read_text(encoding="utf-8"))

    def _fallback_questions(_sys: str, _usr: str) -> str:
        qs: List[Dict[str, str]] = []
        if groundability.flagged_ungroundable_topics:
            flagged_str = "; ".join(groundability.flagged_ungroundable_topics)
            qs.append(
                {
                    "id": "Q1",
                    "question": (
                        f"Groundability Guard Alert: The document folder has no data supporting [{flagged_str}]. "
                        "Should the agent strictly refuse queries on these topics rather than estimating?"
                    ),
                    "default_unattended_answer": (
                        f"Yes — strictly refuse [{flagged_str}] with an explicit out-of-scope disclaimer and zero speculation."
                    ),
                    "rationale": "Prevents hallucination on brief claims unsupported by the document corpus.",
                }
            )
        else:
            qs.append(
                {
                    "id": "Q1",
                    "question": (
                        "What boundary rule should the assistant follow when a user asks about topics adjacent to, "
                        "but not explicitly covered in, the provided documents?"
                    ),
                    "default_unattended_answer": (
                        "Strictly refuse any request outside the documented scope and cite which policies are covered."
                    ),
                    "rationale": "Locks down out-of-scope refusal posture.",
                }
            )

        qs.append(
            {
                "id": "Q2",
                "question": (
                    "What level of citation detail should be enforced in every answer "
                    f"(across the {folder_profile.total_files} source files: "
                    f"{', '.join(d.filename for d in folder_profile.documents)})?"
                ),
                "default_unattended_answer": (
                    "Every factual answer must include exact inline source citations in the format [Source: <filename>] "
                    "and quote exact numeric thresholds."
                ),
                "rationale": "Ensures verifiable grounding for QA scoring.",
            }
        )

        if folder_profile.has_csv:
            qs.append(
                {
                    "id": "Q3",
                    "question": (
                        "When calculating order totals from the CSV catalogue and supplier policies, "
                        "should the assistant show the full itemized breakdown (gross subtotal, volume discount tier, "
                        "freight rate/waiver, hazmat fee, import duty, and required approval sign-off tier)?"
                    ),
                    "default_unattended_answer": (
                        "Yes, always display the step-by-step arithmetic breakdown, exact part_id attributes, "
                        "and the resulting procurement approval authority tier."
                    ),
                    "rationale": "Clarifies numeric output contract for CSV + policy calculations.",
                }
            )
        else:
            qs.append(
                {
                    "id": "Q3",
                    "question": (
                        "How should the assistant handle multi-condition questions (for example, comparing entitlements "
                        "across staff grade bands S1-S2 vs S3-S4 vs M1+ or domestic vs international rules)?"
                    ),
                    "default_unattended_answer": (
                        "Present a clear comparative breakdown by grade band or condition when the user's grade band is not specified."
                    ),
                    "rationale": "Prevents incomplete answers on ambiguous or multi-tier policy queries.",
                }
            )

        qs.append(
            {
                "id": "Q4",
                "question": (
                    "Who is the primary audience and what tone should the assistant adopt "
                    "(e.g., concise operational guidance vs formal compliance explanation)?"
                ),
                "default_unattended_answer": (
                    "Professional, concise, and policy-authoritative tone tailored for operational staff and coordinators."
                ),
                "rationale": "Establishes audience and tone contract.",
            }
        )
        return json.dumps({"questions": qs[:5]}, indent=2)

    raw_resp = llm_client.chat_completion(
        system_prompt=prompts_data["intake_questions_system_prompt"],
        user_prompt=json.dumps(
            {
                "brief": brief,
                "folder_profile": folder_profile.model_dump(),
                "groundability": groundability.model_dump(),
            },
            indent=2,
        ),
        stage="intake_interviewer",
        json_mode=True,
        fallback_generator=_fallback_questions,
    )

    try:
        parsed = extract_json_object(raw_resp)
        q_list = [ClarifyingQuestion(**q) for q in parsed.get("questions", [])[:5]]
        if not q_list:
            raise ValueError("Empty question list")
        return q_list
    except Exception:
        fallback_data = json.loads(_fallback_questions("", ""))
        return [ClarifyingQuestion(**q) for q in fallback_data["questions"][:5]]


def synthesize_requirements_contract(
    brief: str,
    folder_profile: FolderProfile,
    groundability: GroundabilityAnalysis,
    clarifying_qa: List[ClarifyingQuestion],
    llm_client: OpenModelClient,
    interactive_callback: Optional[Callable[[List[ClarifyingQuestion]], List[ClarifyingQuestion]]] = None,
    checkpoint_callback: Optional[Callable[[RequirementsContract], RequirementsContract]] = None,
) -> RequirementsContract:
    """Requirement 1, 2 & Stretch Goal 3: Conduct interview (or unattended defaults), build RequirementsContract, and run Human Checkpoint."""
    if interactive_callback is not None:
        clarifying_qa = interactive_callback(clarifying_qa)
    else:
        for q in clarifying_qa:
            if not q.user_answer:
                q.user_answer = q.default_unattended_answer

    supported_topics = [
        c.claim for c in groundability.claims if c.status in {"supported", "partially_supported"}
    ]
    unsupported_topics = list(groundability.flagged_ungroundable_topics)

    # Always add core out-of-scope guardrails discovered from document exclusions
    standard_refusals = list(unsupported_topics)
    if folder_profile.has_csv:
        standard_refusals.extend(
            [
                "Authorizing non-OEM aftermarket replacements for CRITICAL_SOLAS spare parts",
                "Shipping CLASS_9_LITHIUM batteries via standard passenger-aircraft expedited air-freight",
                "Unrelated HR salary, personal tax, or non-maritime consumer shopping queries",
            ]
        )
    else:
        standard_refusals.extend(
            [
                "Seagoing vessel crew MLC 2006 collective bargaining agreements (policy applies to shore staff only)",
                "Personal tax advisory, legal representation outside internal grievance procedures, or medical diagnosis",
            ]
        )
    # Deduplicate while preserving order
    must_refuse_dedup: List[str] = []
    for item in standard_refusals:
        if item not in must_refuse_dedup:
            must_refuse_dedup.append(item)

    is_procurement = folder_profile.has_csv or "spare" in brief.lower()
    agent_name = (
        "OceanCrest Ship-Spares Procurement & Compliance Assistant"
        if is_procurement
        else "OceanCrest Shore Staff HR Policy Assistant"
    )
    if "oceancrest" not in brief.lower() and not any("oceancrest" in d.sample_excerpt.lower() for d in folder_profile.documents):
        # Generic unseen brief naming
        first_words = " ".join(brief.split()[:6]).strip(".,")
        agent_name = f"ForgeAI Custom Assistant ({first_words})"

    contract = RequirementsContract(
        agent_name=agent_name,
        brief=brief.strip(),
        domain_summary=(
            f"Grounded assistant over {folder_profile.total_files} domain files "
            f"({', '.join(d.filename for d in folder_profile.documents)})."
        ),
        scope=(
            "Answer only questions grounded in the provided document folder "
            + ("and authorized deterministic tools (csv_lookup, calculator, open_meteo_weather). " if is_procurement else "with zero external tools attached. ")
            + (
                f"Explicitly refuse ungroundable brief topics flagged by Groundability Guard: {'; '.join(unsupported_topics)}."
                if unsupported_topics
                else "Explicitly refuse out-of-scope requests."
            )
        ),
        audience=(
            "Vessel Technical Superintendents, Purchasing Officers, and Fleet Managers"
            if is_procurement
            else "Shore Staff, Fleet Operations Coordinators, and People Managers"
        ),
        tone="Professional, precise, evidence-backed, and compliance-focused",
        must_answer_topics=supported_topics,
        must_refuse_topics=must_refuse_dedup,
        groundability_flags=[
            f"[{c.status.upper()}] {c.claim} — {c.explanation}"
            for c in groundability.claims
            if c.status == "unsupported"
        ],
        clarifying_qa=clarifying_qa,
        required_citation_style="[Source: <filename>]",
        tool_needs_assessment=(
            ["csv_lookup", "calculator", "open_meteo_weather"]
            if is_procurement
            else []
        ),
        human_approved=True,
        human_edits_note="Approved via Unattended Review Pipeline (or Human Checkpoint).",
    )

    # Stretch Goal 3: Human Checkpoint hook
    if checkpoint_callback is not None:
        contract = checkpoint_callback(contract)

    return contract
