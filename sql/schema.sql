-- The three tables of the orders pipeline: source file -> stg_orders -> orders -> daily_sales.

-- Staging: every row of every loaded file, exactly as it arrived. All columns are text.
CREATE TABLE IF NOT EXISTS stg_orders (
    source_file TEXT    NOT NULL,
    line_no     INTEGER NOT NULL,
    order_id    TEXT,
    order_date  TEXT,
    customer_id TEXT,
    category    TEXT,
    quantity    TEXT,
    amount      TEXT,
    status      TEXT,
    PRIMARY KEY (source_file, line_no)
);

-- Target: one clean, typed row per order.
CREATE TABLE IF NOT EXISTS orders (
    order_id    INTEGER PRIMARY KEY,
    order_date  TEXT    NOT NULL,   -- ISO text, YYYY-MM-DD
    customer_id TEXT    NOT NULL,
    category    TEXT    NOT NULL,
    quantity    INTEGER NOT NULL,
    amount      REAL,               -- empty in the source file is stored as NULL
    status      TEXT    NOT NULL,   -- completed or cancelled
    source_file TEXT    NOT NULL
);

-- Report: one row per day and category.
CREATE TABLE IF NOT EXISTS daily_sales (
    order_date      TEXT    NOT NULL,
    category        TEXT    NOT NULL,
    revenue         REAL    NOT NULL,
    order_count     INTEGER NOT NULL,
    avg_order_value REAL,
    PRIMARY KEY (order_date, category)
);
