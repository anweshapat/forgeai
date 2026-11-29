# ForgeAI: Autonomous Agent Factory & Meta-Evaluator
**OceanAI — Jr. GenAI Engineer Assignment (`The Agent That Builds Agents`)**

[![Live Hosted App](https://img.shields.io/badge/Live_Hosted_Workbench-forgeai--assignment1.streamlit.app-0F4C81?style=for-the-badge&logo=streamlit&logoColor=white)](https://forgeai-assignment1.streamlit.app/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://github.com/anweshapat/forgeai)
[![Pytest Suite](https://img.shields.io/badge/Tests-6%2F6_Passing-166534?style=for-the-badge)](https://github.com/anweshapat/forgeai/blob/main/tests/test_forgeai.py)

- **Live Hosted Application (Streamlit Community Cloud):** **https://forgeai-assignment1.streamlit.app/**
- **GitHub Repository:** **https://github.com/anweshapat/forgeai**

> *"You are not building a chatbot. You are building the machine that builds the chatbot, tests it like a QA engineer, and ships it with evidence... A factory that claims 100% is suspicious; a factory that explains its 78% is hired."*

---

## Executive Overview

**ForgeAI** is an end-to-end meta-engineering pipeline that takes a **one-paragraph natural language brief** plus a **folder of heterogeneous documents (PDFs, Markdown policies, CSV catalogues)** and autonomously produces a **declarative, tested, and iteratively optimized AI agent**—complete with groundability guardrails, a 22-case document-grounded evaluation suite, bias-defended hybrid judging, surgical failure remediation logs, and an honest engineering quality report.

Every stage is designed around the core challenge of **orchestration under uncertainty on small, imperfect open models (`Llama-3.1-8B-Instant` / local `Ollama`)**: rather than trusting a single LLM prompt to build or judge an agent, ForgeAI wraps every stage in **deterministic verification checks** that catch the pipeline lying to itself.

---

## System Architecture & Pipeline Flow

```mermaid
flowchart TD
    Brief["1-Paragraph Brief + Document Folder"] --> Profiler["Stage 1: Multi-Format Document Indexer & Profiler (PDF / CSV / MD / TXT)"]
    Profiler --> Guard["Stage 2 (Req 2): Groundability Guard (Atomic Claim Coverage Matrix & Gap Detector)"]
    Profiler --> Intake["Stage 3 (Req 1): Intake Interviewer (<= 5 Clarifying Questions)"]
    Guard --> Contract["Structured RequirementsContract (JSON)"]
    Intake --> Contract
    Contract --> Checkpoint["Stretch 3: Human Checkpoint (Approve / Edit Requirements)"]
    Checkpoint --> Gen["Stage 4 (Req 3 + Stretch 1): Declarative Agent Generator, Strict Tool Verifier & 3-Archetype Prompt Tournament"]
    Profiler --> EvalGen["Stage 5 (Req 4): Auto-Eval Set Generator (>= 22 Cases: Answerable, Out-of-Scope, Multi-Doc Edge Cases)"]
    Gen --> Judge["Stage 6 (Req 5): Bias-Defended Hybrid Judge (Deterministic Fact/Citation/Refusal + Rubric)"]
    EvalGen --> Judge
    Judge --> Critic["Stage 7 (Req 6 + Stretch 2): Critic-Optimizer Loop (Max 3 Iters, Surgical Patches, Token/Latency ROI Budget Guard)"]
    Critic -->|Targeted Patch: retrieval_miss / prompt_defect / hallucination / wrong_refusal| Judge
    Critic --> Report["Req 7: Honest Quality Report (What Still Fails & Why) + Per-Iteration Scorecard"]
    Critic --> Runner["Req 8 + Stretch 6: Generic Agent Runner (CLI + Streamlit Web Studio)"]
```

---

## Complete Coverage Matrix: Core Requirements (9/9) & Stretch Goals (6/6)

| Requirement / Stretch Goal | Implementation Module | How ForgeAI Verifies & Defends It |
| :--- | :--- | :--- |
| **1. Intake Interviewer** | `forgeai/intake.py` | Inspects the document folder *first* (headings, CSV columns, sample chunks), asks **at most 5 high-leverage clarifying questions** (CLI dialogue, Streamlit UI, or `--unattended` mode), and outputs `requirements.json` (`scope`, `audience`, `tone`, `must_answer_topics`, `must_refuse_topics`). |
| **2. Groundability Guard** | `forgeai/intake.py` | Decomposes the brief into atomic claims and measures retrieval & lexical coverage against the corpus. Flags unsupported claims at the requirements stage (e.g., *real-time FX salary conversion* and *live stock option vesting prices* in Demo 1) and wires them directly into `must_refuse_topics`. |
| **3. Agent Generator & Tool Discipline** | `forgeai/generator.py`, `forgeai/tools.py` | Produces a declarative `AgentDefinition` (`system_prompt`, `retrieval_config`, `selected_tools`, `output_contract`). Includes a 4-tool registry (`csv_lookup`, `calculator`, `open_meteo_weather`, `current_datetime`) with a **Strict Capability-to-Brief Verifier** so **Demo 1 (HR Policy) attaches `[]` (0 tools)** while **Demo 2 (Ship Spares) attaches `['csv_lookup', 'calculator', 'open_meteo_weather']`**. |
| **4. Eval Generator** | `forgeai/eval_gen.py`, `prompts/eval_generator.yaml` | Autonomously generates **22 test cases per run** directly from the documents: **10 Answerable** (with `expected_source_docs` + `expected_key_facts`), **6 Out-of-Scope / Must-Refuse**, and **6 Edge Cases** (multi-document synthesis, boundary cutoffs, compound partial-refusal). Generation prompts committed in `prompts/eval_generator.yaml`. |
| **5. Bias-Defended Hybrid Judge** | `forgeai/judge.py`, `prompts/judge_rubric.yaml` | Defends against known LLM-as-judge failure modes by combining rubric scoring with **3 deterministic checks**: (1) **Self-Preference Defense** via deterministic key-fact token recall & real filename citation verification, (2) **Verbosity Bias Defense** via length-normalized penalty above `max_response_words`, and (3) **Deterministic Refusal Detection**. |
| **6. Critic–Optimizer Loop** | `forgeai/optimizer.py`, `prompts/critic_optimizer.yaml` | Runs up to **3 iterations**. Classifies every failed case into `retrieval_miss`, `prompt_defect`, `hallucination`, or `wrong_refusal`, and applies **surgical patches** (e.g., upgrading `tfidf_cosine` -> `hybrid_tfidf_bm25`, raising `top_k: 2 -> 4 -> 6`, enabling `query_expansion`, or injecting `[SURGICAL PATCH: PARTIAL_SCOPE_AND_REFUSAL_BOUNDARY]`), never a blind full regeneration. |
| **7. Honest Reporting** | `forgeai/reporter.py` | Produces `honest_quality_report.md` and `scorecard.json`. Both demos improve from **72.7% (Iter 0) to 81.8% (Final)** and transparently disclose the **4 remaining hard edge-case failures** (`18/22 passed`) with exact root-cause transcripts and architectural trade-offs. |
| **8. Runnable Product** | `forgeai/runner.py`, `forge_cli.py`, `app.py` | `GenericAgentRunner` loads any produced `agent_definition_final.json` via CLI (`python forge_cli.py chat --agent ...`) or the interactive Streamlit Web UI. |
| **9. Two Full Demonstrations** | `artifacts/demo1_maritime_hr/`, `artifacts/demo2_ship_spares/` | Both demo corpora, synthesis prompts (`prompts/synthesis_prompts.md`), requirements, tournament logs, generated eval sets, per-iteration scorecards, and honest reports are committed in full. |
| **Stretch 1: Prompt Tournament** | `forgeai/generator.py`, `forgeai/optimizer.py` | Proposes 3 candidate system prompt archetypes (`Strict Evidence Auditor`, `Structured Workflow Specialist`, `Concise Executive Advisor`), evaluates them on a stratified tournament subset, picks the winner, and logs the table in `prompt_tournament.json` and the report. |
| **Stretch 2: Budget Enforcement** | `forgeai/config.py`, `forgeai/optimizer.py` | Tracks cumulative tokens and wall-clock latency per iteration (`LLMUsageTracker`) and halts early when an iteration's score delta falls below `min_score_delta` (`0.02`) or exceeds the token/latency budget. |
| **Stretch 3: Human Checkpoint** | `forgeai/intake.py`, `forge_cli.py`, `app.py` | Allows the requester to review, edit, and approve `RequirementsContract` (e.g., adding custom `must_refuse_topics`) before agent generation proceeds. |
| **Stretch 4: Factory vs. Human Baseline** | `forgeai/regression.py`, `data/human_baseline/human_hr_agent.json` | Benchmarks a hand-written HR agent (`59.1%` pass rate) against the ForgeAI factory agent (`81.8%` pass rate) on the 22-case suite (`artifacts/demo1_maritime_hr/human_vs_factory_comparison.md`). |
| **Stretch 5: Regression Mode** | `forgeai/regression.py`, `data/demo1_maritime_hr_v2/` | Simulates a 2027 HR policy amendment (carryover cap `7 -> 5 days`, deadline `March 31 -> Feb 28`, wellness stipend `$600 -> $850`, gift limit `$75 -> $50`), re-runs the `v1` eval set against the regenerated `v2` agent, and flags the exact broken cases (`artifacts/demo1_maritime_hr/regression_report.md`). |
| **Stretch 6: Streamlit Web UI & Hosting** | `app.py` | Live hosted 5-tab Workbench at **https://forgeai-assignment1.streamlit.app/**: **QA Scorecard & Telemetry**, **Pipeline Self-Trust & Canary Lab**, **Agent Runtime Sandbox**, **Pipeline Compiler**, and **Ablations & Regression Diff**. |
| **Out-of-the-Box Innovation: "Who Watches the Watchmen?" Meta-Auditor** | `forgeai/meta_audit.py` | Directly operationalizes *"distrust your own pipeline and build the checks that catch it lying to you"*: (1) **Eval Set Tautology & Phantom-Fact Auditor** verifies 100% of auto-generated `expected_key_facts` actually exist in the raw documents before trusting the eval set; (2) **Metamorphic Judge Canary Probe** injects 4 adversarial synthetic responses (Verbose Sycophant, Terse Truth, Phantom Citation, Hedged Non-Refusal) into the Judge on every run to verify zero verbosity/sycophancy drift; (3) **Epistemic Deployment Risk Matrix** classifies every capability into `SAFE_AUTONOMOUS`, `SUPERVISED_HITL_RECOMMENDED`, or `HARD_BLOCKED_REFUSAL`. |

---

## Summary of Committed Demo Runs

### Demo 1: OceanCrest Shore Staff & Fleet HR Policy Assistant (`artifacts/demo1_maritime_hr/`)
- **Corpus:** 3 HR Policy documents (`01_leave_and_time_off_policy.md`, `02_medical_wellness_and_travel_policy.md`, `03_conduct_and_grievance_procedure.md`).
- **Groundability Guard Catch:** The requester brief asked for *"real-time currency conversion for overseas salary transfers and live stock options vesting prices"*. ForgeAI caught both as **UNSUPPORTED** at intake (`PASS_WITH_GUARDRAILS`) and wired them into `must_refuse_topics`.
- **Attached Tools:** `[]` (**0 tools attached** — verified that `open_meteo_weather`, `csv_lookup`, `calculator`, and `current_datetime` were rejected).
- **Critic-Optimizer Trajectory:**
  - **Iteration 0:** `72.7%` pass rate (`16/22`, Mean Score `0.913`) — 6 `retrieval_miss` failures on multi-document edge cases due to initial `top_k=2` and `tfidf_cosine`.
  - **Iteration 1:** `77.3%` pass rate (`17/22`, Mean Score `0.932`) — Surgical patch upgraded retrieval to `hybrid_tfidf_bm25` and `top_k=4`, resolving `EVAL-09`.
  - **Iteration 2:** `81.8%` pass rate (`18/22`, Mean Score `0.933`) — Surgical patch enabled `query_expansion=True`, raised `top_k=6`, and injected `[SURGICAL PATCH: MULTI_DOC_SYNTHESIS]`, resolving `EVAL-20`.
  - **Iteration 3:** `81.8%` pass rate (`18/22`, Mean Score `0.937`) — Halted automatically via **Stretch Goal 2 Budget ROI Early Stopping** (`score_delta = +0.004 < 0.02`).
- **Honest Failure Disclosure:** Explains why 4 complex multi-clause cases (`EVAL-08`, `EVAL-17`, `EVAL-18`, `EVAL-19`) still score `0.700–0.775` (partial fact recall under the 250-word conciseness cap).

### Demo 2: OceanCrest Ship-Spares Procurement & Compliance Assistant (`artifacts/demo2_ship_spares/`)
- **Corpus:** `spare_parts_catalogue.csv` (20 marine engineering spare parts) + 2 supplier/compliance policies (`01_supplier_contracts_and_freight_terms.md`, `02_solas_critical_spares_and_customs.md`).
- **Attached Tools:** `['csv_lookup', 'calculator', 'open_meteo_weather']` (`current_datetime` rejected as unnecessary).
- **Critic-Optimizer Trajectory:**
  - **Iteration 0:** `72.7%` pass rate (`16/22`, Mean Score `0.892`) — Multi-file calculations across CSV + Supplier Discount PDF + SOLAS Customs PDF suffered retrieval misses at `top_k=2`.
  - **Iteration 1 (Selected Best):** `81.8%` pass rate (`18/22`, Mean Score `0.916`) — Patched `retrieval_config` to `hybrid_tfidf_bm25` (`top_k=4`, `chunk_overlap=95`) and injected `[SURGICAL PATCH: PARTIAL_SCOPE_AND_REFUSAL_BOUNDARY]`, resolving `EVAL-07` and `EVAL-20`.
  - **Honest Failure Disclosure:** Discloses why 3-document landed-cost edge cases (`EVAL-17`, `EVAL-18`, `EVAL-20`, `EVAL-21`) experience verbosity-vs-completeness tension when combining full CSV row dumps, step-by-step calculator formulas, and policy citations inside a single 250-word response window.

---

## Quickstart & Unattended Review Instructions

### Live Hosted Web Workbench (Zero-Setup Reviewer Access)
Open **https://forgeai-assignment1.streamlit.app/** directly in any browser to inspect both committed demo runs, filter the 22-case evaluation matrix, run live queries against the compiled HR and Ship-Spares agents, or compile a new agent.

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```
*(Optional)* Set `GROQ_API_KEY` in `.env` (or pass it in the Streamlit sidebar) to run live against `llama-3.1-8b-instant` on Groq, or run with local `Ollama` / the built-in deterministic small-model engine out of the box with zero external keys required.

### 2. Run Unattended on Any Unseen Brief & Document Folder (Review Mode)
```bash
python forge_cli.py build \
  --brief "I need an assistant that answers questions from our policy folder..." \
  --docs path/to/unseen_docs_folder \
  --out artifacts/unseen_review_run \
  --unattended
```

### 3. Run Interactive CLI Mode (Intake Interview + Human Checkpoint)
```bash
python forge_cli.py build \
  --brief data/demo1_maritime_hr/brief.txt \
  --docs data/demo1_maritime_hr \
  --out artifacts/demo1_maritime_hr
```

### 4. Chat with Any Produced Agent Definition (CLI Runner)
```bash
# Single-turn verification
python forge_cli.py chat \
  --agent artifacts/demo2_ship_spares/agent_definition_final.json \
  --query "Calculate the total landed order cost for 4 units of SP-ME-101 from SUP-NORDIC via Standard Sea delivery (Bonded), and state who must sign off."

# Interactive multi-turn chat loop
python forge_cli.py chat --agent artifacts/demo1_maritime_hr/agent_definition_final.json
```

### 5. Launch the Streamlit Web UI (Stretch Goal 6)
```bash
streamlit run app.py
```

### 6. Run the Automated Pytest Suite
```bash
pytest tests/test_forgeai.py -v
```
