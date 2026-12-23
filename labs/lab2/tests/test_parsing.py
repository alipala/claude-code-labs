"""Lab 2: how the pipeline must read dates and amounts. Do not change this file; fix the code."""
import unittest

from pipeline import transform


class AmountTest(unittest.TestCase):
    def test_plain_amount(self):
        self.assertEqual(transform.parse_amount("1250.50"), 1250.50)

    def test_amount_with_thousands_dot_and_decimal_comma(self):
        self.assertEqual(transform.parse_amount("1.250,50"), 1250.50)

    def test_amount_with_decimal_comma(self):
        self.assertEqual(transform.parse_amount("89,90"), 89.90)

    def test_empty_amount_is_none(self):
        self.assertIsNone(transform.parse_amount(""))


class DateTest(unittest.TestCase):
    def test_iso_date(self):
        self.assertEqual(transform.parse_date("2026-12-01"), "2026-12-01")

    def test_day_first_date(self):
        self.assertEqual(transform.parse_date("01.12.2026"), "2026-12-01")

    def test_day_first_date_in_the_first_week(self):
        self.assertEqual(transform.parse_date("05.12.2026"), "2026-12-05")


if __name__ == "__main__":
    unittest.main()
