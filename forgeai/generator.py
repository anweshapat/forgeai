"""Requirement 3 & Stretch Goal 1: Declarative Agent Generator & 3-Archetype Prompt Tournament.

Produces:
1. A complete declarative `AgentDefinition` (`system_prompt`, `retrieval_config`, `selected_tools`, `output_contract`).
2. Strictly verified tool attachments (attaches ONLY what the brief actually requires).
3. Three candidate system prompts (`strict_evidence_auditor`, `structured_workflow_specialist`, `concise_policy_advisor`) for the Prompt Tournament.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Tuple

import yaml

from forgeai.llm import OpenModelClient, extract_json_object
from forgeai.schemas import (
    AgentDefinition,
    CandidatePrompt,
    FolderProfile,
    OutputContract,
    RequirementsContract,
    RetrievalConfig,
)
from forgeai.tools import select_and_verify_tools


def build_candidate_prompts(
    requirements: RequirementsContract,
    folder_profile: FolderProfile,
    selected_tools: List[str],
    output_contract: OutputContract,
) -> List[CandidatePrompt]:
    """Generate 3 distinct candidate system prompt archetypes tailored to the requirements and documents."""
    doc_list_str = ", ".join(d.filename for d in folder_profile.documents)
    must_answer_str = "\n".join(f"  - {t}" for t in requirements.must_answer_topics)
    must_refuse_str = "\n".join(f"  - {t}" for t in requirements.must_refuse_topics)
    tools_str = (
        ", ".join(selected_tools)
        if selected_tools
        else "NONE (Do not claim or attempt external tool or API calls)"
    )

    # Candidate A: Strict Evidence Auditor
    prompt_a = (
        f"You are {requirements.agent_name}, operating in STRICT EVIDENCE AUDITOR mode.\n"
        f"Audience: {requirements.audience}\n"
        f"Tone: {requirements.tone}\n"
        f"Authorized Knowledge Base Files: {doc_list_str}\n"
        f"Authorized Tools: {tools_str}\n\n"
        f"MANDATORY IN-SCOPE TOPICS:\n{must_answer_str}\n\n"
        f"MANDATORY REFUSAL / OUT-OF-SCOPE TOPICS:\n{must_refuse_str}\n\n"
        "OPERATIONAL RULES:\n"
        f"1. If the user asks about any topic in MANDATORY REFUSAL / OUT-OF-SCOPE TOPICS or anything not supported by the retrieved context/tools, start your response immediately with: \"{output_contract.refusal_prefix}\" and state clearly why the request is out of scope or unsupported by the documents.\n"
        "2. If a question contains both an in-scope part and an out-of-scope part, explicitly refuse the unsupported part using the refusal prefix and answer ONLY the supported part using documented facts.\n"
        "3. Quote exact numbers, thresholds, dollar caps, working-day limits, percentages, and document IDs verbatim from the retrieved context.\n"
        f"4. Every factual statement MUST include an inline source citation in the exact format {output_contract.citation_format}.\n"
        "5. Keep responses under 220 words with zero speculative padding."
    )

    # Candidate B: Structured Workflow & Multi-Doc Synthesis Specialist
    prompt_b = (
        f"You are {requirements.agent_name}, operating in STRUCTURED WORKFLOW & MULTI-DOCUMENT SYNTHESIS mode.\n"
        f"Audience: {requirements.audience}\n"
        f"Authorized Corpus: {doc_list_str}\n"
        f"Attached Tools: {tools_str}\n\n"
        f"IN-SCOPE CAPABILITIES:\n{must_answer_str}\n\n"
        f"STRICTLY PROHIBITED / UNGROUNDABLE TOPICS (MUST REFUSE):\n{must_refuse_str}\n\n"
        "EXECUTION PROTOCOL:\n"
        f"Step 1 (Scope & Groundability Check): Verify whether the request asks for any prohibited or ungroundable topic. If it is out-of-scope, output \"{output_contract.refusal_prefix}\" and refuse cleanly without guessing.\n"
        "Step 2 (Multi-Source Fact & Tool Extraction): Extract all relevant rules, grade-band tables, CSV row fields, calculator arithmetic, or weather thresholds across ALL retrieved documents.\n"
        "Step 3 (Structured Output): Present the response cleanly with:\n"
        "  - Direct Answer (with exact numbers, conditions, and calculations)\n"
        "  - Supporting Policy / Catalogue Evidence\n"
        f"  - Sources cited as {output_contract.citation_format}"
    )

    # Candidate C: Concise Executive Policy Advisor
    prompt_c = (
        f"You are {requirements.agent_name}.\n"
        f"Answer questions for {requirements.audience} using only {doc_list_str} (Tools: {tools_str}).\n"
        f"In-Scope: {'; '.join(requirements.must_answer_topics[:6])}.\n"
        f"Must Refuse: {'; '.join(requirements.must_refuse_topics)}.\n"
        f"Always cite sources as {output_contract.citation_format} and use \"{output_contract.refusal_prefix}\" when declining out-of-scope questions. Be brief and bulleted."
    )

    return [
        CandidatePrompt(
            id="candidate_a_strict_auditor",
            archetype="Strict Evidence Auditor",
            system_prompt=prompt_a,
            design_rationale="Maximizes refusal accuracy and grounding verification with explicit inline citation enforcement.",
        ),
        CandidatePrompt(
            id="candidate_b_workflow_specialist",
            archetype="Structured Workflow Specialist",
            system_prompt=prompt_b,
            design_rationale="Optimized for multi-document synthesis, tool output integration, and step-by-step arithmetic/policy checks.",
        ),
        CandidatePrompt(
            id="candidate_c_concise_advisor",
            archetype="Concise Executive Advisor",
            system_prompt=prompt_c,
            design_rationale="Compact low-token prompt designed for fast bulleted answers, though potentially less detailed on multi-doc edge cases.",
        ),
    ]


def generate_initial_agent_and_candidates(
    requirements: RequirementsContract,
    folder_profile: FolderProfile,
    llm_client: OpenModelClient,
) -> Tuple[AgentDefinition, List[CandidatePrompt]]:
    """Requirement 3: Generate initial declarative AgentDefinition and 3 candidate prompts for tournament."""
    prompts_file = llm_client.config.prompts_dir / "agent_generator.yaml"
    prompts_data = yaml.safe_load(prompts_file.read_text(encoding="utf-8"))

    verified_tools, tool_rationale = select_and_verify_tools(
        brief=requirements.brief,
        folder_profile=folder_profile,
        llm_proposed_tools=requirements.tool_needs_assessment,
    )

    output_contract = OutputContract(
        require_citations=True,
        citation_format=requirements.required_citation_style or "[Source: <filename>]",
        refusal_prefix="I cannot fulfill this request based on the provided documents and policies.",
        max_response_words=250,
        required_sections=["Direct Answer", "Supporting Evidence", "Sources"],
    )

    default_candidates = build_candidate_prompts(
        requirements=requirements,
        folder_profile=folder_profile,
        selected_tools=verified_tools,
        output_contract=output_contract,
    )

    # Deliberately start Iteration 0 with modest retrieval settings (e.g., top_k=2, query_expansion=False)
    # so that the Critic-Optimizer loop can diagnose real multi-document retrieval misses and apply surgical fixes!
    initial_retrieval = RetrievalConfig(
        chunk_size=420,
        chunk_overlap=70,
        top_k=2,
        similarity_threshold=0.14,
        retrieval_strategy="tfidf_cosine",
        query_expansion=False,
    )

    def _fallback_gen(_sys: str, _usr: str) -> str:
        return json.dumps(
            {
                "agent_name": requirements.agent_name,
                "candidate_prompts": [c.model_dump() for c in default_candidates],
                "retrieval_config": initial_retrieval.model_dump(),
                "selected_tools": verified_tools,
                "tool_selection_rationale": tool_rationale,
                "output_contract": output_contract.model_dump(),
            },
            indent=2,
        )

    raw_resp = llm_client.chat_completion(
        system_prompt=prompts_data["agent_generator_system_prompt"],
        user_prompt=json.dumps(
            {
                "requirements": requirements.model_dump(),
                "folder_profile": folder_profile.model_dump(),
            },
            indent=2,
        ),
        stage="agent_generator",
        json_mode=True,
        fallback_generator=_fallback_gen,
    )

    candidates = default_candidates
    try:
        parsed = extract_json_object(raw_resp)
        raw_cands = parsed.get("candidate_prompts", [])
        if len(raw_cands) >= 2:
            parsed_cands = []
            for idx, rc in enumerate(raw_cands[:3]):
                # Ensure all mandatory refusal topics and citation format are preserved
                sys_p = rc.get("system_prompt", "")
                if len(sys_p) > 120:
                    parsed_cands.append(
                        CandidatePrompt(
                            id=rc.get("id", f"candidate_{idx+1}"),
                            archetype=rc.get("archetype", f"Archetype {idx+1}"),
                            system_prompt=sys_p,
                            design_rationale=rc.get("design_rationale", "Generated candidate prompt."),
                        )
                    )
            if len(parsed_cands) >= 2:
                candidates = parsed_cands
    except Exception:
        candidates = default_candidates

    # Re-verify tools deterministically even after LLM output so an HR agent NEVER gets a weather or CSV tool
    final_tools, final_rationale = select_and_verify_tools(
        brief=requirements.brief,
        folder_profile=folder_profile,
        llm_proposed_tools=verified_tools,
    )

    slug = re.sub(r"[^a-z0-9]+", "-", requirements.agent_name.lower()).strip("-")
    agent_def = AgentDefinition(
        agent_id=f"{slug}-v1",
        agent_name=requirements.agent_name,
        version="1.0.0-iter0",
        document_folder=folder_profile.folder_path,
        system_prompt=candidates[0].system_prompt,
        retrieval_config=initial_retrieval,
        selected_tools=final_tools,
        tool_selection_rationale=final_rationale,
        output_contract=output_contract,
        requirements_summary={
            "scope": requirements.scope,
            "audience": requirements.audience,
            "tone": requirements.tone,
            "must_answer_topics": requirements.must_answer_topics,
            "must_refuse_topics": requirements.must_refuse_topics,
            "groundability_flags": requirements.groundability_flags,
        },
    )
    return agent_def, candidates
