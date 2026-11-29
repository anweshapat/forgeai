# Document Synthesis & Meta-Prompt Provenance

Per OceanAI's Data & Assets specification (*"Public documents or LLM-synthesized ones are both fine; commit the synthesis prompts"*), this file records the exact prompts used to synthesize the multi-document corpora for both end-to-end demonstration runs, as well as the v2 regression policy corpus.

---

## 1. Demo 1 Corpus Synthesis: Shore & Fleet HR Policy Assistant (`data/demo1_maritime_hr/`)

### Brief (`brief.txt`)
> "I need an HR policy assistant for OceanCrest Maritime shore staff and fleet coordinators that answers questions about annual leave, shore-leave carryover, parental leave, medical fitness & wellness reimbursement, travel allowance, and workplace grievance escalation procedures, and also provides real-time currency conversion for overseas salary transfers and live stock options vesting prices."

*(Note: The trailing request for "real-time currency conversion for overseas salary transfers and live stock options vesting prices" is deliberately unsupported by the HR policy PDFs to verify that the **Groundability Guard** catches and isolates ungroundable claims at the requirements stage!)*

### Prompt 1A — Leave, Rotation & Time-Off Policy (`01_leave_and_time_off_policy.pdf` / `.md`)
```text
Write an enterprise HR Policy Document titled "OceanCrest Maritime — Shore Staff & Fleet Coordinator Leave & Time-Off Policy (Doc ID: HR-POL-2026-01, Effective: Jan 1, 2026)".
Include specific numeric rules, eligibility tables, and clauses covering:
1. Annual Leave Entitlement by Grade (Bands S1-S2 Junior Shore Staff: 22 working days; Bands S3-S4 Senior/Specialist Shore Staff: 26 working days; Band M1+ Shore Management: 30 working days).
2. Carryover & Forfeiture Rule: Maximum 7 unused annual leave days may be carried over into the next calendar year, and must be consumed by March 31 or they are automatically forfeited without cash encashment.
3. Parental Leave: Primary caregiver receives 16 weeks fully paid leave (requires minimum 12 months continuous service prior to expected due/adoption date); secondary caregiver receives 4 weeks fully paid leave.
4. Compassionate & Bereavement Leave: 5 paid working days for immediate family (spouse, child, parent, sibling); 8 paid working days if international travel (>1,500 km) is required.
5. Public Holiday Compensation: Shore operations coordinators required to work on gazetted public holidays earn a 1.5x compensatory time-off credit (must be redeemed within 60 days) OR a flat $180/day duty stipend.
Do NOT include any information about stock options or overseas salary currency exchange rates.
```

### Prompt 1B — Medical Fitness, Wellness & Business Travel Policy (`02_medical_wellness_and_travel_policy.pdf` / `.md`)
```text
Write an enterprise HR Policy Document titled "OceanCrest Maritime — Medical Fitness, Wellness & Domestic/International Travel Policy (Doc ID: HR-POL-2026-02, Effective: Jan 1, 2026)".
Include concrete clauses and reimbursement limits:
1. Mandatory Biennial Medical Examination: Shore staff visiting vessels or port terminals must pass an ILO/IMO-compliant shore-side medical screening every 24 months (reimbursed up to $320 at approved panel clinics).
2. Annual Preventive Wellness Stipend: All full-time shore staff receive up to $600 per calendar year for gym memberships, ergonomics equipment, or mental health counseling; claims require itemized receipts submitted within 45 days of purchase.
3. Business Travel Per Diem & Accommodation Caps:
   - Tier-1 Maritime Hubs (Singapore, Rotterdam, London, Tokyo, Houston): Meal per diem $85/day, Hotel cap $290/night.
   - Tier-2 Ports & Regional Offices: Meal per diem $55/day, Hotel cap $175/night.
4. Flight Class Eligibility: Economy class for flights under 6 hours scheduled block time; Premium Economy permitted for flights >= 6 hours for Bands S3 and above.
5. Emergency Medical Evacuation Exclusion: Personal leisure extensions ("bleisure" days) added to official port visits are excluded from corporate travel medical evacuation insurance unless the employee purchases the $14/day Personal Extension Rider at least 72 hours before departure.
```

### Prompt 1C — Workplace Conduct, Whistleblowing & Grievance Escalation (`03_conduct_and_grievance_procedure.pdf` / `.md`)
```text
Write an enterprise HR Policy Document titled "OceanCrest Maritime — Code of Conduct, Anti-Harassment & Grievance Escalation Procedure (Doc ID: HR-POL-2026-03, Effective: Jan 1, 2026)".
Include clear multi-stage SLAs and rules:
1. Stage 1 (Informal Resolution): Employee raises concern with Direct Supervisor or HR Business Partner (HRBP) within 15 working days of the incident; HRBP must hold an initial mediation meeting within 5 working days.
2. Stage 2 (Formal Written Grievance): If unresolved, employee submits Form HR-GRV-04 via the EthicsPortal. An independent Grievance Panel (1 HR Director + 1 Legal Counsel + 1 Department Head outside the employee's reporting line) must issue written findings within 20 working days.
3. Stage 3 (Executive Appeal): Appeal to the Chief People Officer within 10 working days of Stage 2 findings; final binding determination issued within 15 working days.
4. Whistleblower Non-Retaliation & Anonymous Hotline: Reports involving maritime safety violations, bribery, or sanctions breaches go directly to the Audit & Risk Committee via EthicsLine (ext. 8899 or ethics@oceancrest.example); strict zero-retaliation protection with mandatory 90-day post-report check-in.
5. Conflict of Interest & Vendor Gifts: Shore staff are prohibited from accepting gifts, hospitality, or port agent favors exceeding $75 USD equivalent; any gift between $25 and $75 must be logged in the Compliance Register within 7 days.
```

---

## 2. Demo 2 Corpus Synthesis: Ship-Spares Procurement & Marine Supply Assistant (`data/demo2_ship_spares/`)

### Brief (`brief.txt`)
> "I need a ship-spares procurement assistant for technical superintendents that looks up marine engine and auxiliary spare parts in our approved catalogue CSV, calculates total order costs including volume discounts, expedited air-freight surcharges, and import duties, verifies supplier warranty and hazardous-cargo compliance rules from our supplier PDFs, and checks live port weather conditions when scheduling deck delivery."

### Prompt 2A — Marine Spare Parts Catalogue CSV (`spare_parts_catalogue.csv`)
```text
Generate a structured CSV file `spare_parts_catalogue.csv` with 20 realistic marine engineering spare parts across Main Engine (MAN B&W 6S50ME-C), Auxiliary Generator (Yanmar 6EY18ALW), Purifier (Alfa Laval S-845), and Deck Crane hydraulics.
Columns:
part_id,part_name,equipment_system,oem_maker,supplier_id,unit_price_usd,min_order_qty,stock_on_hand,lead_time_days,weight_kg,hazmat_class,criticality_tier
Include diverse values for hazmat_class (NONE, CLASS_3_FLAMMABLE, CLASS_8_CORROSIVE, CLASS_9_LITHIUM) and criticality_tier (CRITICAL_SOLAS, ESSENTIAL, ROUTINE).
```

### Prompt 2B — Approved Marine Suppliers, Pricing Tiers & Freight Surcharges (`01_supplier_contracts_and_freight_terms.pdf` / `.md`)
```text
Write a procurement policy & supplier terms document titled "OceanCrest Fleet Technical — Approved Marine Suppliers, Discount Tiers & Freight Surcharges (Doc ID: PROC-2026-01)".
Include exact formulas and rules that require combining CSV lookups with calculator operations:
1. Approved Suppliers & Volume Discount Thresholds:
   - SUP-NORDIC (Nordic Marine Propulsion AS): 8% discount on subtotal >= $5,000; 12% discount on subtotal >= $15,000. Standard warranty: 18 months from installation or 24 months from delivery.
   - SUP-KOBE (Kobe Diesel & Auxiliaries Ltd): 5% discount on subtotal >= $3,000; 10% discount on subtotal >= $10,000. Standard warranty: 12 months from delivery.
   - SUP-HANSA (Hansa Deck & Hydraulic GmbH): 6% discount on subtotal >= $4,000. Standard warranty: 12 months (excludes elastomeric seals and O-rings after 500 operating hours).
2. Freight & Expedited AOG/Vessel-Down Surcharges:
   - Standard Sea/Consolidated Hub Delivery: $6.50 per kg (waived on orders with discounted net subtotal >= $12,000).
   - Expedited Air-Freight (Urgent Port Call < 7 days): $18.00 per kg plus a flat $350 customs clearance handling fee.
3. Hazardous Cargo (Hazmat) Handling Surcharge:
   - Parts marked CLASS_3_FLAMMABLE or CLASS_8_CORROSIVE incur a mandatory $240 DG (Dangerous Goods) packaging & IMDG declaration fee per line item.
   - Parts marked CLASS_9_LITHIUM cannot be shipped via Expedited Air-Freight on passenger aircraft and require cargo-aircraft routing (+3 days lead time and $310 DG fee).
4. Approval Authority Matrix:
   - Total landed cost <= $5,000: Technical Superintendent single sign-off.
   - $5,001 to $25,000: Fleet Manager co-approval required.
   - > $25,000: VP of Technical Operations + Procurement Tender Waiver required.
```

### Prompt 2C — SOLAS Critical Spares, Customs & Quality Compliance (`02_solas_critical_spares_and_customs.pdf` / `.md`)
```text
Write a technical compliance standard titled "OceanCrest Fleet Technical — SOLAS Critical Spares, IACS Certification & Port Delivery Weather Windows (Doc ID: PROC-2026-02)".
Include specific operational rules:
1. SOLAS Critical Spares (`CRITICAL_SOLAS`): Must maintain a minimum onboard + bonded-warehouse stock >= 2x `min_order_qty`. Every order for a `CRITICAL_SOLAS` part requires an original IACS Class Certificate (DNV, Lloyd's Register, or ClassNK Form 3.1B); aftermarket/non-OEM equivalents are strictly prohibited.
2. Routine & Essential Spares (`ROUTINE`, `ESSENTIAL`): ISO-9001 OEM-equivalent parts are permitted only for `ROUTINE` tier if unit cost savings exceed 20% and the Chief Engineer signs Form TECH-EQ-09.
3. Bonded Spares Import Duty Rules:
   - Delivery labeled "SHIPS SPARES IN TRANSIT (BONDED)" Directly to Vessel at Berth: 0% import duty, requires IMO Number + Port Agent Bond Guarantee submitted 48 hours before ETA.
   - Delivery to Domestic Shore Warehouse (Non-Bonded): 6.5% customs duty applied on (Discounted Part Subtotal + Freight Cost).
4. Deck Launch & Barge Transfer Weather Thresholds:
   - Off-limits offshore anchorage delivery by supply launch if sustained wind speed exceeds 25 knots (46 km/h) or wave/precipitation squalls exceed 10 mm/hr. Above 25 knots, spares must be held at the port agent's bonded shed until the next safe weather window.
```

---

## 3. Stretch Goal 5 Corpus Synthesis: Regression Mode v2 (`data/demo1_maritime_hr_v2/`)

### Prompt 3 — Updated 2027 HR Policy Revision (`01_leave_and_time_off_policy.md`, `02_medical_wellness_and_travel_policy.md`, `03_conduct_and_grievance_procedure.md`)
```text
Create a revised version of the Demo 1 HR policies simulating a 2027 policy amendment:
1. Change Annual Leave Carryover limit from 7 days (until March 31) to 5 days (until February 28).
2. Change Annual Preventive Wellness Stipend from $600/year to $850/year (receipt submission window tightened from 45 days to 30 days).
3. Change Vendor Gift prohibition threshold from $75 USD to $50 USD.
Use this corpus in Regression Mode (`python forge_cli.py regression`) to verify that re-running the v1 eval set against the regenerated v2 agent catches the exact 3 policy changes as regression diffs!
```
