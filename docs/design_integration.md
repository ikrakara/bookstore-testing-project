# Integration — targeted test design (mutation round 3)

Owner: İkranur Kara
Oracle: docs/requirements.md (ORD-08, SH-03, TOT-01, TOT-03).

## 1. Why this file exists

Rounds 1 and 2 of the mutation experiment mutated the decisions inside `pricing.py` and `orders.py`. Round 3 added four mutants on the **interface between the two modules** (the arguments that `Bookstore.place` passes to `order_total`, the status written by `ship`, and the subtotal that `order_total` passes to `shipping_fee`). Mutant M29 (`place` passes `express=False` instead of the caller's flag) survived the 115-test suite: no orders test placed an express order. M29 is not equivalent: an express order of 2,000 cents must store 3,500, the mutant stores 3,000. The design item below was derived from this gap.

## 2. Expected stored total for an express order

| ID | Order | Subtotal | Rate | Discount | Shipping | Expected total | Expected status | Requirements |
|---|---|---|---|---|---|---|---|---|
| EV-I1 | A, qty 2, price 1,000, express (not premium, no coupon) | 2,000 | 0 % | 0 | 1,500 (non-premium express, below 15,000) | 2,000 − 0 + 1,500 = **3,500** | PLACED | ORD-08, SH-03, TOT-01 |

## 3. Design item → test mapping

| Design ID | Test |
|---|---|
| EV-I1 | `tests/test_integration.py::test_place_express_order_stores_express_shipping` |
