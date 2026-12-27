"""Core order validation rules.

An order is a plain dict, e.g.::

    {
        "order_id": "A-1001",
        "customer": {"name": "Sara Ahmadi", "email": "sara@example.com",
                     "phone": "+989121234567"},
        "shipping": {"city": "Tehran", "postal_code": "1234567890"},
        "items": [{"sku": "BOOK-1", "quantity": 2, "unit_price": 150000}],
        "currency": "IRR",
        "total": 300000,
        "status": "paid",
        "created_at": "2026-12-27",
    }

Persian and Arabic-Indic digits in phone/postal fields are normalised to
Latin digits before checking, so orders typed on a Persian keyboard do not
fail validation for digit shape alone.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Iterable

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
_PHONE_RE = re.compile(r"^\+?\d{10,15}$")
_POSTAL_RE = re.compile(r"^\d{5,10}$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
VALID_STATUSES = {"pending", "paid", "shipped", "delivered", "cancelled", "refunded"}

_DIGIT_MAP = {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
_DIGIT_MAP.update({ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")})


def normalise_digits(value: str) -> str:
    """Convert Persian/Arabic-Indic digits to Latin digits."""
    return value.translate(_DIGIT_MAP)


@dataclass
class Issue:
    field: str
    code: str
    message: str


@dataclass
class ValidationResult:
    order_id: Any
    issues: list[Issue] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.issues

    def codes(self) -> list[str]:
        return [issue.code for issue in self.issues]


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_order(order: Any) -> ValidationResult:
    """Validate one order dict and return every issue found."""
    if not isinstance(order, dict):
        return ValidationResult(None, [Issue("order", "not_a_dict",
                                             "Order must be an object/dict.")])
    result = ValidationResult(order.get("order_id"))
    add = lambda f, c, m: result.issues.append(Issue(f, c, m))  # noqa: E731

    if not str(order.get("order_id") or "").strip():
        add("order_id", "missing_order_id", "order_id is required.")

    customer = order.get("customer")
    if not isinstance(customer, dict):
        add("customer", "missing_customer", "customer object is required.")
        customer = {}
    if not str(customer.get("name") or "").strip():
        add("customer.name", "missing_name", "Customer name is required.")
    email = str(customer.get("email") or "").strip()
    if not _EMAIL_RE.match(email):
        add("customer.email", "invalid_email", f"Invalid email: {email!r}.")
    phone = normalise_digits(str(customer.get("phone") or "")).replace(" ", "").replace("-", "")
    if phone.startswith("00"):
        phone = "+" + phone[2:]
    if not _PHONE_RE.match(phone):
        add("customer.phone", "invalid_phone", "Phone must be 10-15 digits, optional leading +.")

    shipping = order.get("shipping")
    if not isinstance(shipping, dict):
        add("shipping", "missing_shipping", "shipping object is required.")
        shipping = {}
    if not str(shipping.get("city") or "").strip():
        add("shipping.city", "missing_city", "Shipping city is required.")
    postal = normalise_digits(str(shipping.get("postal_code") or "")).replace(" ", "").replace("-", "")
    if not _POSTAL_RE.match(postal):
        add("shipping.postal_code", "invalid_postal_code",
            "Postal code must be 5-10 digits.")

    items = order.get("items")
    computed_total = 0.0
    if not isinstance(items, list) or not items:
        add("items", "empty_items", "Order must contain at least one item.")
        items = []
    seen_skus: set[str] = set()
    for index, item in enumerate(items):
        prefix = f"items[{index}]"
        if not isinstance(item, dict):
            add(prefix, "item_not_a_dict", "Each item must be an object/dict.")
            continue
        sku = str(item.get("sku") or "").strip()
        if not sku:
            add(f"{prefix}.sku", "missing_sku", "Item sku is required.")
        elif sku in seen_skus:
            add(f"{prefix}.sku", "duplicate_sku", f"Duplicate sku in order: {sku}.")
        seen_skus.add(sku)
        quantity = item.get("quantity")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
            add(f"{prefix}.quantity", "invalid_quantity",
                "Quantity must be a positive integer.")
            quantity = 0
        unit_price = item.get("unit_price")
        if not _is_number(unit_price) or unit_price < 0:
            add(f"{prefix}.unit_price", "invalid_unit_price",
                "Unit price must be a non-negative number.")
            unit_price = 0
        computed_total += quantity * float(unit_price)

    currency = str(order.get("currency") or "")
    if not _CURRENCY_RE.match(currency):
        add("currency", "invalid_currency",
            "Currency must be a 3-letter uppercase ISO code, e.g. IRR or USD.")

    total = order.get("total")
    if not _is_number(total) or total < 0:
        add("total", "invalid_total", "Total must be a non-negative number.")
    elif items and abs(float(total) - computed_total) > 0.01:
        add("total", "total_mismatch",
            f"Total {total} does not match items sum {computed_total:g}.")

    status = str(order.get("status") or "")
    if status not in VALID_STATUSES:
        add("status", "invalid_status",
            f"Status must be one of {sorted(VALID_STATUSES)}.")

    created = order.get("created_at")
    if created is not None:
        try:
            date.fromisoformat(str(created)[:10])
        except ValueError:
            add("created_at", "invalid_date", "created_at must be an ISO date (YYYY-MM-DD).")

    return result


def validate_orders(orders: Iterable[Any]) -> list[ValidationResult]:
    """Validate many orders; also flag duplicate order_id values."""
    results: list[ValidationResult] = []
    seen_ids: set[Any] = set()
    for order in orders:
        result = validate_order(order)
        order_id = result.order_id
        if order_id is not None:
            if order_id in seen_ids:
                result.issues.append(Issue("order_id", "duplicate_order_id",
                                           f"Duplicate order_id: {order_id!r}."))
            seen_ids.add(order_id)
        results.append(result)
    return results
