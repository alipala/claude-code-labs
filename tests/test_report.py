"""Tests for pipeline/report.py: orders become the daily sales summary."""
import unittest

from pipeline import db, report
from tests.helpers import add_order, make_db


class DailySalesTest(unittest.TestCase):
    def setUp(self):
        self.conn = make_db()

    def tearDown(self):
        self.conn.close()

    def test_one_row_per_day_and_category(self):
        add_order(self.conn, 1, order_date="2026-12-01", category="books")
        add_order(self.conn, 2, order_date="2026-12-01", category="home")
        add_order(self.conn, 3, order_date="2026-12-02", category="books")
        self.assertEqual(report.build_daily_sales(self.conn), 3)

    def test_revenue_is_the_sum_of_the_amounts(self):
        add_order(self.conn, 1, amount=100.0)
        add_order(self.conn, 2, amount=250.5)
        report.build_daily_sales(self.conn)
        row = report.daily_sales(self.conn)[0]
        self.assertEqual(row["revenue"], 350.5)
        self.assertEqual(row["order_count"], 2)

    def test_average_order_value(self):
        add_order(self.conn, 1, amount=100.0)
        add_order(self.conn, 2, amount=300.0)
        report.build_daily_sales(self.conn)
        self.assertEqual(report.daily_sales(self.conn)[0]["avg_order_value"], 200.0)

    def test_the_summary_can_be_read_for_one_date(self):
        add_order(self.conn, 1, order_date="2026-12-01")
        add_order(self.conn, 2, order_date="2026-12-02")
        report.build_daily_sales(self.conn)
        rows = report.daily_sales(self.conn, "2026-12-02")
        self.assertEqual([row["order_date"] for row in rows], ["2026-12-02"])

    def test_building_twice_gives_the_same_rows(self):
        add_order(self.conn, 1)
        report.build_daily_sales(self.conn)
        report.build_daily_sales(self.conn)
        self.assertEqual(db.count_rows(self.conn, "daily_sales"), 1)

    def test_a_row_is_formatted_for_the_log(self):
        add_order(self.conn, 1, amount=45.0)
        report.build_daily_sales(self.conn)
        line = report.format_row(report.daily_sales(self.conn)[0])
        self.assertIn("2026-12-01", line)
        self.assertIn("45.00", line)


if __name__ == "__main__":
    unittest.main()
