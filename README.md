# Order Validator

Validate e-commerce orders before fulfilment: catch missing customer data,
bad emails and phone numbers, empty carts, duplicate SKUs, totals that do
not match the items, and unknown statuses — in one pass, with every issue
reported together instead of failing on the first one.

Built by the EhsanLand office. It is a small, dependency-free Python library
plus a single-file offline demo. No customer data is included; all sample
orders in this repository are fictional.

## Why

Orders typed on Persian keyboards often carry Persian or Arabic-Indic
digits in phone and postal-code fields. Many validators reject those orders
even though the data is correct. Order Validator normalises those digits to
Latin digits before checking, so a correct order is not flagged for digit
shape alone — while genuinely wrong numbers still fail.

## Quick start

No dependencies. Python 3.10+.

```bash
python -m order_validator examples/orders.json
```

```text
OK    DEMO-1
FAIL  DEMO-2
      customer.name: [missing_name] Customer name is required.
      customer.email: [invalid_email] Invalid email: 'not-an-email'.
      ...
1/2 orders valid.
```

Exit code is `0` when every order is valid and `1` when any issue is found,
so it drops straight into a CI job or a nightly export check.

As a library:

```python
from order_validator import validate_order, validate_orders

result = validate_order(order_dict)
if not result.is_valid:
    for issue in result.issues:
        print(issue.field, issue.code, issue.message)
```

## Offline demo

Open `demo.html` in any browser. Paste an order as JSON and validate it
locally — nothing is sent or stored.

## What is checked

- `order_id` present; duplicate order IDs flagged across a batch
- Customer name, email shape, phone (10–15 digits, optional `+`, `00`
  prefix accepted, Persian/Arabic digits normalised)
- Shipping city and postal code (5–10 digits, digits normalised)
- At least one item; per item: SKU present and unique in the order,
  positive integer quantity, non-negative unit price
- Currency as a 3-letter uppercase ISO code
- `total` matches the sum of `quantity × unit_price` (1-cent tolerance)
- `status` is one of `pending, paid, shipped, delivered, cancelled, refunded`
- `created_at`, when present, is an ISO date

## Tests

```bash
python -m unittest discover -s tests -v
```

32 tests cover the rules above, including Persian-digit phone/postal
normalisation and duplicate detection.

## Scope and honesty

This is a validation helper, not a full order-management system: it does
not check stock, payment-gateway state, address deliverability, or tax.
Rules are intentionally explicit and small so they are easy to audit and
adapt.

## Custom work

Need custom rules for your shop (WooCommerce/Shopify exports, Excel/CSV
pipelines, Telegram order alerts, Persian checkout fixes)? The EhsanLand
office builds those as paid custom work. Open an issue describing your
order format and the rules you need.

## License

MIT — see [LICENSE](LICENSE).
