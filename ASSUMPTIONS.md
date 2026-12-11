# Assumptions — P1: Failed Delivery Triage

All decisions below are based on inspecting `p1_delivery_attempts.csv` before writing any code.

## 1. Maximum Retry Limit & Exhaustion Action
- **Decision:** "At most 3 retries" is interpreted as **1 initial attempt + 3 retries = 4 total attempts**. Once a shipment reaches 4 failed attempts, its next action is **return to seller**.
- **Affected rows:**
  - `SF1004` (3 failed attempts) and `SF1007` (3 failed attempts) have 1 retry remaining → **retry tomorrow**.
  - `SF2001` (4 `CUSTOMER_UNREACHABLE` attempts) has exhausted its retry limit → **return to seller**.

## 2. Delivered Followed by a Failed Attempt
- **Decision:** If a shipment has a `DELIVERED` status followed chronologically by a failed attempt, it is treated as a conflicting tracking history and **escalated to support** rather than excluded as delivered.
- **Affected rows:** `SF2002` (`DELIVERED` on `2026-12-02 18:05`, followed by `CUSTOMER_UNREACHABLE` on `2026-12-03 09:20`) → **escalate to support**.

## 3. Unknown Outcome Values
- **Decision:** Any outcome not explicitly defined in the standard failure rules is not auto-retried; it is **escalated to support**.
- **Affected rows:** `SF2006` (`outcome = LOST_IN_TRANSIT`) → **escalate to support**.

## 4. Malformed Outcome Strings
- **Decision:** Outcome values are normalized using `strip()`, `upper()`, and replacing internal spaces with underscores (`_`) before applying triage rules.
- **Affected rows:** `SF2004` (`outcome = " customer unreachable"`) is normalized to `CUSTOMER_UNREACHABLE` → **retry tomorrow**.

## 5. Missing Hub Values
- **Decision:** Missing/blank `hub` values are replaced with `UNKNOWN` so the shipment remains visible in the triage table and selectable in the hub filter.
- **Affected rows:** `SF2005` (`DAMAGED`, missing `hub`) is assigned `hub = UNKNOWN` → **escalate to support**.

## 6. Exact Duplicate Rows
- **Decision:** Exact duplicate rows are removed before counting attempts so a single logged event is not double-counted against the retry limit.
- **Affected rows:** `SF1001` has two identical rows at `2026-12-01 13:05` (`CUSTOMER_UNREACHABLE`, `BLR-KORA`, `COD`, `0.0`); after deduplication it counts as **1 attempt** → **retry tomorrow**.

## 7. Conflicting Terminal Outcomes (`DAMAGED` vs. `REFUSED`)
- **Decision:** `DAMAGED` takes priority over `REFUSED` because a damaged parcel requires support investigation rather than a standard seller return.
- **Affected rows:** `SF1017` (`REFUSED` on Dec 1, `REFUSED` on Dec 2, `DAMAGED` on Dec 3) → **escalate to support**.

## 8. `ADDRESS_ISSUE` Handling
- **Decision:** `ADDRESS_ISSUE` is treated as retryable (**retry tomorrow**), subject to the 4-total-attempt cap; once exhausted, it moves to **return to seller**.
- **Affected rows:** `SF1013`, `SF1014`, `SF1021` (2 attempts), `SF1026`, `SF1029` (plus `SF1004` and `SF1007`, whose latest attempts are `ADDRESS_ISSUE`) → **retry tomorrow**.

## 9. Multiple Hubs for the Same Shipment
- **Decision:** When a shipment has attempts logged under different hubs across days, the hub from the **latest chronological attempt** is used for display and hub filtering.
- **Affected rows:** `SF1004` (`BLR-WHFD`), `SF1007` (`BLR-WHFD`), `SF1010` (`PNQ-HADP`), `SF1017` (`BLR-WHFD`), `SF1025` (`PNQ-HADP`).

## 10. Already Delivered Shipments
- **Decision:** Shipments whose latest chronological status is `DELIVERED` are excluded from the triage table since no further action is needed.
- **Affected rows:** `SF1002`, `SF1006`, `SF1012`, `SF1015`, `SF1016`, `SF1019`, `SF1020`, `SF1022`, `SF1023`, `SF2003` are excluded. (`SF2002` is *not* excluded per Assumption 2.)

## 11. Payment Mode & COD Amount Anomalies
- **Decision:** `payment_mode` and `cod_amount` are ignored in the triage decision logic. They may be shown for reference, but `COD` rows with `0.0` or mode switches between `COD` and `PREPAID` do not change the next action.
- **Affected rows:**
  - `COD` with `cod_amount = 0.0`: `SF1001`, `SF1003`, `SF1004`, `SF1005`, `SF1018`, `SF1028`.
  - `payment_mode` switching across attempts: `SF1004`, `SF1007`, `SF1008`, `SF1017`, `SF1025`.