# Test design — Pricing (`bookstore/pricing.py`)

Owner: İkranur Kara · Requirements: PR-01…PR-07, SH-01…SH-04, TOT-01…TOT-03 (see `docs/requirements.md`)

## 1. Scope, oracle and notation

- **System under test:** `discount_rate(subtotal, premium, coupon)` returns the discount **percentage** (0, 5, 10 or 15); `shipping_fee(subtotal, premium, express)` returns the fee in cents; `order_total(subtotal, premium, coupon, express)` returns the total in cents.
- **Oracle:** the functional requirements of the project brief, §4 only. The implementation was **not** read to derive any expected value. Every expected value below was calculated by hand from the requirements.
- **Input domain (brief §4):** `subtotal` is an integer number of cents; `premium`, `coupon` and `express` are `bool`. Other types (float, `None`, strings) are out of scope and not tested.
- **Thresholds:** two subtotal thresholds split the domain: **10,000** (premium discount 15% vs 10%) and **15,000** (free shipping). Both are inclusive ("at least").
- **Notation:** `Y`/`N` = condition true/false; `–` = don't care (the action is the same for both values); every design item has an ID in the first column, and every test carries `@pytest.mark.design(<ID>)`.

## 2. Equivalence partitioning

### 2.1 Subtotal

| ID | Class | Range (cents) | Valid? | Representative | Expected behaviour |
|---|---|---|---|---|---|
| EP-P1 | negative subtotal | `subtotal < 0` | invalid | −500 | `ValueError` from all three functions (PR-01) |
| EP-P2 | below discount threshold | `0 ≤ subtotal ≤ 9,999` | valid | 5,000 | premium → 10%; shipping not free |
| EP-P3 | discount threshold reached, shipping not free | `10,000 ≤ subtotal ≤ 14,999` | valid | 12,000 | premium → 15%; shipping not free |
| EP-P4 | free-shipping range | `subtotal ≥ 15,000` | valid | 20,000 | premium → 15%; shipping 0 |

The two inclusive thresholds create exactly three valid classes. There is no upper bound in the requirements; very large values behave like EP-P4.

### 2.2 Boolean flags

| ID | Flag | Value | Effect according to the requirements |
|---|---|---|---|
| EP-P5 | premium | True | 15% / 10% discount; shipping 500 below 15,000 |
| EP-P6 | premium | False | discount depends only on coupon; shipping depends on express |
| EP-P7 | coupon | True | 5% for non-premium; no effect for premium (no stacking, PR-07) |
| EP-P8 | coupon | False | 0% for non-premium |
| EP-P9 | express | True | 1,500 for non-premium below 15,000; no effect for premium or ≥ 15,000 |
| EP-P10 | express | False | 1,000 for non-premium below 15,000 |

## 3. Boundary value analysis

For each threshold we test the value just below, on, and just above it. The lower edge of the valid domain (0) gets the same treatment.

| ID | subtotal | Boundary | Test case | Expected |
|---|---|---|---|---|
| BV-P1 | −1 | just below valid domain | each function, all flags False | `ValueError` |
| BV-P2 | 0 | lowest valid value | `discount_rate(0, F, F)`, `shipping_fee(0, F, F)`, `order_total(0, F, F, F)` | 0 %, 1,000, 1,000 (PR-02) |
| BV-P3 | 1 | just above 0 | `discount_rate(1, T, F)`; `order_total(1, T, F, F)` | 10 %; discount ⌊0.1⌋ = 0, total 1 + 500 = 501 |
| BV-P4 | 9,999 | just below 10,000 | `discount_rate(9999, T, F)` | 10 % |
| BV-P5 | 10,000 | on 10,000 (inclusive) | `discount_rate(10000, T, F)` | **15 %** ("at least 10,000") |
| BV-P6 | 10,001 | just above 10,000 | `discount_rate(10001, T, F)` | 15 % |
| BV-P7 | 14,999 | just below 15,000 | `shipping_fee(14999, F, F)` | 1,000 |
| BV-P8 | 15,000 | on 15,000 (inclusive) | `shipping_fee(15000, F, F)` | **0** ("at least 15,000") |
| BV-P9 | 15,001 | just above 15,000 | `shipping_fee(15001, F, F)` | 0 |
| BV-P10 | 9,999 / 10,000 | 10,000 must NOT matter for non-premium | `discount_rate(s, F, True)` for both | 5 % for both |
| BV-P11 | 14,999 / 15,000 | 15,000 boundary with express and premium | `shipping_fee(14999, F, T)`, `shipping_fee(15000, F, T)`, `shipping_fee(14999, T, F)`, `shipping_fee(15000, T, F)` | 1,500, 0, 500, 0 |

## 4. Decision table — discount (`discount_rate`)

Conditions: **C1** `subtotal ≥ 10,000`, **C2** `premium`, **C3** `coupon`. Action: discount percentage. Negative subtotals are handled first, as a separate rule (brief §5).

### 4.1 Negative subtotal (handled separately)

| ID | Condition | C1 | C2 | C3 | Action |
|---|---|---|---|---|---|
| DT-D0 | subtotal < 0 | – | – | – | raise `ValueError` |

### 4.2 Complete table (2³ = 8 rules, subtotal ≥ 0)

| ID | C1 ≥ 10,000 | C2 premium | C3 coupon | Discount | Requirement | Test input (subtotal) |
|---|---|---|---|---|---|---|
| DT-D1 | Y | Y | Y | 15 % | PR-03, PR-07 | 12,000 |
| DT-D2 | Y | Y | N | 15 % | PR-03 | 12,000 |
| DT-D3 | Y | N | Y | 5 % | PR-05 | 12,000 |
| DT-D4 | Y | N | N | 0 % | PR-06 | 12,000 |
| DT-D5 | N | Y | Y | 10 % | PR-04, PR-07 | 5,000 |
| DT-D6 | N | Y | N | 10 % | PR-04 | 5,000 |
| DT-D7 | N | N | Y | 5 % | PR-05 | 5,000 |
| DT-D8 | N | N | N | 0 % | PR-06 | 5,000 |

### 4.3 Reduced table (4 rules)

| ID | C1 ≥ 10,000 | C2 premium | C3 coupon | Discount | Merges |
|---|---|---|---|---|---|
| DT-DR1 | Y | Y | – | 15 % | DT-D1 + DT-D2 |
| DT-DR2 | N | Y | – | 10 % | DT-D5 + DT-D6 |
| DT-DR3 | – | N | Y | 5 % | DT-D3 + DT-D7 |
| DT-DR4 | – | N | N | 0 % | DT-D4 + DT-D8 |

### 4.4 Justification of every reduction

- **DT-DR1 (C3 = –):** DT-D1 and DT-D2 differ only in C3 and have the same action (15 %). The requirement "premium and coupon discounts do not stack" (PR-07) says a coupon adds nothing for a premium customer, so C3 is irrelevant when C2 = Y.
- **DT-DR2 (C3 = –):** DT-D5 and DT-D6 differ only in C3 and both give 10 %, for the same reason (PR-07).
- **DT-DR3 (C1 = –):** DT-D3 and DT-D7 differ only in C1 and both give 5 %. The 10,000 threshold is defined only for premium customers (PR-03/PR-04); the non-premium rule (PR-05) has no threshold.
- **DT-DR4 (C1 = –):** DT-D4 and DT-D8 differ only in C1 and both give 0 %, for the same reason (PR-06).
- **No further reduction is possible:** the four reduced rules have four different actions, so no two of them can be merged.

**Testing policy:** although the reduced table has 4 rules, **all 8 complete rules are tested**. The reduced table states which conditions *should* be irrelevant; only by testing both values of every don't-care condition can we detect an implementation where such a condition wrongly has an effect (e.g. a coupon that stacks with premium).

## 5. Decision table — shipping (`shipping_fee`)

Conditions: **C1** `subtotal ≥ 15,000`, **C2** `premium`, **C3** `express`. Action: fee in cents.

**Interpretation of premium + express:** the brief says "premium shipping costs 500 cents; *non-premium* express shipping costs 1,500 cents; other shipping costs 1,000 cents". The 1,500 rule is explicitly limited to non-premium customers, so a premium customer below 15,000 pays **500 whether or not express is chosen**. This reading is also recorded in `docs/requirements.md`.

### 5.1 Negative subtotal (handled separately)

| ID | Condition | C1 | C2 | C3 | Action |
|---|---|---|---|---|---|
| DT-S0 | subtotal < 0 | – | – | – | raise `ValueError` |

### 5.2 Complete table (8 rules, subtotal ≥ 0)

| ID | C1 ≥ 15,000 | C2 premium | C3 express | Fee | Requirement | Test input (subtotal) |
|---|---|---|---|---|---|---|
| DT-S1 | Y | Y | Y | 0 | SH-01 | 20,000 |
| DT-S2 | Y | Y | N | 0 | SH-01 | 20,000 |
| DT-S3 | Y | N | Y | 0 | SH-01 | 20,000 |
| DT-S4 | Y | N | N | 0 | SH-01 | 20,000 |
| DT-S5 | N | Y | Y | 500 | SH-02 | 5,000 |
| DT-S6 | N | Y | N | 500 | SH-02 | 5,000 |
| DT-S7 | N | N | Y | 1,500 | SH-03 | 5,000 |
| DT-S8 | N | N | N | 1,000 | SH-04 | 5,000 |

### 5.3 Reduced table (4 rules)

| ID | C1 ≥ 15,000 | C2 premium | C3 express | Fee | Merges |
|---|---|---|---|---|---|
| DT-SR1 | Y | – | – | 0 | DT-S1 + DT-S2 + DT-S3 + DT-S4 |
| DT-SR2 | N | Y | – | 500 | DT-S5 + DT-S6 |
| DT-SR3 | N | N | Y | 1,500 | DT-S7 |
| DT-SR4 | N | N | N | 1,000 | DT-S8 |

### 5.4 Justification of every reduction

- **DT-SR1 (C2 = –, C3 = –):** DT-S1…DT-S4 all give 0. SH-01 makes shipping free for any subtotal ≥ 15,000 without mentioning premium or express, so neither flag matters once C1 = Y. (Merging four rules removes two conditions at once: first S1+S2 and S3+S4 on C3, then the two results on C2.)
- **DT-SR2 (C3 = –):** DT-S5 and DT-S6 differ only in C3 and both give 500. SH-02 sets premium shipping to 500, and the 1,500 express rule applies only to non-premium customers (see the interpretation above).
- **DT-SR3 and DT-SR4 cannot be reduced:** they differ only in C3 but have different actions (1,500 vs 1,000), so express matters for non-premium customers below 15,000.
- **No further reduction is possible:** the four reduced rules have four different actions.

**Testing policy:** all 8 complete rules are tested, for the same reason as in §4.

## 6. Expected values for `order_total` (TOT-01, TOT-02, TOT-03)

Formula (TOT-01): `total = subtotal − discount + shipping`, with `discount = ⌊subtotal × rate / 100⌋` (TOT-02, floor to whole cents) and shipping decided by the **original** subtotal (TOT-03). Rates and fees come from §4 and §5.

| ID | subtotal | premium | coupon | express | rate | discount = ⌊subtotal × rate⌋ | shipping | total | Purpose |
|---|---|---|---|---|---|---|---|---|---|
| EV-1 | 0 | F | F | F | 0 % | 0 | 1,000 | 0 − 0 + 1,000 = **1,000** | zero is valid (PR-02) |
| EV-2 | 0 | T | F | F | 10 % | 0 | 500 | **500** | zero, premium |
| EV-3 | 9,999 | T | F | F | 10 % | 999.9 → **999** | 500 | 9,999 − 999 + 500 = **9,500** | floor (TOT-02) |
| EV-4 | 10,001 | T | F | F | 15 % | 1,500.15 → **1,500** | 500 | 10,001 − 1,500 + 500 = **9,001** | floor just above threshold |
| EV-5 | 10,003 | T | F | F | 15 % | 1,500.45 → **1,500** | 500 | 10,003 − 1,500 + 500 = **9,003** | floor |
| EV-6 | 1,999 | F | T | F | 5 % | 99.95 → **99** | 1,000 | 1,999 − 99 + 1,000 = **2,900** | floor with coupon |
| EV-7 | 15,000 | T | F | F | 15 % | 2,250 | **0** | 15,000 − 2,250 + 0 = **12,750** | TOT-03: free shipping although 12,750 < 15,000 |
| EV-8 | 15,000 | F | T | F | 5 % | 750 | **0** | 15,000 − 750 + 0 = **14,250** | TOT-03 with coupon |
| EV-9 | 14,999 | F | F | T | 0 % | 0 | 1,500 | 14,999 + 1,500 = **16,499** | non-premium express just below 15,000 |
| EV-10 | 14,999 | T | F | T | 15 % | 2,249.85 → **2,249** | 500 | 14,999 − 2,249 + 500 = **13,250** | premium + express → 500 |
| EV-11 | 12,000 | T | T | F | 15 % | 1,800 | 500 | 12,000 − 1,800 + 500 = **10,700** | no stacking in the total (PR-07) |
| EV-12 | 20,000 | F | F | T | 0 % | 0 | 0 | **20,000** | express ignored when shipping is free |

Checks: EV-7 and EV-8 would give a different total if shipping were computed on the discounted amount (12,750 → 500 and 14,250 → 1,000), so they distinguish TOT-03 from the wrong reading. EV-3 to EV-6 and EV-10 would differ by one cent under rounding instead of flooring (EV-3: 1,000 instead of 999).

## 7. Exception-type contract (`tests/test_error_messages.py`)

Every in-scope invalid call in the public API must raise the exception class the requirements name. That file checks the **class only**; the orders test files (Sema) check that nothing changed after the error.

| Call | Expected | Design items |
|---|---|---|
| `discount_rate(-1, …)`, `shipping_fee(-1, …)`, `order_total(-1, …)` | `ValueError` | EP-P1, BV-P1 |
| `place` with duplicate ID / unknown SKU / qty 0, −1 / price 0, −1 / stock 0 / qty > stock | `ValueError` | ST-04, EP-O4, BV-O7, BV-O8, BV-O10, BV-O11, BV-O1, BV-O5 |
| `ship` / `cancel` with unknown ID | `KeyError` | ST-02, ST-03 |
| `place` with an existing ID after ship / after cancel | `ValueError` | ST-07, ST-10 |
| `ship` / `cancel` from SHIPPED; `ship` / `cancel` from CANCELLED | `ValueError` | ST-08, ST-09, ST-11, ST-12 |

(`ST-`, `BV-O` and `EP-O` IDs are defined in `docs/design_orders.md`.)

## 8. Design item → test mapping

| Design IDs | Test (`tests/test_pricing.py` unless stated) |
|---|---|
| EP-P1, BV-P1, DT-D0, DT-S0 | `test_negative_subtotal_raises_value_error` |
| BV-P2, EV-1, EV-2 | `test_zero_subtotal_is_valid` |
| EP-P2, EP-P3, EP-P5, BV-P3, BV-P4, BV-P5, BV-P6 | `test_premium_discount_boundaries` |
| EP-P6, EP-P7, BV-P10 | `test_coupon_discount_ignores_10000_threshold` |
| DT-D1…DT-D8, DT-DR1…DT-DR4, EP-P5…EP-P8 | `test_discount_complete_decision_table` |
| EP-P4, BV-P7, BV-P8, BV-P9, BV-P11 | `test_shipping_boundaries` |
| DT-S1…DT-S8, DT-SR1…DT-SR4, EP-P9, EP-P10 | `test_shipping_complete_decision_table` |
| EV-1…EV-12 | `test_order_total_expected_values` |
| EP-P1, BV-P1 and the orders items in §7 | `tests/test_error_messages.py::test_invalid_call_raises_specified_exception` |
