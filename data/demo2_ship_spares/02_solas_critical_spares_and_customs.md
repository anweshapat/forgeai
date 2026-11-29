# OceanCrest Fleet Technical — SOLAS Critical Spares, IACS Certification & Port Delivery Weather Windows
**Document ID:** PROC-2026-02  
**Effective Date:** January 1, 2026  
**Owner:** Maritime Safety, Classification & Port Operations Directorate  
**Applies To:** All Technical Superintendents, Chief Engineers, and Port Agents  

---

## 1. Criticality Tier Rules & OEM / IACS Class Certification
Every component in `spare_parts_catalogue.csv` is assigned a `criticality_tier` (`CRITICAL_SOLAS`, `ESSENTIAL`, or `ROUTINE`):

1. **`CRITICAL_SOLAS` (Safety of Life at Sea & Main Propulsion/Steering/GMDSS):**
   - **Mandatory Minimum Safety Buffer:** Combined onboard + bonded-hub `stock_on_hand` must be maintained at or above **2x `min_order_qty`** at all times.
   - **Genuine OEM & IACS 3.1B Certificate Requirement:** Only genuine OEM parts from the listed `oem_maker` are permitted. Every `CRITICAL_SOLAS` shipment must be accompanied by an original **IACS Classification Society Certificate (DNV, Lloyd's Register, ABS, or ClassNK Form 3.1B)**. Non-OEM or aftermarket replacements for `CRITICAL_SOLAS` components are **strictly prohibited** even during vessel emergencies.
2. **`ESSENTIAL` (Auxiliary Power, Purifiers, Cargo Cranes):**
   - Genuine OEM parts are standard. OEM-licensed sub-supplier equivalents require prior written clearance from the Fleet Technical Manager.
3. **`ROUTINE` (Consumables, Overhaul Seal Kits, Maintenance Chemicals):**
   - ISO-9001 certified aftermarket equivalents are permitted **only** for `ROUTINE` tier spares when the unit price saving exceeds **20%** compared to OEM catalogue price AND the vessel's Chief Engineer co-signs **Form TECH-EQ-09**.

---

## 2. Bonded Vessel Transit vs. Domestic Shore Warehouse Import Duties
Customs duty calculation depends on the delivery customs regime:

1. **"SHIPS SPARES IN TRANSIT (BONDED)" — Direct Delivery to Vessel at Berth or Anchorage:**
   - **0.0% Import Duty ($0.00)** provided the Port Agent submits the vessel's **IMO Number** and a **Customs Transit Bond Guarantee (Form T1/C88)** at least **48 hours prior to vessel ETA**.
2. **Non-Bonded Delivery to Domestic Shore Warehouse or Repair Shop:**
   - Subject to a flat **6.5% Import Customs Duty**, calculated on the sum of **(Discounted Net Part Subtotal + Total Freight Charge)** (excluding Hazmat declaration fees).

---

## 3. Offshore Anchorage Launch Transfer & Live Port Weather Thresholds
When delivering spare parts to a vessel waiting at offshore anchorage via supply launch or crane barge, the Technical Superintendent must verify live meteorological conditions at the destination port before authorizing boat dispatch:

1. **Maximum Safe Sustained Wind Speed:** **25 knots (approx. 46.3 km/h or 12.9 m/s)**. If live or forecast wind speed at the port exceeds **25 knots** (46.3 km/h), offshore launch transfer and deck crane hoisting of spares are **strictly suspended**.
2. **Heavy Squall / Precipitation Limit:** Launch deck transfers are suspended if active precipitation exceeds **10.0 mm/hour** or visibility drops below **1.0 nautical mile**.
3. **Contingency Holding Protocol:** When live port weather breaches the 25-knot wind limit or 10 mm/hr precipitation threshold, the shipment must be held in the Port Agent's bonded transit shed (first **72 hours storage free of charge**; **$45 USD/day** thereafter) until wind speed drops below 25 knots.
