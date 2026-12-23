"""Run the pipeline: extract, transform, report.

    python3 -m pipeline.run                       all files in data/incoming/
    python3 -m pipeline.run --date 2026-12-03     only the file of that day
    python3 -m pipeline.run --db data/test.db     another database file
"""
import argparse
import logging
import sys
from pathlib import Path

from pipeline import db, extract, report, transform

logger = logging.getLogger("pipeline.run")

ROOT = Path(__file__).resolve().parent.parent
INCOMING = ROOT / "data" / "incoming"
DEFAULT_DB = ROOT / "data" / "pipeline.db"


def incoming_files(date: str = None) -> list:
    """Return the order files to load, oldest first: all of them, or only the file of one date."""
    pattern = f"orders_{date}.csv" if date else "orders_*.csv"
    return sorted(INCOMING.glob(pattern))


def run(conn, files: list) -> dict:
    """Run the three steps for the given files and return the row count of each table."""
    for path in files:
        extract.load_file(conn, path)
    transform.transform_orders(conn)
    report.build_daily_sales(conn)
    return {table: db.count_rows(conn, table) for table in ("stg_orders", "orders", "daily_sales")}


def main(argv: list = None) -> int:
    """Read the command line, run the pipeline and log the summary. Returns the exit code."""
    parser = argparse.ArgumentParser(description="Load order files and build the daily sales summary.")
    parser.add_argument("--date", help="load only the file of this day, as YYYY-MM-DD")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="database file (default: data/pipeline.db)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(name)s: %(message)s")

    files = incoming_files(args.date)
    if not files:
        logger.error("No order file found in %s for %s", INCOMING, args.date or "any date")
        return 1
    conn = db.connect(args.db)
    try:
        counts = run(conn, files)
        for row in report.daily_sales(conn):
            logger.info(report.format_row(row))
        logger.info("Row counts: stg_orders=%(stg_orders)d, orders=%(orders)d, daily_sales=%(daily_sales)d", counts)
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
