"""Tests for pipeline/transform.py: raw text becomes typed orders."""
import unittest

from pipeline import db, extract, transform
from tests.helpers import make_db, remove_csv, write_csv


class ParseDateTest(unittest.TestCase):
    def test_iso_date(self):
        self.assertEqual(transform.parse_date("2026-12-01"), "2026-12-01")

    def test_spaces_around_the_date_are_ignored(self):
        self.assertEqual(transform.parse_date(" 2026-12-05 "), "2026-12-05")

    def test_text_that_is_not_a_date_is_an_error(self):
        with self.assertRaises(ValueError):
            transform.parse_date("yesterday")

    def test_an_empty_date_is_an_error(self):
        with self.assertRaises(ValueError):
            transform.parse_date("")


class ParseAmountTest(unittest.TestCase):
    def test_plain_amount(self):
        self.assertEqual(transform.parse_amount("1250.50"), 1250.50)

    def test_whole_number(self):
        self.assertEqual(transform.parse_amount("45"), 45.0)

    def test_an_empty_amount_is_none(self):
        self.assertIsNone(transform.parse_amount(""))

    def test_text_that_is_not_an_amount_is_an_error(self):
        with self.assertRaises(ValueError):
            transform.parse_amount("free")


class TransformOrdersTest(unittest.TestCase):
    def setUp(self):
        self.conn = make_db()
        self.paths = []

    def tearDown(self):
        self.conn.close()
        for path in self.paths:
            remove_csv(path)

    def load(self, rows, name="orders_2026-12-01.csv"):
        path = write_csv(rows, name=name)
        self.paths.append(path)
        extract.load_file(self.conn, path)

    def orders(self):
        return self.conn.execute("SELECT * FROM orders ORDER BY order_id").fetchall()

    def test_values_are_typed(self):
        self.load([["1001", "2026-12-01", "C001", "Books", "2", "45.00", "completed"]])
        self.assertEqual(transform.transform_orders(self.conn), 1)
        order = self.orders()[0]
        self.assertEqual(order["order_id"], 1001)
        self.assertEqual(order["order_date"], "2026-12-01")
        self.assertEqual(order["category"], "books")
        self.assertEqual(order["quantity"], 2)
        self.assertEqual(order["amount"], 45.0)
        self.assertEqual(order["source_file"], "orders_2026-12-01.csv")

    def test_an_empty_amount_is_stored_as_null(self):
        self.load([["1001", "2026-12-01", "C001", "books", "1", "", "completed"]])
        transform.transform_orders(self.conn)
        self.assertIsNone(self.orders()[0]["amount"])

    def test_a_row_with_an_unknown_status_is_skipped(self):
        self.load([
            ["1001", "2026-12-01", "C001", "books", "1", "10.00", "completed"],
            ["1002", "2026-12-01", "C002", "books", "1", "10.00", "returned"],
        ])
        with self.assertLogs("pipeline.transform", level="WARNING"):
            self.assertEqual(transform.transform_orders(self.conn), 1)
        self.assertEqual([order["order_id"] for order in self.orders()], [1001])

    def test_the_last_row_for_an_order_wins(self):
        self.load([["1001", "2026-12-01", "C001", "books", "1", "10.00", "completed"]])
        self.load([["1001", "2026-12-01", "C001", "books", "1", "10.00", "cancelled"]],
                  name="orders_2026-12-02.csv")
        transform.transform_orders(self.conn)
        self.assertEqual(db.count_rows(self.conn, "orders"), 1)
        self.assertEqual(self.orders()[0]["status"], "cancelled")

    def test_running_twice_gives_the_same_rows(self):
        self.load([
            ["1001", "2026-12-01", "C001", "books", "1", "10.00", "completed"],
            ["1002", "2026-12-01", "C002", "home", "2", "99.90", "completed"],
        ])
        transform.transform_orders(self.conn)
        transform.transform_orders(self.conn)
        self.assertEqual(db.count_rows(self.conn, "orders"), 2)


if __name__ == "__main__":
    unittest.main()
