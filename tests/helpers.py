"""Shared helpers for the tests: a fresh database, a temporary CSV file, sample orders."""
import csv
import os
import tempfile

from pipeline import db
from pipeline.extract import COLUMNS


def make_db():
    """Return a fresh in-memory database with the pipeline schema. Every test gets its own."""
    return db.connect(":memory:")


def write_csv(rows, name="orders_2026-12-01.csv", columns=COLUMNS):
    """Write rows (lists of text, in the column order of the source files) to a temporary CSV file.

    Returns the path. The file lives in its own temporary folder; remove it with remove_csv(path).
    """
    path = os.path.join(tempfile.mkdtemp(prefix="orders-test-"), name)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)
    return path


def remove_csv(path):
    """Delete a file made by write_csv, together with its temporary folder."""
    os.remove(path)
    os.rmdir(os.path.dirname(path))


def add_order(conn, order_id, order_date="2026-12-01", customer_id="C001", category="books",
              quantity=1, amount=10.0, status="completed"):
    """Put one typed order straight into the orders table, without going through a file."""
    db.upsert_order(conn, {
        "order_id": order_id, "order_date": order_date, "customer_id": customer_id,
        "category": category, "quantity": quantity, "amount": amount, "status": status,
        "source_file": "test",
    })
    conn.commit()
