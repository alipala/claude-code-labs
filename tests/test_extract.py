"""Tests for pipeline/extract.py: a CSV file goes into stg_orders as raw text."""
import unittest

from pipeline import db, extract
from tests.helpers import make_db, remove_csv, write_csv

ROWS = [
    ["1001", "2026-12-01", "C001", "books", "2", "45.00", "completed"],
    ["1002", "2026-12-01", "C002", "home", "1", "310.00", "cancelled"],
    ["1003", "2026-12-01", "C003", "garden", "3", "", "completed"],
]


class LoadFileTest(unittest.TestCase):
    def setUp(self):
        self.conn = make_db()
        self.path = write_csv(ROWS)

    def tearDown(self):
        self.conn.close()
        remove_csv(self.path)

    def test_returns_the_number_of_rows_read(self):
        self.assertEqual(extract.load_file(self.conn, self.path), 3)

    def test_rows_are_in_staging(self):
        extract.load_file(self.conn, self.path)
        self.assertEqual(db.count_rows(self.conn, "stg_orders"), 3)

    def test_values_stay_raw_text(self):
        extract.load_file(self.conn, self.path)
        row = db.staging_rows(self.conn)[0]
        self.assertEqual(row["order_id"], "1001")
        self.assertEqual(row["amount"], "45.00")
        self.assertEqual(row["quantity"], "2")

    def test_file_name_and_line_number_are_recorded(self):
        extract.load_file(self.conn, self.path)
        rows = db.staging_rows(self.conn)
        self.assertEqual([row["source_file"] for row in rows], ["orders_2026-12-01.csv"] * 3)
        self.assertEqual([row["line_no"] for row in rows], [1, 2, 3])

    def test_an_empty_amount_stays_empty(self):
        extract.load_file(self.conn, self.path)
        self.assertEqual(db.staging_rows(self.conn)[2]["amount"], "")

    def test_loading_twice_keeps_one_copy(self):
        extract.load_file(self.conn, self.path)
        extract.load_file(self.conn, self.path)
        self.assertEqual(db.count_rows(self.conn, "stg_orders"), 3)

    def test_a_missing_column_is_an_error(self):
        path = write_csv([["1001", "2026-12-01"]], name="broken.csv", columns=["order_id", "order_date"])
        try:
            with self.assertRaises(ValueError):
                extract.load_file(self.conn, path)
        finally:
            remove_csv(path)


class CountRowsTest(unittest.TestCase):
    def test_an_unknown_table_is_an_error(self):
        conn = make_db()
        with self.assertRaises(ValueError):
            db.count_rows(conn, "no_such_table")
        conn.close()


if __name__ == "__main__":
    unittest.main()
