# Requirement catalogue (test oracle)

Source: project brief, section 4 "Authoritative functional requirements".
These IDs are frozen. Every test carries `@pytest.mark.req("<ID>", ...)`.
Do not rename IDs after Phase A starts; add new ones at the end if needed.

**Scope (brief, section 4):** money is integer cents; flags are bool; quantities and prices are int;
order IDs and SKUs are str; initial stock is a non-negative int. Other input types are out of scope,
so no test passes floats, None, strings for numbers, etc.

**Reading of SH-02/SH-03:** below 15,000 a premium customer pays 500 whether or not express is chosen
(the 1,500 rule is explicitly for *non-premium* express). So premium + express + subtotal < 15,000 -> 500.

| ID | Area | Requirement |
|---|---|---|
| PR-01 | Pricing | A negative subtotal raises ValueError (discount_rate, shipping_fee, order_total). |
| PR-02 | Pricing | A subtotal of 0 is valid. |
| PR-03 | Discount | Premium customer, subtotal >= 10,000 cents: 15% discount. |
| PR-04 | Discount | Premium customer, subtotal < 10,000 cents: 10% discount. |
| PR-05 | Discount | Non-premium customer with coupon: 5% discount. |
| PR-06 | Discount | Non-premium customer without coupon: 0% discount. |
| PR-07 | Discount | Premium and coupon discounts do not stack. |
| SH-01 | Shipping | Subtotal >= 15,000 cents: shipping is 0. |
| SH-02 | Shipping | Subtotal < 15,000, premium: shipping is 500 cents. |
| SH-03 | Shipping | Subtotal < 15,000, non-premium, express: shipping is 1,500 cents. |
| SH-04 | Shipping | Subtotal < 15,000, non-premium, not express: shipping is 1,000 cents. |
| TOT-01 | Total | Order total = subtotal - discount + shipping. |
| TOT-02 | Total | The discount amount is rounded down (floor) to whole cents. |
| TOT-03 | Total | Shipping eligibility is based on the original subtotal (before discount). |
| ORD-01 | Order | A new order needs a unique order ID; a duplicate raises ValueError. |
| ORD-02 | Order | The SKU must exist; an unknown SKU raises ValueError. |
| ORD-03 | Order | Quantity must be positive; 0 or negative raises ValueError. |
| ORD-04 | Order | Unit price must be positive; 0 or negative raises ValueError. |
| ORD-05 | Order | Stock must be sufficient; ordering exactly the available stock is allowed. |
| ORD-06 | Order | An invalid order raises ValueError and changes neither inventory nor orders. |
| ORD-07 | Order | A valid order decreases stock by its quantity. |
| ORD-08 | Order | A valid order stores its calculated total. |
| ORD-09 | Order | A valid order enters PLACED status. |
| LC-01 | Lifecycle | Only PLACED orders can be shipped or cancelled. |
| LC-02 | Lifecycle | Ship: PLACED -> SHIPPED, stock unchanged. |
| LC-03 | Lifecycle | Cancel: PLACED -> CANCELLED, reserved stock restored exactly once. |
| LC-04 | Lifecycle | SHIPPED and CANCELLED are terminal; an invalid transition raises ValueError and changes neither state nor inventory. |
| LC-05 | Lifecycle | Shipping or cancelling an unknown order ID raises KeyError. |
