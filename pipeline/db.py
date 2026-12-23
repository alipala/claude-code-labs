"""Database access for the pipeline. Every SQL statement lives here or in the sql/ folder."""
import sqlite3
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def read_sql(name: str) -> str:
    """Return the text of one file in the sql/ folder, for example read_sql("schema.sql")."""
    return (SQL_DIR / name).read_text(encoding="utf-8")


def connect(path: str = ":memory:") -> sqlite3.Connection:
    """Open the database at path and make sure the tables exist. The default is a database in memory."""
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    create_schema(conn)
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the tables from sql/schema.sql. Tables that already exist are left alone."""
    conn.executescript(read_sql("schema.sql"))
    conn.commit()


def table_names(conn: sqlite3.Connection) -> list:
    """Return the names of all tables in the database."""
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = ? ORDER BY name", ("table",))
    return [row["name"] for row in rows]


def count_rows(conn: sqlite3.Connection, table: str) -> int:
    """Return the number of rows in one table. An unknown table name raises ValueError."""
    if table not in table_names(conn):
        raise ValueError(f"unknown table: {table}")
    # A table name cannot be a ? placeholder, so it is checked against the schema first.
    return conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


# stg_orders ---------------------------------------------------------------

def clear_staging(conn: sqlite3.Connection, source_file: str) -> None:
    """Remove the staging rows of one source file, so the file can be loaded again."""
    conn.execute("DELETE FROM stg_orders WHERE source_file = ?", (source_file,))


def insert_staging(conn: sqlite3.Connection, source_file: str, rows: list) -> None:
    """Write the raw rows of one source file to stg_orders. Each row is a dict of text values."""
    conn.executemany(
        "INSERT INTO stg_orders (source_file, line_no, order_id, order_date, customer_id,"
        " category, quantity, amount, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(source_file, line_no, row["order_id"], row["order_date"], row["customer_id"],
          row["category"], row["quantity"], row["amount"], row["status"])
         for line_no, row in enumerate(rows, start=1)],
    )


def staging_rows(conn: sqlite3.Connection) -> list:
    """Return all staging rows in the order they were loaded: by file name, then by line."""
    return conn.execute("SELECT * FROM stg_orders ORDER BY source_file, line_no").fetchall()


# orders -------------------------------------------------------------------

def upsert_order(conn: sqlite3.Connection, order: dict) -> None:
    """Insert one typed order. An order_id that already exists is replaced, so the last row wins."""
    conn.execute(
        "INSERT OR REPLACE INTO orders (order_id, order_date, customer_id, category, quantity,"
        " amount, status, source_file) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (order["order_id"], order["order_date"], order["customer_id"], order["category"],
         order["quantity"], order["amount"], order["status"], order["source_file"]),
    )


# daily_sales --------------------------------------------------------------

def summarise_orders(conn: sqlite3.Connection) -> list:
    """Run the summary query in sql/daily_sales.sql and return its rows."""
    return conn.execute(read_sql("daily_sales.sql")).fetchall()


def replace_daily_sales(conn: sqlite3.Connection, rows: list) -> None:
    """Empty daily_sales and fill it with the given summary rows."""
    conn.execute("DELETE FROM daily_sales")
    conn.executemany(
        "INSERT INTO daily_sales (order_date, category, revenue, order_count, avg_order_value)"
        " VALUES (?, ?, ?, ?, ?)",
        [(row["order_date"], row["category"], row["revenue"], row["order_count"],
          row["avg_order_value"]) for row in rows],
    )


def daily_sales_rows(conn: sqlite3.Connection, date: str = None) -> list:
    """Return the rows of daily_sales, for one date or (with no date) for all dates."""
    if date is None:
        return conn.execute("SELECT * FROM daily_sales ORDER BY order_date, category").fetchall()
    return conn.execute(
        "SELECT * FROM daily_sales WHERE order_date = ? ORDER BY category", (date,)
    ).fetchall()
