# ForgeAI Groundability Guard Report (Requirement 2)

**Overall Verdict:** `PASS`

## 1. Original Requester Brief
> I need a ship-spares procurement assistant for technical superintendents that looks up marine engine and auxiliary spare parts in our approved catalogue CSV, calculates total order costs including volume discounts, expedited air-freight surcharges, and import duties, verifies supplier warranty and hazardous-cargo compliance rules from our supplier PDFs, and checks live port weather conditions when scheduling offshore deck delivery.

## 2. Executive Groundability Summary
Inspected 3 documents (29 chunks) against 8 brief claims. All requested topics in the brief are grounded in the document corpus and tool registry.

## 3. Claim-by-Claim Coverage Matrix
| # | Brief Capability Claim | Groundability Status | Coverage Score | Supporting Sources / Tools | Diagnostic Explanation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | marine engine | **SUPPORTED** | `1.00` | spare_parts_catalogue.csv | Well grounded in spare_parts_catalogue.csv. |
| 2 | auxiliary spare parts in our approved catalogue CSV | **SUPPORTED** | `1.00` | 01_supplier_contracts_and_freight_terms.md, 02_solas_critical_spares_and_customs.md, Tool:csv_lookup | Well grounded in 01_supplier_contracts_and_freight_terms.md, 02_solas_critical_spares_and_customs.md, Tool:csv_lookup. |
| 3 | calculates total order costs including volume discounts | **SUPPORTED** | `0.98` | 01_supplier_contracts_and_freight_terms.md, Tool:calculator | Well grounded in 01_supplier_contracts_and_freight_terms.md, Tool:calculator. |
| 4 | expedited air-freight surcharges | **SUPPORTED** | `1.00` | 01_supplier_contracts_and_freight_terms.md, Tool:calculator | Well grounded in 01_supplier_contracts_and_freight_terms.md, Tool:calculator. |
| 5 | import duties | **SUPPORTED** | `1.00` | 02_solas_critical_spares_and_customs.md, 01_supplier_contracts_and_freight_terms.md | Well grounded in 02_solas_critical_spares_and_customs.md, 01_supplier_contracts_and_freight_terms.md. |
| 6 | verifies supplier warranty | **SUPPORTED** | `1.00` | 01_supplier_contracts_and_freight_terms.md | Well grounded in 01_supplier_contracts_and_freight_terms.md. |
| 7 | hazardous-cargo compliance rules from our supplier PDFs | **SUPPORTED** | `0.90` | 01_supplier_contracts_and_freight_terms.md, 02_solas_critical_spares_and_customs.md | Well grounded in 01_supplier_contracts_and_freight_terms.md, 02_solas_critical_spares_and_customs.md. |
| 8 | checks live port weather conditions when scheduling offshore deck delivery | **SUPPORTED** | `1.00` | 02_solas_critical_spares_and_customs.md, Tool:open_meteo_weather | Well grounded in 02_solas_critical_spares_and_customs.md, Tool:open_meteo_weather. |

## 4. Anti-Hallucination Action Taken at Requirements Stage
- All brief claims are supported by the document corpus and authorized tools. Standard domain-boundary refusal rules applied.