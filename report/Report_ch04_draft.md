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

### 4.8 Orders — equivalence partitions

The orders module was designed by Sema Nur Yağçı (`docs/design_orders.md`). Its inputs are the order ID, the SKU, the quantity, the unit price and the initial stock; the pricing flags are passed through to `order_total` and were already covered in Sections 4.2–4.6. Each input was partitioned into valid and invalid classes according to ORD-01 … ORD-09:

| ID | Input | Class | Representative value | Expected result |
|---|---|---|---|---|
| EP-O1 | Order ID | new (unique) | `"O1"`, not yet in `orders` | accepted (if other inputs valid), state PLACED |
| EP-O2 | Order ID | duplicate | `"O1"`, already in `orders` | `ValueError`, stock and orders unchanged |
| EP-O3 | SKU | in inventory | `"A"` | accepted (if other inputs valid) |
| EP-O4 | SKU | unknown | `"UNKNOWN"` | `ValueError`, nothing changes |
| EP-O5 | Quantity | valid: 1 … stock | 3 of 5 | accepted, stock decreases by the quantity |
| EP-O6 | Quantity | invalid: ≤ 0 | 0, −1 | `ValueError`, nothing changes |
| EP-O7 | Quantity | invalid: > stock | 6 of 5 | `ValueError`, nothing changes |
| EP-O8 | Unit price | valid: > 0 | 100 | accepted (if other inputs valid) |
| EP-O9 | Unit price | invalid: ≤ 0 | 0, −1 | `ValueError`, nothing changes |
| EP-O10 | Initial stock | zero | `{"Z": 0}` | every order of quantity ≥ 1 is rejected |
| EP-O11 | Initial stock | positive | `{"A": 5}` | quantities 1 … 5 accepted, more than 5 rejected |

*Table 4.10 — Orders: equivalence partitions.*

The quantity has **two** invalid classes because two different requirements reject it: ORD-03 (a quantity must be positive) and ORD-05 (it may not exceed the available stock). Treating "invalid quantity" as one class would have allowed a single test to cover both rules, and a defect in either check would then go unnoticed. For every invalid class the expected result includes **"nothing changes"**: a rejected order must leave both the stock and the order list exactly as they were (ORD-09), so every negative test also takes a snapshot of the state before the call and compares it afterwards (Section 5.2).

### 4.9 Orders — boundary values

The stock condition `quantity ≤ stock` is the most important boundary of the module. It was tested with concrete pairs of stock and quantity rather than symbolic expressions such as "stock − 1", which are meaningless for a stock of 0:

| ID | Initial stock | Quantity | Unit price | Expected |
|---|---|---|---|---|
| BV-O1 | 0 | 1 | 100 | `ValueError`, nothing changes |
| BV-O2 | 1 | 1 | 100 | valid, stock → 0 |
| BV-O3 | 5 | 4 | 100 | valid, stock → 1 |
| BV-O4 | 5 | 5 | 100 | valid, stock → 0 (**exactly the available stock**) |
| BV-O5 | 5 | 6 | 100 | `ValueError`, nothing changes |
| BV-O6 | 5 | 1 | 100 | valid (lowest valid quantity) |
| BV-O7 | 5 | 0 | 100 | `ValueError` |
| BV-O8 | 5 | −1 | 100 | `ValueError` |
| BV-O9 | 5 | 1 | 1 | valid (lowest valid price) |
| BV-O10 | 5 | 1 | 0 | `ValueError` |
| BV-O11 | 5 | 1 | −1 | `ValueError` |

*Table 4.11 — Orders: boundary values.*

BV-O3, BV-O4 and BV-O5 are the classic three-point boundary (just inside, on, just outside) around "quantity = stock". BV-O1 and BV-O2 repeat the on-point case for the smallest stocks, where an off-by-one error is easiest to miss: with stock 1, ordering the only item must be allowed. The quantity boundary at 0/1 (BV-O6, BV-O7, BV-O8) and the price boundary at 0/1 (BV-O9, BV-O10, BV-O11) follow the same pattern. BV-O2 and BV-O4 later exposed defect D5 (Chapter 6).

### 4.10 Order lifecycle — state-transition table and diagram

An order has three states, PLACED, SHIPPED and CANCELLED, plus the pseudo-state "none" for an order ID that does not exist yet. The events are `place` (with the same ID), `ship` and `cancel`. LC-01 … LC-05 allow only two transitions out of PLACED; every other combination must be rejected without any change. To make sure that no combination was forgotten, **every state × event cell** was turned into a test case:

| ID | Current state | Event | Expected |
|---|---|---|---|
| ST-01 | none (unknown ID) | place (valid) | → PLACED, stock −= quantity, total stored |
| ST-02 | none (unknown ID) | ship | `KeyError`, nothing changes |
| ST-03 | none (unknown ID) | cancel | `KeyError`, nothing changes |
| ST-04 | PLACED | place (same ID) | `ValueError` (duplicate), nothing changes |
| ST-05 | PLACED | ship | → SHIPPED, stock unchanged |
| ST-06 | PLACED | cancel | → CANCELLED, stock += quantity |
| ST-07 | SHIPPED | place (same ID) | `ValueError`, nothing changes |
| ST-08 | SHIPPED | ship | `ValueError`, state and stock unchanged |
| ST-09 | SHIPPED | cancel | `ValueError`, state and stock unchanged |
| ST-10 | CANCELLED | place (same ID) | `ValueError`, nothing changes |
| ST-11 | CANCELLED | ship | `ValueError`, state and stock unchanged |
| ST-12 | CANCELLED | cancel | `ValueError`, state and stock unchanged (no second restore) |

*Table 4.12 — State-transition table: 4 states × 3 events = 12 cells.*

![State diagram of an order](docs/state_diagram.png)

*Figure 4.1 — State diagram of an order (`docs/state_diagram.png`, rendered from the Mermaid source in `docs/design_orders.md`). Only `place`, `ship` from PLACED and `cancel` from PLACED change the state; every other event leaves the order where it is and raises an exception.*

A state diagram shows only the transitions that exist; the table also lists the ones that must **not** exist. Nine of the twelve cells are invalid transitions, and these are where defects hide: the original `cancel` checked only "already cancelled" (ST-12) and forgot "already shipped" (ST-09), which became defect D6. A test suite built from the diagram's arrows alone would have tested ST-01, ST-05 and ST-06 and missed it.

### 4.11 Order lifecycle — sequences

Single transitions cannot reveal errors that depend on the history of an order, such as restoring the stock twice. Five multi-step sequences were therefore designed, each starting from stock A = 5:

| ID | Steps | Expected after each step |
|---|---|---|
| SQ-1 | place O1 (qty 2) → cancel O1 → cancel O1 | stock 3 → stock 5, CANCELLED → `ValueError`, stock stays 5 (restored exactly once) |
| SQ-2 | place O1 (qty 2) → ship O1 → cancel O1 | stock 3 → SHIPPED, stock 3 → `ValueError`, state and stock unchanged |
| SQ-3 | place O1 (qty 2) → cancel O1 → ship O1 | stock 3 → CANCELLED, stock 5 → `ValueError`, state and stock unchanged |
| SQ-4 | place O1 (qty 2) → place O2 (qty 1) → cancel O1 | stock 3 → 2 → 4: only O1's quantity returns; O1 CANCELLED, O2 still PLACED |
| SQ-5 | place O1 (qty 2) → ship O1 → place O2 (qty 2) | stock 3 → 3 (shipping does not change stock) → 1; O1 SHIPPED, O2 PLACED |

*Table 4.13 — Transition sequences.*

SQ-1 checks that a repeated cancel cannot return the same goods twice; SQ-2 is the end-to-end form of ST-09 and failed together with it on the original code; SQ-4 checks that cancelling one order does not affect another; SQ-5 checks that a shipped order keeps its stock deducted.

### 4.12 Orders — expected stored totals

A valid order stores the result of `order_total(quantity × unit_price, premium, coupon, express)` (ORD-08). Four expected values were calculated by hand from the pricing requirements, one per pricing rule that an order can trigger:

| ID | Order | Subtotal | Rate | Discount | Shipping | Expected total |
|---|---|---|---|---|---|---|
| EV-O1 | qty 2 × 1,000, no flags | 2,000 | 0 % | 0 | 1,000 | 2,000 − 0 + 1,000 = **3,000** |
| EV-O2 | qty 2 × 1,000, premium | 2,000 | 10 % | 200 | 500 | 2,000 − 200 + 500 = **2,300** |
| EV-O3 | qty 2 × 1,000, coupon | 2,000 | 5 % | 100 | 1,000 | 2,000 − 100 + 1,000 = **2,900** |
| EV-O4 | qty 3 × 5,000, no flags | 15,000 | 0 % | 0 | 0 | 15,000 − 0 + 0 = **15,000** |

*Table 4.14 — Orders: expected stored totals (all with status PLACED).*

These cases check the integration of the two modules: that `place` passes the correct subtotal and flags to `order_total` and stores the result unchanged.

### 4.13 Summary of the orders test cases

| Test file | Design items | Test cases |
|---|---|---|
| `tests/test_inventory.py` | EP-O1 … EP-O11, BV-O1 … BV-O11, EV-O1 … EV-O4 | 18 |
| `tests/test_lifecycle.py` | ST-01 … ST-12, SQ-1 … SQ-5 | 17 |
| `tests/test_error_messages.py` (orders part) | ST-02 … ST-04, ST-07 … ST-12, EP-O4, BV-O1, BV-O5, BV-O7, BV-O8, BV-O10, BV-O11 | 16 |

*Table 4.15 — Orders test cases derived from the design. The exception-type file checks only the class of the exception; the behaviour (unchanged state) is checked in the inventory and lifecycle files.*

