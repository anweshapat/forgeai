# OceanCrest Fleet Technical — Approved Marine Suppliers, Discount Tiers & Freight Surcharges
**Document ID:** PROC-2026-01  
**Effective Date:** January 1, 2026  
**Owner:** Fleet Technical Procurement & Supply Chain Division  
**Applies To:** All Vessel Technical Superintendents, Purchasing Officers, and Fleet Managers  

---

## 1. Approved Marine Suppliers, Volume Discount Tiers & Warranties
All spare parts listed in `spare_parts_catalogue.csv` must be ordered exclusively through the designated approved supplier ID (`supplier_id`). Volume discounts are calculated based on the **Gross Part Subtotal** (`unit_price_usd * quantity`) of a single supplier order before freight, hazmat fees, or duties:

| Supplier ID | Legal Entity & Hub | Tier 1 Volume Discount | Tier 2 Volume Discount | Standard Manufacturer Warranty |
| :--- | :--- | :--- | :--- | :--- |
| **SUP-NORDIC** | Nordic Marine Propulsion AS (Oslo / Rotterdam) | **8% off** on Gross Subtotal >= **$5,000 USD** | **12% off** on Gross Subtotal >= **$15,000 USD** | **18 months** from onboard installation or **24 months** from delivery (whichever occurs first) |
| **SUP-KOBE** | Kobe Diesel & Auxiliaries Ltd (Kobe / Singapore) | **5% off** on Gross Subtotal >= **$3,000 USD** | **10% off** on Gross Subtotal >= **$10,000 USD** | **12 months** from date of delivery |
| **SUP-HANSA** | Hansa Deck & Hydraulic GmbH (Hamburg) | **6% off** on Gross Subtotal >= **$4,000 USD** | **9% off** on Gross Subtotal >= **$12,000 USD** | **12 months** from delivery (Note: elastomeric O-rings and rubber seals are excluded after **500 operating hours**) |

- **Minimum Order Quantity (`min_order_qty`):** Orders placed below a part's `min_order_qty` in `spare_parts_catalogue.csv` are automatically rejected by the supplier EDI gateway unless rounded up to `min_order_qty`.

---

## 2. Freight Rates & Expedited Vessel-Down (AOG) Surcharges
Freight charges are calculated on the **Total Shipment Weight** (`weight_kg * quantity`):

1. **Standard Consolidated Sea/Hub Delivery:**
   - Base Rate: **$6.50 USD per kg**.
   - **Free-Freight Waiver:** Standard freight ($6.50/kg) is **completely waived ($0.00)** when the **Discounted Net Part Subtotal** (after applying supplier volume discount) is **$12,000 USD or more**.
2. **Expedited Air-Freight (Urgent Port Call / Vessel-Down):**
   - Rate: **$18.00 USD per kg** PLUS a flat **$350 USD urgent air-customs handling fee** per order.
   - No free-freight waiver applies to Expedited Air-Freight orders.

---

## 3. Hazardous Cargo (Hazmat / IMDG) Handling Rules & Fees
Superintendents must check the `hazmat_class` column in `spare_parts_catalogue.csv` for every line item:

1. **`NONE`:** No hazardous cargo surcharge ($0.00). Eligible for both Standard and Expedited Air-Freight.
2. **`CLASS_3_FLAMMABLE` or `CLASS_8_CORROSIVE`:**
   - Incurs a mandatory **$240 USD Dangerous Goods (DG) Packaging & IMDG Declaration Fee** per hazardous line item ordered.
3. **`CLASS_9_LITHIUM` (e.g., EPIRB Lithium Battery Packs `SP-EL-601`):**
   - Incurs a mandatory **$310 USD Class-9 Lithium DG Handling Fee** per order.
   - **Strict Passenger Air-Freight Ban:** `CLASS_9_LITHIUM` spares **cannot** be shipped via standard passenger-aircraft Expedited Air-Freight. They must be routed via dedicated Cargo Aircraft or Surface Transport, which adds **+3 calendar days** to the catalogue `lead_time_days`.

---

## 4. Procurement Sign-Off & Approval Authority Matrix
Approval authority is determined by the **Total Landed Order Cost** (Discounted Net Part Subtotal + Freight + Hazmat Fee + Applicable Import Duty):

- **Up to $5,000 USD:** Technical Superintendent single electronic sign-off.
- **$5,001 USD to $25,000 USD:** Technical Superintendent + **Fleet Manager co-approval** required.
- **Above $25,000 USD:** **VP of Technical Operations** approval + formal **Procurement Tender Waiver Form (PROC-TW-11)** required.
