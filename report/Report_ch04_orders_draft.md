# 4. Test Design — Orders Module (`bookstore/orders.py`)

This section presents the test design artifacts for the `orders` module based on `docs/design_orders.md`. Under the domain scope rule, monetary values are integer cents, flags are `bool`, quantities and prices are `int`, order IDs and SKUs are `str`, and initial stock is a non-negative `int` (other input types are out of scope).

## 4.8 Equivalence Partitioning (EP) and Boundary Value Analysis (BVA)

### Equivalence Partitions (`EP-O1` … `EP-O11`)

Equivalence partitions group `Bookstore.place` inputs into valid behavior partitions and invalid/error partitions that must reject the order with `ValueError` while leaving `stock` and `orders` unchanged.

| ID | Input / Condition | Class | Representative Value | Expected Result |
|---|---|---|---|---|
| EP-O1 | Order ID | New (unique) | `"O1"` (not in orders) | Accepted (if other inputs valid), enters `PLACED` |
| EP-O2 | Order ID | Duplicate (already exists) | `"O1"` (already in orders) | `ValueError`, stock and orders unchanged |
| EP-O3 | SKU | Existing in inventory | `"A"` (in stock) | Accepted (if other inputs valid) |
| EP-O4 | SKU | Unknown (not in inventory) | `"UNKNOWN"` | `ValueError`, stock and orders unchanged |
| EP-O5 | Quantity | Valid range `1 … stock` | `qty = 3` when `stock = 5` | Accepted, stock decreases by `qty` |
| EP-O6 | Quantity | Invalid `qty <= 0` | `qty = 0`, `qty = -1` | `ValueError`, stock and orders unchanged |
| EP-O7 | Quantity | Invalid `qty > stock` | `qty = 6` when `stock = 5` | `ValueError`, stock and orders unchanged |
| EP-O8 | Unit price | Valid `price > 0` | `price = 100` | Accepted (if other inputs valid) |
| EP-O9 | Unit price | Invalid `price <= 0` | `price = 0`, `price = -1` | `ValueError`, stock and orders unchanged |
| EP-O10 | Initial stock | Zero (`stock = 0`) | `{"Z": 0}` | Ordering `qty >= 1` raises `ValueError`; nothing changes |
| EP-O11 | Initial stock | Positive (`stock > 0`) | `{"A": 5}` | Ordering `1 … 5` succeeds; ordering `> 5` raises `ValueError` |

### Boundary Value Analysis (`BV-O1` … `BV-O11`)

Boundary value cases use concrete integer values around stock, quantity, and unit price limits (avoiding symbolic expressions such as `stock - 1`).

| ID | Initial stock | qty | unit price | Expected |
|---|---|---|---|---|
| BV-O1 | 0 | 1 | 100 | `ValueError`, nothing changes |
| BV-O2 | 1 | 1 | 100 | valid, stock → 0 |
| BV-O3 | 5 | 4 | 100 | valid, stock → 1 |
| BV-O4 | 5 | 5 | 100 | valid, stock → 0 (exactly available — key boundary) |
| BV-O5 | 5 | 6 | 100 | `ValueError`, nothing changes |
| BV-O6 | 5 | 1 | 100 | valid (lowest valid qty) |
| BV-O7 | 5 | 0 | 100 | `ValueError`, nothing changes |
| BV-O8 | 5 | -1 | 100 | `ValueError`, nothing changes |
| BV-O9 | 5 | 1 | 1 | valid (lowest valid price) |
| BV-O10 | 5 | 1 | 0 | `ValueError`, nothing changes |
| BV-O11 | 5 | 1 | -1 | `ValueError`, nothing changes |

## 4.9 State-Transition Table and Diagram

### State-Transition Table (`ST-01` … `ST-12`)

The order lifecycle covers creation into `PLACED`, transition to `SHIPPED` or `CANCELLED`, and rejection of invalid transitions or unknown order IDs (`KeyError` for unknown IDs on `ship`/`cancel`; `ValueError` for invalid state transitions or duplicate order IDs).

| ID | Current state | Event | Expected |
|---|---|---|---|
| ST-01 | none (ID unknown) | `place` (valid) | → `PLACED`, `stock -= qty`, total stored |
| ST-02 | none (ID unknown) | `ship` | `KeyError`, nothing changes |
| ST-03 | none (ID unknown) | `cancel` | `KeyError`, nothing changes |
| ST-04 | `PLACED` | `place` (same ID) | `ValueError` (duplicate), nothing changes |
| ST-05 | `PLACED` | `ship` | → `SHIPPED`, stock unchanged |
| ST-06 | `PLACED` | `cancel` | → `CANCELLED`, `stock += qty` |
| ST-07 | `SHIPPED` | `place` (same ID) | `ValueError`, nothing changes |
| ST-08 | `SHIPPED` | `ship` | `ValueError`, state and stock unchanged |
| ST-09 | `SHIPPED` | `cancel` | `ValueError`, state and stock unchanged |
| ST-10 | `CANCELLED` | `place` (same ID) | `ValueError`, nothing changes |
| ST-11 | `CANCELLED` | `ship` | `ValueError`, state and stock unchanged |
| ST-12 | `CANCELLED` | `cancel` | `ValueError`, state and stock unchanged (no second restore) |

### State Diagram

The rendered diagram asset in the repository is `docs/state_diagram.png`, corresponding to the lifecycle below:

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