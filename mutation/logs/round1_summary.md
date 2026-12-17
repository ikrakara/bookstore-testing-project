# Mutation round1

Baseline commit `17875dee52770caede616fc406aab11c949afee9`, 10 mutants, timeout 60s.
Score = killed / (killed + non-equivalent survived) x 100; equivalent, invalid, timeout excluded.

| Suite | Killed | Survived | Equivalent | Invalid | Timeout | Not applied | Score |
|---|---|---|---|---|---|---|---|
| starter | 1 | 9 | 0 | 0 | 0 | 0 | 1/10 = 10.0% |
| expanded | 9 | 1 | 0 | 0 | 0 | 0 | 9/10 = 90.0% |

| ID | Location | Operator | Original -> Mutated | Starter | Expanded | Killed by (expanded) |
|---|---|---|---|---|---|---|
| M19 | bookstore/orders.py:12 | relational | `quantity <= 0` -> `quantity < 0` | survived | killed | `tests/test_error_messages.py::test_invalid_call_raises_specified_exception[place_qty_zero]`<br>`tests/test_inventory.py::test_place_invalid_quantity_rejected[qty_zero]` |
| M20 | bookstore/orders.py:12 | relational | `unit_price <= 0` -> `unit_price < 0` | survived | killed | `tests/test_error_messages.py::test_invalid_call_raises_specified_exception[place_price_zero]`<br>`tests/test_inventory.py::test_place_invalid_unit_price_rejected[price_zero]` |
| M21 | bookstore/orders.py:14 | relational | `quantity > self.stock[sku]` -> `quantity >= self.stock[sku]` | survived | killed | `tests/test_inventory.py::test_place_exact_stock_of_one_accepted`<br>`tests/test_inventory.py::test_place_up_to_available_stock_is_accepted[stock5_qty5_exact]` |
| M22 | bookstore/orders.py:17 | arithmetic | `self.stock[sku] -= quantity` -> `self.stock[sku] += quantity` | killed | killed | `tests/test_inventory.py::test_place_valid_order_decreases_stock_and_sets_placed`<br>`tests/test_inventory.py::test_place_exact_stock_of_one_accepted`<br>`tests/test_inventory.py::test_place_up_to_available_stock_is_accepted[stock5_qty4]`<br>`tests/test_inventory.py::test_place_up_to_available_stock_is_accepted[stock5_qty5_exact]`<br>`tests/test_inventory.py::test_place_minimum_valid_quantity_accepted`<br>+8 more |
| M23 | bookstore/orders.py:24 | relational | `order['status'] != 'PLACED'` -> `order['status'] == 'PLACED'` | survived | killed | `tests/test_error_messages.py::test_invalid_call_raises_specified_exception[place_same_id_after_ship]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[ship_shipped]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[cancel_shipped]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[ship_cancelled]`<br>`tests/test_lifecycle.py::test_st05_ship_placed_transitions_to_shipped`<br>+7 more |
| M24 | bookstore/orders.py:30 | relational | `order['status'] != 'PLACED'` -> `order['status'] == 'PLACED'` | survived | killed | `tests/test_error_messages.py::test_invalid_call_raises_specified_exception[place_same_id_after_cancel]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[cancel_shipped]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[ship_cancelled]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[cancel_cancelled]`<br>`tests/test_lifecycle.py::test_st06_cancel_placed_restores_stock`<br>+8 more |
| M25 | bookstore/orders.py:32 | arithmetic | `self.stock[order['sku']] += order['quantity']` -> `self.stock[order['sku']] -= order['quantity']` | survived | killed | `tests/test_lifecycle.py::test_st06_cancel_placed_restores_stock`<br>`tests/test_lifecycle.py::test_sq1_double_cancel_restores_stock_once`<br>`tests/test_lifecycle.py::test_sq4_two_orders_cancel_one_restores_only_its_qty` |
| M26 | bookstore/orders.py:12 | boolean | `stock or quantity` -> `stock and quantity` | survived | killed | `tests/test_error_messages.py::test_invalid_call_raises_specified_exception[place_unknown_sku]`<br>`tests/test_error_messages.py::test_invalid_call_raises_specified_exception[place_qty_zero]`<br>`tests/test_inventory.py::test_place_unknown_sku_rejected`<br>`tests/test_inventory.py::test_place_invalid_quantity_rejected[qty_zero]` |
| M27 | bookstore/orders.py:33 | constant | `'CANCELLED'` -> `'SHIPPED'` | survived | killed | `tests/test_lifecycle.py::test_st06_cancel_placed_restores_stock`<br>`tests/test_lifecycle.py::test_sq1_double_cancel_restores_stock_once`<br>`tests/test_lifecycle.py::test_sq4_two_orders_cancel_one_restores_only_its_qty` |
| M28 | bookstore/orders.py:12 | relational | `quantity <= 0` -> `quantity < 1` | survived | survived |  |

Non-equivalent survivors (need a targeted test or an equivalence argument): M28
