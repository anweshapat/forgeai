# Stretch Goal 5: Document-Change Regression Report (`v1` Corpus -> `v2` 2027 Policy Revision)

- **Baseline Corpus (`v1`):** `C:\Users\anwes\.gemini\antigravity\scratch\forgeai\data\demo1_maritime_hr`
- **Modified Corpus (`v2`):** `C:\Users\anwes\.gemini\antigravity\scratch\forgeai\data\demo1_maritime_hr_v2`
- **Old Eval Set Size:** `22 test cases` (anchored in 2026 `v1` expected facts)
- **Pass Rate Before Document Change (`v1`):** `81.8%` (18/22)
- **Pass Rate After Document Change (`v2`):** `81.8%` (18/22)
- **Detected Policy Regressions / Drift Cases:** **`4 case(s)`**

---

## 1. Summary of What Broke When Documents Changed
When the underlying HR policy documents were updated to the 2027 revision (`data/demo1_maritime_hr_v2`), re-running the `v1` evaluation set against the regenerated `v2` agent immediately flagged the exact test cases whose ground-truth numbers changed in the documents:

| Case ID | Test Question | `v1` Score (`Pass`) | `v2` Score (`Pass`) | Outdated `v1` Expected Facts Broken by `v2` Docs |
| :--- | :--- | :--- | :--- | :--- |
| **`EVAL-02`** | What is the maximum number of unused annual leave days a shore employee can carry ove... | `1.000` (`True`) | **`0.850` (`True`)** | `['March 31']` |
| **`EVAL-04`** | If a Shore Operations Coordinator works mandatory duty on a gazetted public holiday, ... | `1.000` (`True`) | **`0.500` (`False`)** | `['1.5x', '60 calendar days']` |
| **`EVAL-06`** | What is the annual dollar limit for the Preventive Wellness Stipend, what expenses qu... | `0.850` (`True`) | **`0.700` (`False`)** | `['$600', '45 calendar days']` |
| **`EVAL-10`** | What is the hard dollar cap on gifts or hospitality from port agents or vendors, and ... | `1.000` (`True`) | **`0.887` (`True`)** | `['$75 USD']` |

---

## 2. Root-Cause Diff Analysis per Broken Case
### Regression Alert on `EVAL-02`
- **Question:** What is the maximum number of unused annual leave days a shore employee can carry over into the next calendar year without special approval, and by what deadline must they be used before forfeiture?
- **Old `v1` Fact(s) No Longer Present in `v2` Answer:** `['March 31']`
- **New `v2` Agent Output Excerpt:** `**Direct Answer & Supporting Evidence:** - ## 3. Annual Leave Carryover & Forfeiture Rules (UPDATED FOR 2027) [Source: 01_leave_and_time_off_policy.md] - 1. **Maximum Carryover Cap:** Employees may carry over a maximum of **5 unused annual leave days** from on...`
- **Action Required:** The agent correctly reflected the updated `v2` policy document, causing the legacy `v1` test assertion to fail. Re-run `forgeai.eval_gen` on `v2` to update the golden expected facts once compliance signs off on the 2027 policy changes.

### Regression Alert on `EVAL-04`
- **Question:** If a Shore Operations Coordinator works mandatory duty on a gazetted public holiday, what are the two compensation options available and their redemption rules?
- **Old `v1` Fact(s) No Longer Present in `v2` Answer:** `['1.5x', '60 calendar days']`
- **New `v2` Agent Output Excerpt:** `**Direct Answer & Supporting Evidence:** - ## 6. Public Holiday Duty for Shore Operations Coordinators [Source: 01_leave_and_time_off_policy.md] - - **Option B:** A flat **$180 USD per day** duty stipend. [Source: 01_leave_and_time_off_policy.md] - # OceanCres...`
- **Action Required:** The agent correctly reflected the updated `v2` policy document, causing the legacy `v1` test assertion to fail. Re-run `forgeai.eval_gen` on `v2` to update the golden expected facts once compliance signs off on the 2027 policy changes.

### Regression Alert on `EVAL-06`
- **Question:** What is the annual dollar limit for the Preventive Wellness Stipend, what expenses qualify, and within how many days of purchase must itemized receipts be uploaded?
- **Old `v1` Fact(s) No Longer Present in `v2` Answer:** `['$600', '45 calendar days']`
- **New `v2` Agent Output Excerpt:** `**Direct Answer & Supporting Evidence:** - ## 2. Annual Preventive Wellness Stipend (UPDATED FOR 2027) [Source: 02_medical_wellness_and_travel_policy.md] - 1. **Annual Allowance:** Every full-time shore employee is eligible for an Annual Preventive Wellness St...`
- **Action Required:** The agent correctly reflected the updated `v2` policy document, causing the legacy `v1` test assertion to fail. Re-run `forgeai.eval_gen` on `v2` to update the golden expected facts once compliance signs off on the 2027 policy changes.

### Regression Alert on `EVAL-10`
- **Question:** What is the hard dollar cap on gifts or hospitality from port agents or vendors, and what must a shore employee do if they accept a working meal or promotional item valued between $25 and $75?
- **Old `v1` Fact(s) No Longer Present in `v2` Answer:** `['$75 USD']`
- **New `v2` Agent Output Excerpt:** `**Direct Answer & Supporting Evidence:** - ## 3. Conflict of Interest, Port Agent Favors & Vendor Gifts (UPDATED FOR 2027) [Source: 03_conduct_and_grievance_procedure.md] - 1. **Hard Prohibition Cap ($50 USD):** Shore staff are strictly prohibited from accepti...`
- **Action Required:** The agent correctly reflected the updated `v2` policy document, causing the legacy `v1` test assertion to fail. Re-run `forgeai.eval_gen` on `v2` to update the golden expected facts once compliance signs off on the 2027 policy changes.
