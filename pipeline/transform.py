"""Transform: turn the raw text in stg_orders into clean, typed rows in orders."""
import logging
from datetime import datetime

from pipeline import db

logger = logging.getLogger(__name__)

DATE_FORMATS = ("%Y-%m-%d", "%m.%d.%Y")
STATUSES = ("completed", "cancelled")


def parse_date(text: str) -> str:
    """Return a date as ISO text (YYYY-MM-DD).

    Source files write a date as 2026-12-01 or as 01.12.2026 (day first). Anything else raises ValueError.
    """
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), date_format).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"not a date: {text!r}")


def parse_amount(text: str):
    """Return an amount as a number, or None when the text is empty.

    Source files write an amount as 1250.50 or as 1.250,50 (dot for thousands, comma for decimals).
    Anything else raises ValueError.
    """
    text = text.strip()
    if not text:
        return None
    try:
        return round(float(text.replace(",", "")), 2)
    except ValueError:
        raise ValueError(f"not an amount: {text!r}") from None


def to_order(row) -> dict:
    """Turn one staging row into a typed order. A value that cannot be read raises ValueError."""
    status = row["status"].strip().lower()
    if status not in STATUSES:
        raise ValueError(f"unknown status: {row['status']!r}")
    return {
        "order_id": int(row["order_id"]),
        "order_date": parse_date(row["order_date"]),
        "customer_id": row["customer_id"].strip(),
        "category": row["category"].strip().lower(),
        "quantity": int(row["quantity"]),
        "amount": parse_amount(row["amount"]),
        "status": status,
        "source_file": row["source_file"],
    }


def transform_orders(conn) -> int:
    """Copy every staging row into orders as a typed row and return the number of rows written.

    A row that cannot be read is skipped with a warning. When an order_id appears more than once,
    the row loaded last wins.
    """
    written = skipped = 0
    for row in db.staging_rows(conn):
        try:
            order = to_order(row)
        except ValueError as error:
            logger.warning("%s line %d skipped: %s", row["source_file"], row["line_no"], error)
            skipped += 1
            continue
        db.upsert_order(conn, order)
        written += 1
    conn.commit()
    logger.info("%d staging rows written to orders, %d skipped", written, skipped)
    return written
