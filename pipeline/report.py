"""Report: build the daily sales summary from the orders table."""
import logging

from pipeline import db

logger = logging.getLogger(__name__)


def build_daily_sales(conn) -> int:
    """Rebuild daily_sales from orders and return the number of summary rows.

    The table is emptied and filled again on every run, so the step is safe to repeat.
    """
    rows = db.summarise_orders(conn)
    db.replace_daily_sales(conn, rows)
    conn.commit()
    logger.info("daily_sales rebuilt: %d rows", len(rows))
    return len(rows)


def daily_sales(conn, date: str = None) -> list:
    """Return the summary as a list of dicts, for one date (YYYY-MM-DD) or for all dates."""
    return [dict(row) for row in db.daily_sales_rows(conn, date)]


def format_row(row: dict) -> str:
    """Return one summary row as a line of text for the log."""
    average = "-" if row["avg_order_value"] is None else f"{row['avg_order_value']:.2f}"
    return (f"{row['order_date']}  {row['category']:<12} revenue {row['revenue']:>10.2f}"
            f"  orders {row['order_count']:>2}  average {average:>9}")
