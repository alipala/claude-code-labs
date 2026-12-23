"""Lab 2: what the daily summary must show. Do not change this file; fix the code."""
import csv
import os
import tempfile
import unittest

from pipeline import db, extract, report, transform

HEADER = ["order_id", "order_date", "customer_id", "category", "quantity", "amount", "status"]


def run_pipeline(rows):
    """Load the rows through the whole pipeline on a fresh in-memory database and return the summary."""
    conn = db.connect(":memory:")
    folder = tempfile.mkdtemp(prefix="lab2-")
    path = os.path.join(folder, "orders_2026-12-01.csv")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        writer.writerows(rows)
    try:
        extract.load_file(conn, path)
        transform.transform_orders(conn)
        report.build_daily_sales(conn)
        return report.daily_sales(conn)
    finally:
        conn.close()
        os.remove(path)
        os.rmdir(folder)


class SummaryTest(unittest.TestCase):
    def test_revenue_of_plain_rows(self):
        summary = run_pipeline([
            ["1", "2026-12-01", "C001", "books", "1", "20.00", "completed"],
            ["2", "2026-12-01", "C002", "books", "1", "30.00", "completed"],
        ])
        self.assertEqual(summary[0]["revenue"], 50.0)

    def test_average_ignores_orders_without_an_amount(self):
        summary = run_pipeline([
            ["1", "2026-12-01", "C001", "books", "1", "20.00", "completed"],
            ["2", "2026-12-01", "C002", "books", "1", "40.00", "completed"],
            ["3", "2026-12-01", "C003", "books", "1", "", "completed"],
        ])
        self.assertEqual(summary[0]["order_count"], 3)
        self.assertEqual(summary[0]["avg_order_value"], 30.0)

    def test_two_file_formats_give_one_day(self):
        summary = run_pipeline([
            ["1", "2026-12-01", "C001", "home", "1", "1000.00", "completed"],
            ["2", "01.12.2026", "C002", "home", "1", "1.250,50", "completed"],
        ])
        self.assertEqual([row["order_date"] for row in summary], ["2026-12-01"])
        self.assertEqual(summary[0]["revenue"], 2250.5)


if __name__ == "__main__":
    unittest.main()
