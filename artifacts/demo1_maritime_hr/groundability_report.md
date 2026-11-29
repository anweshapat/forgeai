# ForgeAI Groundability Guard Report (Requirement 2)

**Overall Verdict:** `PASS_WITH_GUARDRAILS`

## 1. Original Requester Brief
> I need an HR policy assistant for OceanCrest Maritime shore staff and fleet coordinators that answers questions about annual leave entitlements, shore-leave carryover deadlines, parental and compassionate leave, biennial medical fitness exams, preventive wellness stipends, business travel hotel and meal per-diem caps, and workplace grievance or whistleblower escalation procedures, and also provides real-time currency conversion for overseas salary transfers and live stock options vesting prices.

## 2. Executive Groundability Summary
Inspected 3 documents (42 chunks) against 9 brief claims. Flagged 2 ungroundable request(s) (provides real-time currency conversion for overseas salary transfers; live stock options vesting prices) and isolated them into must_refuse_topics to prevent hallucination.

## 3. Claim-by-Claim Coverage Matrix
| # | Brief Capability Claim | Groundability Status | Coverage Score | Supporting Sources / Tools | Diagnostic Explanation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | annual leave entitlements | **SUPPORTED** | `1.00` | 01_leave_and_time_off_policy.md | Well grounded in 01_leave_and_time_off_policy.md. |
| 2 | shore-leave carryover deadlines | **SUPPORTED** | `1.00` | 01_leave_and_time_off_policy.md | Well grounded in 01_leave_and_time_off_policy.md. |
| 3 | parental and compassionate leave | **SUPPORTED** | `1.00` | 01_leave_and_time_off_policy.md | Well grounded in 01_leave_and_time_off_policy.md. |
| 4 | biennial medical fitness exams | **SUPPORTED** | `1.00` | 02_medical_wellness_and_travel_policy.md | Well grounded in 02_medical_wellness_and_travel_policy.md. |
| 5 | preventive wellness stipends | **SUPPORTED** | `1.00` | 02_medical_wellness_and_travel_policy.md | Well grounded in 02_medical_wellness_and_travel_policy.md. |
| 6 | business travel hotel and meal per-diem caps | **SUPPORTED** | `1.00` | 02_medical_wellness_and_travel_policy.md | Well grounded in 02_medical_wellness_and_travel_policy.md. |
| 7 | workplace grievance or whistleblower escalation procedures | **SUPPORTED** | `1.00` | 03_conduct_and_grievance_procedure.md | Well grounded in 03_conduct_and_grievance_procedure.md. |
| 8 | provides real-time currency conversion for overseas salary transfers | **UNSUPPORTED (FLAGGED)** | `0.15` | *None* | GROUNDABILITY GAP: The provided documents and tool registry cannot support 'provides real-time currency conversion for overseas salary transfers'. In fact, the policy documents explicitly state this topic is excluded/out-of-scope. |
| 9 | live stock options vesting prices | **UNSUPPORTED (FLAGGED)** | `0.15` | *None* | GROUNDABILITY GAP: The provided documents and tool registry cannot support 'live stock options vesting prices'. In fact, the policy documents explicitly state this topic is excluded/out-of-scope. |

## 4. Anti-Hallucination Action Taken at Requirements Stage
The following requested capabilities cannot be supported by the provided document folder or tool registry and have been **automatically wired into `must_refuse_topics`** in the Requirements Contract:
- **Flagged Gap:** `provides real-time currency conversion for overseas salary transfers` -> Enforced deterministic refusal guardrail.
- **Flagged Gap:** `live stock options vesting prices` -> Enforced deterministic refusal guardrail.