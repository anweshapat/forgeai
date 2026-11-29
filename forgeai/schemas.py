"""Pydantic schemas and declarative contracts across all 9 ForgeAI stages."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class DocumentSummary(BaseModel):
    """Profile of an individual file inside the requester's document folder."""
    filename: str
    file_type: Literal["pdf", "csv", "markdown", "text"]
    word_count: int
    chunk_count: int
    headings: List[str] = Field(default_factory=list)
    csv_columns: List[str] = Field(default_factory=list)
    csv_row_count: int = 0
    key_terms: List[str] = Field(default_factory=list)
    sample_excerpt: str = ""


class FolderProfile(BaseModel):
    """Aggregated profile of the document folder."""
    folder_path: str
    total_files: int
    total_chunks: int
    has_csv: bool = False
    has_pdf_or_docs: bool = False
    documents: List[DocumentSummary] = Field(default_factory=list)


class ClaimGroundability(BaseModel):
    """Requirement 2: Per-claim groundability assessment."""
    claim: str
    status: Literal["supported", "partially_supported", "unsupported"]
    evidence_sources: List[str] = Field(default_factory=list)
    coverage_score: float = Field(ge=0.0, le=1.0)
    explanation: str


class GroundabilityAnalysis(BaseModel):
    """Requirement 2: Complete Groundability Guard output at the requirements stage."""
    claims: List[ClaimGroundability] = Field(default_factory=list)
    flagged_ungroundable_topics: List[str] = Field(default_factory=list)
    groundability_verdict: Literal["PASS", "PASS_WITH_GUARDRAILS", "CRITICAL_GAP"]
    summary: str


class ClarifyingQuestion(BaseModel):
    """Requirement 1: Clarifying question asked by the Intake Interviewer (<= 5)."""
    id: str
    question: str
    default_unattended_answer: str
    user_answer: str = ""
    rationale: str = ""


class RequirementsContract(BaseModel):
    """Requirement 1 & 2: Structured requirements document produced after intake + guard."""
    agent_name: str
    brief: str
    domain_summary: str
    scope: str
    audience: str
    tone: str
    must_answer_topics: List[str] = Field(default_factory=list)
    must_refuse_topics: List[str] = Field(default_factory=list)
    groundability_flags: List[str] = Field(default_factory=list)
    clarifying_qa: List[ClarifyingQuestion] = Field(default_factory=list)
    required_citation_style: str = "[Source: <filename>]"
    tool_needs_assessment: List[str] = Field(default_factory=list)
    human_approved: bool = True
    human_edits_note: str = ""


class RetrievalConfig(BaseModel):
    """Requirement 3: Declarative chunking and retrieval configuration."""
    chunk_size: int = 450
    chunk_overlap: int = 90
    top_k: int = 4
    similarity_threshold: float = 0.10
    retrieval_strategy: Literal["tfidf_cosine", "bm25", "hybrid_tfidf_bm25"] = "hybrid_tfidf_bm25"
    query_expansion: bool = False


class OutputContract(BaseModel):
    """Requirement 3: Declarative output contract enforced at runtime."""
    require_citations: bool = True
    citation_format: str = "[Source: <filename>]"
    refusal_prefix: str = "I cannot fulfill this request based on the provided documents."
    max_response_words: int = 260
    required_sections: List[str] = Field(
        default_factory=lambda: ["Direct Answer", "Supporting Evidence", "Sources"]
    )


class CandidatePrompt(BaseModel):
    """Stretch Goal 1: Candidate prompt entry in the Prompt Tournament."""
    id: str
    archetype: str
    system_prompt: str
    design_rationale: str
    tournament_score: float = 0.0
    pass_rate: float = 0.0
    groundedness_avg: float = 0.0
    refusal_accuracy_avg: float = 0.0


class AgentDefinition(BaseModel):
    """Requirement 3: Complete declarative agent definition loadable by the generic runner."""
    agent_id: str
    agent_name: str
    version: str = "1.0.0"
    created_by: str = "ForgeAI Autonomous Factory"
    document_folder: str
    system_prompt: str
    retrieval_config: RetrievalConfig
    selected_tools: List[str] = Field(default_factory=list)
    tool_selection_rationale: Dict[str, Any] = Field(default_factory=dict)
    output_contract: OutputContract
    requirements_summary: Dict[str, Any] = Field(default_factory=dict)


class EvalCase(BaseModel):
    """Requirement 4: Auto-generated evaluation case."""
    id: str
    category: Literal["answerable", "out_of_scope", "edge_case"]
    question: str
    must_refuse: bool = False
    expected_source_docs: List[str] = Field(default_factory=list)
    expected_key_facts: List[str] = Field(default_factory=list)
    expected_tool_calls: List[str] = Field(default_factory=list)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    rationale: str = ""


class CaseEvaluationResult(BaseModel):
    """Requirement 5: Detailed per-case evaluation output from the Hybrid Judge."""
    case_id: str
    category: Literal["answerable", "out_of_scope", "edge_case"]
    question: str
    must_refuse: bool
    agent_response: str
    retrieved_sources: List[str] = Field(default_factory=list)
    tool_calls_made: List[str] = Field(default_factory=list)
    # Deterministic sub-scores
    deterministic_fact_recall: float = 0.0
    deterministic_citation_valid: bool = False
    deterministic_refusal_detected: bool = False
    verbosity_penalty: float = 0.0
    # Final calibrated rubric scores
    groundedness_score: float = 0.0
    factual_correctness_score: float = 0.0
    refusal_accuracy_score: float = 0.0
    overall_score: float = 0.0
    passed: bool = False
    failure_category: Literal[
        "none", "retrieval_miss", "prompt_defect", "hallucination", "wrong_refusal"
    ] = "none"
    matched_facts: List[str] = Field(default_factory=list)
    missing_facts: List[str] = Field(default_factory=list)
    hallucinated_claims: List[str] = Field(default_factory=list)
    judge_reasoning: str = ""
    position_swap_consistent: bool = True


class IterationScorecard(BaseModel):
    """Requirement 6 & 7: Per-iteration aggregate scorecard and failure breakdown."""
    iteration: int
    overall_pass_rate: float
    mean_overall_score: float
    mean_groundedness: float
    mean_factual_correctness: float
    mean_refusal_accuracy: float
    category_pass_rates: Dict[str, float] = Field(default_factory=dict)
    failure_counts: Dict[str, int] = Field(default_factory=dict)
    total_cases: int
    passed_cases: int
    failed_cases: int
    tokens_used_cumulative: int = 0
    latency_seconds_cumulative: float = 0.0
    case_results: List[CaseEvaluationResult] = Field(default_factory=list)


class CriticIterationLog(BaseModel):
    """Requirement 6: Complete audit log of a single Critic-Optimizer iteration."""
    iteration: int
    score_before: float
    score_after: float
    pass_rate_before: float
    pass_rate_after: float
    failure_breakdown_before: Dict[str, int] = Field(default_factory=dict)
    targeted_failure_ids: List[str] = Field(default_factory=list)
    resolved_failure_ids: List[str] = Field(default_factory=list)
    regressed_case_ids: List[str] = Field(default_factory=list)
    what_changed: Dict[str, Any] = Field(default_factory=dict)
    why_changed: str = ""
    tokens_consumed: int = 0
    elapsed_seconds: float = 0.0
    stopped_reason: str = ""
