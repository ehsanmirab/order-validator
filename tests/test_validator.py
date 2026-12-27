import copy
import unittest

from order_validator import validate_order, validate_orders
from order_validator.validator import normalise_digits


def valid_order():
    return {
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


class TestValidateOrder(unittest.TestCase):
    def codes(self, order):
        return validate_order(order).codes()

    def test_valid_order_passes(self):
        self.assertTrue(validate_order(valid_order()).is_valid)

    def test_not_a_dict(self):
        self.assertIn("not_a_dict", self.codes("nope"))

    def test_missing_order_id(self):
        order = valid_order(); order["order_id"] = "  "
        self.assertIn("missing_order_id", self.codes(order))

    def test_missing_customer(self):
        order = valid_order(); del order["customer"]
        self.assertIn("missing_customer", self.codes(order))

    def test_missing_name(self):
        order = valid_order(); order["customer"]["name"] = ""
        self.assertIn("missing_name", self.codes(order))

    def test_invalid_email(self):
        order = valid_order(); order["customer"]["email"] = "sara@"
        self.assertIn("invalid_email", self.codes(order))

    def test_invalid_phone_short(self):
        order = valid_order(); order["customer"]["phone"] = "0912"
        self.assertIn("invalid_phone", self.codes(order))

    def test_phone_with_spaces_and_dashes(self):
        order = valid_order(); order["customer"]["phone"] = "+98 912-123-4567"
        self.assertTrue(validate_order(order).is_valid)

    def test_phone_00_prefix(self):
        order = valid_order(); order["customer"]["phone"] = "00989121234567"
        self.assertTrue(validate_order(order).is_valid)

    def test_persian_digits_phone_and_postal(self):
        order = valid_order()
        order["customer"]["phone"] = "۰۹۱۲۱۲۳۴۵۶۷"
        order["shipping"]["postal_code"] = "۱۲۳۴۵۶۷۸۹۰"
        self.assertTrue(validate_order(order).is_valid)

    def test_missing_shipping(self):
        order = valid_order(); del order["shipping"]
        self.assertIn("missing_shipping", self.codes(order))

    def test_missing_city(self):
        order = valid_order(); order["shipping"]["city"] = ""
        self.assertIn("missing_city", self.codes(order))

    def test_invalid_postal_code(self):
        order = valid_order(); order["shipping"]["postal_code"] = "12A"
        self.assertIn("invalid_postal_code", self.codes(order))

    def test_empty_items(self):
        order = valid_order(); order["items"] = []
        self.assertIn("empty_items", self.codes(order))

    def test_item_not_a_dict(self):
        order = valid_order(); order["items"] = ["BOOK-1"]
        self.assertIn("item_not_a_dict", self.codes(order))

    def test_missing_sku(self):
        order = valid_order(); order["items"][0]["sku"] = ""
        self.assertIn("missing_sku", self.codes(order))

    def test_duplicate_sku(self):
        order = valid_order()
        order["items"].append({"sku": "BOOK-1", "quantity": 1, "unit_price": 0})
        self.assertIn("duplicate_sku", self.codes(order))

    def test_invalid_quantity_zero(self):
        order = valid_order(); order["items"][0]["quantity"] = 0
        self.assertIn("invalid_quantity", self.codes(order))

    def test_invalid_quantity_bool(self):
        order = valid_order(); order["items"][0]["quantity"] = True
        self.assertIn("invalid_quantity", self.codes(order))

    def test_negative_unit_price(self):
        order = valid_order(); order["items"][0]["unit_price"] = -5
        self.assertIn("invalid_unit_price", self.codes(order))

    def test_free_item_allowed(self):
        order = valid_order()
        order["items"] = [{"sku": "GIFT", "quantity": 1, "unit_price": 0}]
        order["total"] = 0
        self.assertTrue(validate_order(order).is_valid)

    def test_invalid_currency_lowercase(self):
        order = valid_order(); order["currency"] = "irr"
        self.assertIn("invalid_currency", self.codes(order))

    def test_total_mismatch(self):
        order = valid_order(); order["total"] = 299999
        self.assertIn("total_mismatch", self.codes(order))

    def test_total_within_cent_tolerance(self):
        order = valid_order(); order["total"] = 300000.005
        self.assertTrue(validate_order(order).is_valid)

    def test_invalid_total_type(self):
        order = valid_order(); order["total"] = "300000"
        self.assertIn("invalid_total", self.codes(order))

    def test_invalid_status(self):
        order = valid_order(); order["status"] = "done"
        self.assertIn("invalid_status", self.codes(order))

    def test_invalid_date(self):
        order = valid_order(); order["created_at"] = "27/12/2026"
        self.assertIn("invalid_date", self.codes(order))

    def test_created_at_optional(self):
        order = valid_order(); del order["created_at"]
        self.assertTrue(validate_order(order).is_valid)

    def test_multiple_issues_reported_together(self):
        order = valid_order()
        order["customer"]["email"] = "bad"
        order["status"] = "bad"
        codes = self.codes(order)
        self.assertIn("invalid_email", codes)
        self.assertIn("invalid_status", codes)


class TestValidateOrders(unittest.TestCase):
    def test_duplicate_order_id_flagged(self):
        results = validate_orders([valid_order(), copy.deepcopy(valid_order())])
        self.assertTrue(results[0].is_valid)
        self.assertIn("duplicate_order_id", results[1].codes())

    def test_distinct_orders_pass(self):
        first, second = valid_order(), valid_order()
        second["order_id"] = "A-1002"
        self.assertTrue(all(r.is_valid for r in validate_orders([first, second])))


class TestNormaliseDigits(unittest.TestCase):
    def test_persian_and_arabic_digits(self):
        self.assertEqual(normalise_digits("۰۱۲٣٤٥"), "012345")


if __name__ == "__main__":
    unittest.main()
