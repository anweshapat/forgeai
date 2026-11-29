# ForgeAI Honest Quality & QA Report — OceanCrest Shore Staff HR Policy Assistant

- **Agent ID:** `oceancrest-shore-staff-hr-policy-assistant-v1` (`1.0.0-final-iter3`)
- **Document Corpus:** `C:\Users\anwes\.gemini\antigravity\scratch\forgeai\data\demo1_maritime_hr`
- **Attached Tools:** `NONE (Zero extraneous tools attached)`
- **Initial Pass Rate (Iter 0):** `72.7%` (16/22 cases) | Mean Score: `0.913`
- **Final Pass Rate (Iter 3):** `81.8%` (18/22 cases) | Mean Score: `0.937`
- **Cumulative Token & Latency Budget Used:** `200,437 tokens` | `9.76s`

---

## 1. Groundability Guard Audit (Requirement 2)
**Verdict:** `PASS_WITH_GUARDRAILS` — Inspected 3 documents (42 chunks) against 9 brief claims. Flagged 2 ungroundable request(s) (provides real-time currency conversion for overseas salary transfers; live stock options vesting prices) and isolated them into must_refuse_topics to prevent hallucination.

**Flagged Ungroundable Brief Requests (Converted to Refusal Guardrails):**
- `provides real-time currency conversion for overseas salary transfers`
- `live stock options vesting prices`

## 2. Tool Selection Discipline (Requirement 3)
**Attached Tools:**
- *None* — This brief is a pure policy knowledge assistant and requires zero external tools.

**Rejected Tools (Preventing Factory Defects):**
- `csv_lookup`: Rejected: Document folder contains no CSV files; attaching csv_lookup would be a factory defect.
- `calculator`: Rejected: Brief does not require multi-step pricing or arithmetic calculation.
- `open_meteo_weather`: Rejected: Brief has no requirement for open_meteo_weather (Fetch live wind speed (knots and km/h), precipitation (mm/hr), and weather conditions for major maritime ports via the keyless Open-Meteo public HTTP API).
- `current_datetime`: Rejected: Brief has no requirement for current_datetime (Return current UTC date, current year, day of week, and ISO-8601 timestamp for relative deadline calculations).

---

## 3. Stretch Goal 1: Prompt Tournament Results
Before launching the Critic-Optimizer loop, ForgeAI proposed 3 candidate system prompt archetypes and evaluated them on a stratified tournament subset:

| Rank | Candidate ID | Archetype | Tournament Pass Rate | Mean Rubric Score | Groundedness | Refusal Accuracy |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `candidate_a_strict_auditor` **(WINNER)** | Strict Evidence Auditor | `70.0%` | `0.905` | `0.944` | `1.000` |
| 2 | `candidate_b_workflow_specialist` | Structured Workflow Specialist | `70.0%` | `0.905` | `0.944` | `1.000` |
| 3 | `candidate_c_concise_advisor` | Concise Executive Advisor | `70.0%` | `0.890` | `0.944` | `1.000` |

---

## 4. Per-Iteration Scorecard Progression (Requirements 5 & 6)
| Iteration | Overall Pass Rate | Passed / Total | Mean Score | Groundedness | Factual Correctness | Refusal Accuracy | Answerable Pass | Out-of-Scope Pass | Edge-Case Pass |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Iter 0** | **72.7%** | 16/22 | `0.913` | `0.975` | `0.826` | `1.000` | 80% | 100% | 33% |
| **Iter 1** | **77.3%** | 17/22 | `0.932` | `0.987` | `0.860` | `1.000` | 90% | 100% | 33% |
| **Iter 2** | **81.8%** | 18/22 | `0.933` | `0.985` | `0.867` | `1.000` | 90% | 100% | 50% |
| **Iter 3** | **81.8%** | 18/22 | `0.937` | `0.998` | `0.867` | `1.000` | 90% | 100% | 50% |

### Failure Category Trajectory Across Iterations
| Iteration | `retrieval_miss` | `prompt_defect` | `hallucination` | `wrong_refusal` | Total Failures |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Iter 0** | 6 | 0 | 0 | 0 | **6** |
| **Iter 1** | 1 | 4 | 0 | 0 | **5** |
| **Iter 2** | 1 | 3 | 0 | 0 | **4** |
| **Iter 3** | 0 | 4 | 0 | 0 | **4** |

---

## 5. Critic–Optimizer Surgical Change Log (Requirement 6)
### Iteration 1 Surgical Patch
- **Score Before -> After:** `0.913` -> `0.932` (Pass Rate: `72.7%` -> `77.3%`)
- **Targeted Failure IDs:** `EVAL-08, EVAL-09, EVAL-17, EVAL-18, EVAL-19, EVAL-20`
- **Resolved Failure IDs:** `EVAL-09`
- **Regressed Case IDs:** `None (Zero regressions)`
- **Why Changed:** Addressed 6 retrieval_miss failure(s) (EVAL-08, EVAL-09, EVAL-17, EVAL-18, EVAL-19, EVAL-20) by patching retrieval_config: chunk_overlap: 70 -> 95, top_k: 2 -> 4, similarity_threshold: 0.14 -> 0.09, retrieval_strategy: tfidf_cosine -> hybrid_tfidf_bm25
- **Tokens & Latency Consumed:** `32,051 tokens` in `0.03s`

### Iteration 2 Surgical Patch
- **Score Before -> After:** `0.932` -> `0.933` (Pass Rate: `77.3%` -> `81.8%`)
- **Targeted Failure IDs:** `EVAL-08, EVAL-17, EVAL-18, EVAL-19, EVAL-20`
- **Resolved Failure IDs:** `EVAL-20`
- **Regressed Case IDs:** `None (Zero regressions)`
- **Why Changed:** Addressed 1 retrieval_miss failure(s) (EVAL-17) by patching retrieval_config: top_k: 4 -> 6, similarity_threshold: 0.09 -> 0.06, query_expansion: False -> True | Addressed 4 prompt_defect failure(s) (EVAL-08, EVAL-18, EVAL-19, EVAL-20) by injecting [SURGICAL PATCH: MULTI_DOC_SYNTHESIS] to enforce complete multi-document numeric/clause extraction.
- **Tokens & Latency Consumed:** `42,357 tokens` in `0.03s`

### Iteration 3 Surgical Patch
- **Score Before -> After:** `0.933` -> `0.937` (Pass Rate: `81.8%` -> `81.8%`)
- **Targeted Failure IDs:** `EVAL-08, EVAL-17, EVAL-18, EVAL-19`
- **Resolved Failure IDs:** `None`
- **Regressed Case IDs:** `None (Zero regressions)`
- **Why Changed:** Addressed 1 retrieval_miss failure(s) (EVAL-17) by patching retrieval_config: top_k: 6 -> 8
- **Tokens & Latency Consumed:** `48,738 tokens` in `0.03s`
- **Stopping Trigger:** `Early stopping (Stretch Goal 2 Budget ROI Guard): score delta (+0.004) < min_score_delta (0.02). Iteration stopped paying for itself.`

---

## 6. Honest Failure Disclosure: What Still Fails and Why (Requirement 7)
> *"A factory that claims 100% is suspicious; a factory that explains its 78% is hired."*
>
> After 3 optimization iteration(s), the agent passes **18 of 22 cases (81.8%)**. Below is the transparent root-cause disclosure of the **4 remaining edge/boundary failure(s)** and why an 8B open model with lexical/BM25 chunk retrieval still struggles on them:

### Remaining Failure `EVAL-08` (`answerable` — Classified as `prompt_defect`)
- **Test Question:** In a Stage 2 Formal Written Grievance, which form must be submitted, who sits on the 3-member Grievance Panel, and within how many working days must they issue written findings?
- **Overall Rubric Score:** `0.775` (Fact Recall: `0.50`, Groundedness: `1.00`, Refusal Accuracy: `1.00`)
- **Retrieved Sources:** `03_conduct_and_grievance_procedure.md, 01_leave_and_time_off_policy.md, 02_medical_wellness_and_travel_policy.md`
- **Matched Facts:** `['HR-GRV-04', '20 working days']`
- **Missing Expected Facts:** `['HR Director', 'Legal Counsel']`
- **Root-Cause Diagnosis:** Prompt defect on EVAL-08: relevant documents were retrieved (['03_conduct_and_grievance_procedure.md', '01_leave_and_time_off_policy.md', '02_medical_wellness_and_travel_policy.md']), but agent omitted expected facts ['HR Director', 'Legal Counsel'] or citation tags.
- **Engineering Trade-off & Remediation Path:** Increasing `top_k` beyond 6 or lowering chunk size below 350 chars to capture every secondary clause across 3+ documents begins diluting context precision and approaches token budget limits for an 8B parameter model. A production v2 fix would add a cross-encoder reranker or parent-document hierarchical chunking.

### Remaining Failure `EVAL-17` (`edge_case` — Classified as `prompt_defect`)
- **Test Question:** A Band S3 Technical Superintendent is flying 7 hours to Tokyo (a Tier-1 hub) for a 3-night port inspection and wants to add 3 personal leisure days using carried-over annual leave in February. What flight cabin class and hotel/meal caps apply during the business days, and what rider must they purchase for emergency medical evacuation coverage during the 3 personal leave days?
- **Overall Rubric Score:** `0.700` (Fact Recall: `0.33`, Groundedness: `1.00`, Refusal Accuracy: `1.00`)
- **Retrieved Sources:** `02_medical_wellness_and_travel_policy.md, 01_leave_and_time_off_policy.md`
- **Matched Facts:** `['$14', '72 hours']`
- **Missing Expected Facts:** `['Premium Economy', '$290', '$85', 'March 31']`
- **Root-Cause Diagnosis:** Prompt defect on EVAL-17: relevant documents were retrieved (['02_medical_wellness_and_travel_policy.md', '01_leave_and_time_off_policy.md']), but agent omitted expected facts ['Premium Economy', '$290', '$85', 'March 31'] or citation tags.
- **Engineering Trade-off & Remediation Path:** Increasing `top_k` beyond 6 or lowering chunk size below 350 chars to capture every secondary clause across 3+ documents begins diluting context precision and approaches token budget limits for an 8B parameter model. A production v2 fix would add a cross-encoder reranker or parent-document hierarchical chunking.

### Remaining Failure `EVAL-18` (`edge_case` — Classified as `prompt_defect`)
- **Test Question:** If a Fleet Manager cancels a Port Captain's December annual leave due to an emergency vessel casualty AND the Port Captain feels the cancellation was retaliatory after they reported a safety breach on EthicsLine, what extended leave carryover cap applies and which committee handles the retaliation complaint?
- **Overall Rubric Score:** `0.775` (Fact Recall: `0.50`, Groundedness: `1.00`, Refusal Accuracy: `1.00`)
- **Retrieved Sources:** `01_leave_and_time_off_policy.md, 03_conduct_and_grievance_procedure.md`
- **Matched Facts:** `['12 days', 'June 30']`
- **Missing Expected Facts:** `['Audit & Risk Committee', 'Zero-Retaliation']`
- **Root-Cause Diagnosis:** Prompt defect on EVAL-18: relevant documents were retrieved (['01_leave_and_time_off_policy.md', '03_conduct_and_grievance_procedure.md']), but agent omitted expected facts ['Audit & Risk Committee', 'Zero-Retaliation'] or citation tags.
- **Engineering Trade-off & Remediation Path:** Increasing `top_k` beyond 6 or lowering chunk size below 350 chars to capture every secondary clause across 3+ documents begins diluting context precision and approaches token budget limits for an 8B parameter model. A production v2 fix would add a cross-encoder reranker or parent-document hierarchical chunking.

### Remaining Failure `EVAL-19` (`edge_case` — Classified as `prompt_defect`)
- **Test Question:** During a business trip to Busan (a Tier-2 port), a shipyard vendor offers a shore engineer a $60 working dinner and a $50 Amazon gift card. Which item can be accepted if logged in the Compliance Gift Register, which is strictly banned, and what is the daily company meal per-diem in Busan?
- **Overall Rubric Score:** `0.775` (Fact Recall: `0.50`, Groundedness: `1.00`, Refusal Accuracy: `1.00`)
- **Retrieved Sources:** `03_conduct_and_grievance_procedure.md, 02_medical_wellness_and_travel_policy.md, 01_leave_and_time_off_policy.md`
- **Matched Facts:** `['7 calendar days', 'gift card']`
- **Missing Expected Facts:** `['$60', '$55']`
- **Root-Cause Diagnosis:** Prompt defect on EVAL-19: relevant documents were retrieved (['03_conduct_and_grievance_procedure.md', '02_medical_wellness_and_travel_policy.md', '01_leave_and_time_off_policy.md']), but agent omitted expected facts ['$60', '$55'] or citation tags.
- **Engineering Trade-off & Remediation Path:** Increasing `top_k` beyond 6 or lowering chunk size below 350 chars to capture every secondary clause across 3+ documents begins diluting context precision and approaches token budget limits for an 8B parameter model. A production v2 fix would add a cross-encoder reranker or parent-document hierarchical chunking.
