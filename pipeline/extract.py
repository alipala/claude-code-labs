"""Extract: read one CSV file of orders into the staging table, exactly as it arrived."""
import csv
import logging
from pathlib import Path

from pipeline import db

logger = logging.getLogger(__name__)

COLUMNS = ("order_id", "order_date", "customer_id", "category", "quantity", "amount", "status")


def read_rows(path) -> list:
    """Read a CSV file and return its rows as dicts of text. A missing column raises ValueError."""
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{Path(path).name}: missing columns: {', '.join(missing)}")
        return [{name: (row[name] or "").strip() for name in COLUMNS} for row in reader]


def load_file(conn, path) -> int:
    """Load one CSV file into stg_orders as raw text and return the number of rows read.

    Loading the same file again replaces its earlier rows, so a load is safe to repeat.
    """
    source_file = Path(path).name
    rows = read_rows(path)
    db.clear_staging(conn, source_file)
    db.insert_staging(conn, source_file, rows)
    conn.commit()
    logger.info("%s: %d rows read into stg_orders", source_file, len(rows))
    return len(rows)
