<!--
DRAFT — Chapter 4 (test design), sections 4.1–4.6: method and pricing.
Sections 4.7–4.9 (orders: EP/BVA, state-transition table, sequences) are written from docs/design_orders.md once Sema's design is final.
Source of every table: docs/design_pricing.md (commit 4b86766).
-->

## 4. Test design (Phase A)

### 4.1 Method

The tests were derived systematically from the requirements, not from the implementation. Four black-box techniques were used, each chosen for the kind of rule it tests best:

| Technique | Used for | Why |
|---|---|---|
| Equivalence partitioning (EP) | subtotal ranges, Boolean flags, order inputs | Divides each input domain into classes the requirements treat identically, so one representative per class is enough, and both valid and invalid classes are covered |
| Boundary value analysis (BVA) | the 0, 10,000 and 15,000 subtotal thresholds; quantity, price and stock limits | Off-by-one errors (`>` instead of `≥`) appear only at the boundary itself; testing below / on / above each threshold detects them |
| Decision tables | discount (3 conditions) and shipping (3 conditions) | The rules combine several conditions; a table enumerates every combination, and the reduced table makes the "don't care" conditions explicit and justifiable |
| State-transition testing | order lifecycle (PLACED, SHIPPED, CANCELLED) | Behaviour depends on the current state; a full state × event table covers every valid and every invalid transition |

Every design item has an identifier (prefixes `EP-`, `BV-`, `DT-`, `EV-`, `ST-`, `SQ-`) and every test carries two markers: `@pytest.mark.req(...)` names the requirements it verifies, and `@pytest.mark.design(...)` names the design items it implements. Chapter 5 uses these markers to generate the traceability matrix automatically.

Two rules applied to all expected values:

1. **The requirements are the only oracle.** Every expected value was calculated by hand from the brief, and the arithmetic is shown in the design documents. The implementation was not consulted.
2. **The SUT never computes its own expectation.** For example, a test of `order_total` compares the result with a literal such as `9500`, never with another call to `order_total`. Otherwise a defect would be reproduced in the expectation and could never be detected.

### 4.2 Pricing — equivalence partitions

The pricing requirements define two subtotal thresholds, both inclusive ("at least"): 10,000 cents for the premium discount and 15,000 cents for free shipping. Together with the rule that negative subtotals are invalid, they split the subtotal domain into one invalid and three valid classes.

| ID | Class | Range (cents) | Valid? | Representative | Expected behaviour |
|---|---|---|---|---|---|
| EP-P1 | negative subtotal | subtotal < 0 | invalid | −500 | `ValueError` from all three functions (PR-01) |
| EP-P2 | below discount threshold | 0 ≤ subtotal ≤ 9,999 | valid | 5,000 | premium → 10 %; shipping not free |
| EP-P3 | discount threshold reached, shipping not free | 10,000 ≤ subtotal ≤ 14,999 | valid | 12,000 | premium → 15 %; shipping not free |
| EP-P4 | free-shipping range | subtotal ≥ 15,000 | valid | 20,000 | premium → 15 %; shipping 0 |

*Table 4.1 — Equivalence classes of the subtotal.*

The three Boolean flags each have two classes. Their meaning depends on the other inputs, as the decision tables in Sections 4.4 and 4.5 show:

| ID | Flag | Value | Effect according to the requirements |
|---|---|---|---|
| EP-P5 | premium | True | 15 % / 10 % discount; shipping 500 below 15,000 |
| EP-P6 | premium | False | discount depends only on the coupon; shipping depends on express |
| EP-P7 | coupon | True | 5 % for non-premium customers; no effect for premium customers (PR-07) |
| EP-P8 | coupon | False | 0 % for non-premium customers |
| EP-P9 | express | True | 1,500 for non-premium customers below 15,000; no effect otherwise |
| EP-P10 | express | False | 1,000 for non-premium customers below 15,000 |

*Table 4.2 — Equivalence classes of the Boolean flags.*

Following the scope rule (Section 1.3), invalid *types* (for example a float subtotal or `None` as a flag) are not partitions of the tested domain.

### 4.3 Pricing — boundary values

Each threshold was tested just below, on, and just above its value, using the function the threshold belongs to. Two additional rows check that a threshold has **no** effect where the requirements say it should not apply.

| ID | Subtotal | Boundary | Test case | Expected |
|---|---|---|---|---|
| BV-P1 | −1 | just below the valid domain | each function, all flags False | `ValueError` |
| BV-P2 | 0 | lowest valid value | `discount_rate(0,F,F)`, `shipping_fee(0,F,F)`, `order_total(0,F,F,F)` | 0 %, 1,000, 1,000 |
| BV-P3 | 1 | just above 0 | `discount_rate(1,T,F)`; `order_total(1,T,F,F)` | 10 %; ⌊0.1⌋ = 0, total 501 |
| BV-P4 | 9,999 | just below 10,000 | `discount_rate(9999,T,F)` | 10 % |
| BV-P5 | 10,000 | on 10,000 (inclusive) | `discount_rate(10000,T,F)` | **15 %** |
| BV-P6 | 10,001 | just above 10,000 | `discount_rate(10001,T,F)` | 15 % |
| BV-P7 | 14,999 | just below 15,000 | `shipping_fee(14999,F,F)` | 1,000 |
| BV-P8 | 15,000 | on 15,000 (inclusive) | `shipping_fee(15000,F,F)` | **0** |
| BV-P9 | 15,001 | just above 15,000 | `shipping_fee(15001,F,F)` | 0 |
| BV-P10 | 9,999 / 10,000 | 10,000 must not matter without premium | `discount_rate(s,F,True)` | 5 % for both |
| BV-P11 | 14,999 / 15,000 | 15,000 with express and with premium | `shipping_fee` for (F,T) and (T,F) | 1,500 → 0 and 500 → 0 |

*Table 4.3 — Boundary values for pricing.*

The on-boundary cases BV-P5 and BV-P8 are the most important: "at least 10,000" and "at least 15,000" both mean `≥`. An implementation that uses `>` passes every other value in the table and fails only there. In our runs against the original code, BV-P5 was exactly the case that failed (Chapter 6).

### 4.4 Decision table — discount

**Conditions:** C1 subtotal ≥ 10,000; C2 premium; C3 coupon. **Action:** the discount percentage returned by `discount_rate`. As the brief requires, negative subtotals are handled before the table, as a separate rule:

| ID | Condition | C1 | C2 | C3 | Action |
|---|---|---|---|---|---|
| DT-D0 | subtotal < 0 | – | – | – | raise `ValueError` |

**Complete table.** Three Boolean conditions give 2³ = 8 rules. Each rule has a concrete test input: 12,000 cents when C1 = Y and 5,000 cents when C1 = N, both well away from the boundary so that the rule itself, not the threshold, is tested.

| ID | C1 ≥ 10,000 | C2 premium | C3 coupon | Discount | Requirement | Test subtotal |
|---|---|---|---|---|---|---|
| DT-D1 | Y | Y | Y | 15 % | PR-03, PR-07 | 12,000 |
| DT-D2 | Y | Y | N | 15 % | PR-03 | 12,000 |
| DT-D3 | Y | N | Y | 5 % | PR-05 | 12,000 |
| DT-D4 | Y | N | N | 0 % | PR-06 | 12,000 |
| DT-D5 | N | Y | Y | 10 % | PR-04, PR-07 | 5,000 |
| DT-D6 | N | Y | N | 10 % | PR-04 | 5,000 |
| DT-D7 | N | N | Y | 5 % | PR-05 | 5,000 |
| DT-D8 | N | N | N | 0 % | PR-06 | 5,000 |

*Table 4.4 — Complete decision table for the discount.*

**Reduced table.** Two rules can be merged when they differ in exactly one condition and have the same action; that condition then becomes "–" (don't care).

| ID | C1 ≥ 10,000 | C2 premium | C3 coupon | Discount | Merges |
|---|---|---|---|---|---|
| DT-DR1 | Y | Y | – | 15 % | DT-D1 + DT-D2 |
| DT-DR2 | N | Y | – | 10 % | DT-D5 + DT-D6 |
| DT-DR3 | – | N | Y | 5 % | DT-D3 + DT-D7 |
| DT-DR4 | – | N | N | 0 % | DT-D4 + DT-D8 |

*Table 4.5 — Reduced decision table for the discount.*

**Justification of the reductions:**

- **DT-DR1 and DT-DR2 (coupon = –).** For a premium customer the rules with and without a coupon give the same discount (15 % above the threshold, 10 % below it). This is the "no stacking" requirement PR-07: a coupon adds nothing for a premium customer.
- **DT-DR3 and DT-DR4 (threshold = –).** For a non-premium customer the 10,000 threshold has no effect: PR-05 and PR-06 define the discount only by the coupon. The rules above and below 10,000 therefore have the same action.
- **No further reduction is possible:** the four reduced rules have four different actions.

**Testing policy.** The reduced table has 4 rules, but **all 8 complete rules are tested**. The reduced table states which conditions *should* be irrelevant. Whether the implementation actually ignores them can only be checked by testing both values of each don't-care condition. For example, if a coupon wrongly stacked with the premium discount, DT-D1 and DT-D5 would detect it, while a test of the reduced rule with coupon = N would not.

### 4.5 Decision table — shipping

**Conditions:** C1 subtotal ≥ 15,000; C2 premium; C3 express. **Action:** the fee in cents returned by `shipping_fee`. Negative subtotals again form a separate rule:

| ID | Condition | C1 | C2 | C3 | Action |
|---|---|---|---|---|---|
| DT-S0 | subtotal < 0 | – | – | – | raise `ValueError` |

**Premium together with express.** The brief assigns 500 cents to "premium shipping" and 1,500 cents to "**non-premium** express shipping". The 1,500-cent rule is therefore restricted to non-premium customers, and a premium customer below 15,000 pays 500 cents even when express is selected. This reading decides rule DT-S5 and was recorded before any test was run.

| ID | C1 ≥ 15,000 | C2 premium | C3 express | Fee | Requirement | Test subtotal |
|---|---|---|---|---|---|---|
| DT-S1 | Y | Y | Y | 0 | SH-01 | 20,000 |
| DT-S2 | Y | Y | N | 0 | SH-01 | 20,000 |
| DT-S3 | Y | N | Y | 0 | SH-01 | 20,000 |
| DT-S4 | Y | N | N | 0 | SH-01 | 20,000 |
| DT-S5 | N | Y | Y | 500 | SH-02 | 5,000 |
| DT-S6 | N | Y | N | 500 | SH-02 | 5,000 |
| DT-S7 | N | N | Y | 1,500 | SH-03 | 5,000 |
| DT-S8 | N | N | N | 1,000 | SH-04 | 5,000 |

*Table 4.6 — Complete decision table for shipping.*

| ID | C1 ≥ 15,000 | C2 premium | C3 express | Fee | Merges |
|---|---|---|---|---|---|
| DT-SR1 | Y | – | – | 0 | DT-S1 + DT-S2 + DT-S3 + DT-S4 |
| DT-SR2 | N | Y | – | 500 | DT-S5 + DT-S6 |
| DT-SR3 | N | N | Y | 1,500 | DT-S7 |
| DT-SR4 | N | N | N | 1,000 | DT-S8 |

*Table 4.7 — Reduced decision table for shipping.*

**Justification of the reductions:**

- **DT-SR1 (premium = –, express = –).** SH-01 makes shipping free for every subtotal of at least 15,000, without mentioning either flag; all four rules with C1 = Y have the action 0. The reduction is done in two steps: first DT-S1 + DT-S2 and DT-S3 + DT-S4 (express irrelevant), then the two results (premium irrelevant).
- **DT-SR2 (express = –).** Below 15,000 a premium customer pays 500 with or without express (SH-02 and the reading above).
- **DT-SR3 and DT-SR4 are not reduced.** They differ only in express but have different actions (1,500 vs 1,000), so express matters for non-premium customers below 15,000.
- **No further reduction is possible:** the four reduced rules have four different actions.

All 8 complete rules are tested, for the same reason as for the discount table.

### 4.6 Expected values for the order total

The total combines both tables: `total = subtotal − discount + shipping` (TOT-01), where `discount = ⌊subtotal × rate / 100⌋` (TOT-02) and the shipping fee is decided by the **original** subtotal (TOT-03). The rows were chosen so that a wrong implementation of each rule gives a different total.

| ID | Subtotal | P | C | E | Rate | Discount (floor) | Shipping | Total | Purpose |
|---|---|---|---|---|---|---|---|---|---|
| EV-1 | 0 | F | F | F | 0 % | 0 | 1,000 | **1,000** | zero is valid |
| EV-2 | 0 | T | F | F | 10 % | 0 | 500 | **500** | zero, premium |
| EV-3 | 9,999 | T | F | F | 10 % | 999.9 → **999** | 500 | **9,500** | floor |
| EV-4 | 10,001 | T | F | F | 15 % | 1,500.15 → **1,500** | 500 | **9,001** | floor above threshold |
| EV-5 | 10,003 | T | F | F | 15 % | 1,500.45 → **1,500** | 500 | **9,003** | floor |
| EV-6 | 1,999 | F | T | F | 5 % | 99.95 → **99** | 1,000 | **2,900** | floor with coupon |
| EV-7 | 15,000 | T | F | F | 15 % | 2,250 | **0** | **12,750** | shipping from original subtotal |
| EV-8 | 15,000 | F | T | F | 5 % | 750 | **0** | **14,250** | shipping from original subtotal |
| EV-9 | 14,999 | F | F | T | 0 % | 0 | 1,500 | **16,499** | non-premium express |
| EV-10 | 14,999 | T | F | T | 15 % | 2,249.85 → **2,249** | 500 | **13,250** | premium + express |
| EV-11 | 12,000 | T | T | F | 15 % | 1,800 | 500 | **10,700** | no stacking |
| EV-12 | 20,000 | F | F | T | 0 % | 0 | 0 | **20,000** | express ignored when free |

*Table 4.8 — Expected values for `order_total` (P = premium, C = coupon, E = express).*

What each group of rows would detect:

- **Floor (EV-3 to EV-6, EV-10):** rounding to the nearest cent instead of flooring changes the discount by one cent (EV-3: 1,000 instead of 999), so the total differs by one cent.
- **Original subtotal (EV-7, EV-8):** if shipping were computed on the discounted amount, 12,750 and 14,250 would fall below 15,000. The totals would then be 13,250 (premium shipping 500) and 15,250 (standard shipping 1,000) instead of 12,750 and 14,250.
- **No stacking (EV-11):** a stacked discount of 20 % would give 2,400 instead of 1,800 and a total of 10,100.

### 4.7 Summary of the pricing test cases

| Test function | Design items | Cases |
|---|---|---|
| `test_negative_subtotal_raises_value_error` | EP-P1, BV-P1, DT-D0, DT-S0 | 12 (3 functions × 2 flag settings × 2 values) |
| `test_zero_subtotal_is_valid` | BV-P2, EV-1, EV-2 | 1 (6 assertions) |
| `test_premium_discount_boundaries` | EP-P2, EP-P3, EP-P5, BV-P3…BV-P6 | 6 |
| `test_coupon_discount_ignores_10000_threshold` | EP-P6…EP-P8, BV-P10 | 4 |
| `test_discount_complete_decision_table` | DT-D1…DT-D8, DT-DR1…DT-DR4 | 8 |
| `test_shipping_boundaries` | EP-P4, BV-P7…BV-P9, BV-P11 | 8 |
| `test_shipping_complete_decision_table` | DT-S1…DT-S8, DT-SR1…DT-SR4 | 8 |
| `test_order_total_expected_values` | EV-1…EV-12 | 12 |
| **Total `tests/test_pricing.py`** | | **59** |
| `tests/test_error_messages.py` (exception-type contract, all modules) | EP-P1, BV-P1 and the invalid orders items | 19 |

*Table 4.9 — Pricing test cases derived from the design.*

[[4.8 Orders — equivalence partitions and boundary values · 4.9 State-transition table and diagram · 4.10 Sequences: written from docs/design_orders.md (Sema).]]
