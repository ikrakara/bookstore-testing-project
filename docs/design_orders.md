# Inventory and Order Lifecycle — Test Design

Owner: Sema Nur Yağçı  
Oracle: docs/requirements.md and project brief §4 (Authoritative functional requirements).  
Scope rule: money is integer cents, flags are bool, quantities and prices are int, order IDs and SKUs are str, initial stock is a non-negative int. Other input types are out of scope.

---

## 1. Equivalence Partitions (EP-O1 … EP-O11)

| ID | Input / Condition | Class | Representative Value | Expected Result |
|---|---|---|---|---|
| EP-O1 | Order ID | New (unique) | "O1" (not in orders) | Accepted (if other inputs valid), enters PLACED |
| EP-O2 | Order ID | Duplicate (already exists) | "O1" (already in orders) | ValueError, stock and orders unchanged |
| EP-O3 | SKU | Existing in inventory | "A" (in stock) | Accepted (if other inputs valid) |
| EP-O4 | SKU | Unknown (not in inventory) | "UNKNOWN" | ValueError, stock and orders unchanged |
| EP-O5 | Quantity | Valid range 1 … stock | qty = 3 when stock = 5 | Accepted, stock decreases by qty |
| EP-O6 | Quantity | Invalid qty <= 0 | qty = 0, qty = -1 | ValueError, stock and orders unchanged |
| EP-O7 | Quantity | Invalid qty > stock | qty = 6 when stock = 5 | ValueError, stock and orders unchanged |
| EP-O8 | Unit price | Valid price > 0 | price = 100 | Accepted (if other inputs valid) |
| EP-O9 | Unit price | Invalid price <= 0 | price = 0, price = -1 | ValueError, stock and orders unchanged |
| EP-O10 | Initial stock | Zero (stock = 0) | {"Z": 0} | Ordering qty >= 1 raises ValueError; nothing changes |
| EP-O11 | Initial stock | Positive (stock > 0) | {"A": 5} | Ordering 1 … 5 succeeds; ordering > 5 raises ValueError |

---

## 2. Boundary Value Analysis (BV-O1 … BV-O11)

Concrete pairs (never symbolic stock - 1):

| ID | Initial stock | qty | unit price | Expected |
|---|---|---|---|---|
| BV-O1 | 0 | 1 | 100 | ValueError, nothing changes |
| BV-O2 | 1 | 1 | 100 | valid, stock → 0 |
| BV-O3 | 5 | 4 | 100 | valid, stock → 1 |
| BV-O4 | 5 | 5 | 100 | valid, stock → 0 (exactly available — key boundary) |
| BV-O5 | 5 | 6 | 100 | ValueError, nothing changes |
| BV-O6 | 5 | 1 | 100 | valid (lowest valid qty) |
| BV-O7 | 5 | 0 | 100 | ValueError, nothing changes |
| BV-O8 | 5 | -1 | 100 | ValueError, nothing changes |
| BV-O9 | 5 | 1 | 1 | valid (lowest valid price) |
| BV-O10 | 5 | 1 | 0 | ValueError, nothing changes |
| BV-O11 | 5 | 1 | -1 | ValueError, nothing changes |

---

## 3. State-Transition Table (ST-01 … ST-12)

Every state × event cell, including invalid transitions and unknown IDs:

| ID | Current state | Event | Expected |
|---|---|---|---|
| ST-01 | none (ID unknown) | place (valid) | → PLACED, stock -= qty, total stored |
| ST-02 | none (ID unknown) | ship | KeyError, nothing changes |
| ST-03 | none (ID unknown) | cancel | KeyError, nothing changes |
| ST-04 | PLACED | place (same ID) | ValueError (duplicate), nothing changes |
| ST-05 | PLACED | ship | → SHIPPED, stock unchanged |
| ST-06 | PLACED | cancel | → CANCELLED, stock += qty |
| ST-07 | SHIPPED | place (same ID) | ValueError, nothing changes |
| ST-08 | SHIPPED | ship | ValueError, state and stock unchanged |
| ST-09 | SHIPPED | cancel | ValueError, state and stock unchanged |
| ST-10 | CANCELLED | place (same ID) | ValueError, nothing changes |
| ST-11 | CANCELLED | ship | ValueError, state and stock unchanged |
| ST-12 | CANCELLED | cancel | ValueError, state and stock unchanged (no second restore) |

### State Diagram (Mermaid)

The rendered diagram is `docs/state_diagram.png`.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> PLACED: place(valid) / stock -= qty
    PLACED --> SHIPPED: ship / stock unchanged
    PLACED --> CANCELLED: cancel / stock += qty
    PLACED --> PLACED: place(same ID) / ValueError
    SHIPPED --> SHIPPED: ship, cancel, place(same ID) / ValueError
    CANCELLED --> CANCELLED: ship, cancel, place(same ID) / ValueError
    note left of PLACED
        ship or cancel with an unknown
        order ID raises KeyError and
        changes nothing (ST-02, ST-03)
    end note
```

---

## 4. Transition Sequences (SQ-1 … SQ-5)

Multi-step scenarios that check behaviour depending on the history of an order. Initial stock A = 5.

| ID | Steps | Expected after each step |
|---|---|---|
| SQ-1 | place O1 (A, qty 2) → cancel O1 → cancel O1 | stock 3 → stock 5, CANCELLED → ValueError, stock stays 5 (restored exactly once) |
| SQ-2 | place O1 (A, qty 2) → ship O1 → cancel O1 | stock 3 → SHIPPED, stock 3 → ValueError, state and stock unchanged |
| SQ-3 | place O1 (A, qty 2) → cancel O1 → ship O1 | stock 3 → CANCELLED, stock 5 → ValueError, state and stock unchanged |
| SQ-4 | place O1 (A, qty 2) → place O2 (A, qty 1) → cancel O1 | stock 3 → stock 2 → stock 4 (only O1's quantity returns); O1 CANCELLED, O2 still PLACED |
| SQ-5 | place O1 (A, qty 2) → ship O1 → place O2 (A, qty 2) | stock 3 → stock 3 (ship does not change stock) → stock 1; O1 SHIPPED, O2 PLACED |

---

## 5. Expected Stored Totals (EV-O1 … EV-O4)

A valid order stores `order_total(quantity × unit_price, premium, coupon, express)` (ORD-08). Expected values are calculated by hand from the pricing requirements (subtotal − ⌊subtotal × rate / 100⌋ + shipping, shipping from the original subtotal).

| ID | Order | Subtotal | Rate | Discount | Shipping | Expected total | Expected status |
|---|---|---|---|---|---|---|---|
| EV-O1 | A, qty 2, price 1,000, no flags | 2,000 | 0 % | 0 | 1,000 | 2,000 − 0 + 1,000 = **3,000** | PLACED |
| EV-O2 | A, qty 2, price 1,000, premium | 2,000 | 10 % | 200 | 500 | 2,000 − 200 + 500 = **2,300** | PLACED |
| EV-O3 | A, qty 2, price 1,000, coupon | 2,000 | 5 % | 100 | 1,000 | 2,000 − 100 + 1,000 = **2,900** | PLACED |
| EV-O4 | A, qty 3, price 5,000, no flags | 15,000 | 0 % | 0 | 0 | 15,000 − 0 + 0 = **15,000** | PLACED |

---

## 6. Design Item → Test Mapping

| Design IDs | Test |
|---|---|
| EP-O1, EP-O3, EP-O5, EP-O8, EP-O11 | `tests/test_inventory.py::test_place_valid_order_decreases_stock_and_sets_placed` |
| EP-O2 | `tests/test_inventory.py::test_place_duplicate_order_id_rejected` |
| EP-O4 | `tests/test_inventory.py::test_place_unknown_sku_rejected` |
| EP-O10, BV-O1 | `tests/test_inventory.py::test_place_from_zero_stock_rejected` |
| BV-O2 | `tests/test_inventory.py::test_place_exact_stock_of_one_accepted` |
| BV-O3, BV-O4 | `tests/test_inventory.py::test_place_up_to_available_stock_is_accepted` |
| EP-O7, BV-O5 | `tests/test_inventory.py::test_place_exceeding_stock_rejected` |
| BV-O6 | `tests/test_inventory.py::test_place_minimum_valid_quantity_accepted` |
| EP-O6, BV-O7, BV-O8 | `tests/test_inventory.py::test_place_invalid_quantity_rejected` |
| BV-O9 | `tests/test_inventory.py::test_place_minimum_valid_price_accepted` |
| EP-O9, BV-O10, BV-O11 | `tests/test_inventory.py::test_place_invalid_unit_price_rejected` |
| EV-O1 … EV-O4 | `tests/test_inventory.py::test_place_stores_expected_total_and_placed_status` |
| ST-01 … ST-12 | `tests/test_lifecycle.py::test_st01_…` … `test_st12_…` (one test per cell) |
| SQ-1 … SQ-5 | `tests/test_lifecycle.py::test_sq1_…` … `test_sq5_…` |
| ST-02 … ST-04, ST-07 … ST-12, EP-O4, BV-O1, BV-O5, BV-O7, BV-O8, BV-O10, BV-O11 | also `tests/test_error_messages.py::test_invalid_call_raises_specified_exception` (exception class only) |
