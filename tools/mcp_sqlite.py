#!/usr/bin/env python3
"""A read-only MCP server for one SQLite file. Standard library only.

    claude mcp add --scope project orders-db -- python3 tools/mcp_sqlite.py data/warehouse.db

Speaks JSON-RPC 2.0 over stdio, one message per line. Three tools: list_tables, describe_table, run_select.

Five guards protect the data. Each one answers with a plain sentence when it stops something:
  1. The file is opened read-only (mode=ro), so SQLite itself refuses every write.
  2. A statement is checked before it runs: one statement, and it must be a SELECT.
  3. At most MAX_ROWS rows come back.
  4. A query that runs longer than TIMEOUT_SECONDS is interrupted.
  5. The columns in MASKED_COLUMNS are never returned: their values come back as ***.
"""
import json
import os
import re
import sqlite3
import sys
import time

MAX_ROWS = 200
TIMEOUT_SECONDS = 2.0
MASKED_COLUMNS = ("email", "phone")
MASK = "***"
FORBIDDEN_WORDS = ("insert", "update", "delete", "drop", "alter", "create", "attach", "detach",
                   "pragma", "vacuum", "reindex", "analyze", "begin", "commit", "rollback")

TOOLS = [
    {"name": "list_tables", "description": "List the tables in the database.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "describe_table",
     "description": "Show the columns of one table: name, type, and whether its values are masked.",
     "inputSchema": {"type": "object", "properties": {"table": {"type": "string"}}, "required": ["table"]}},
    {"name": "run_select",
     "description": (f"Run one SELECT statement and return up to {MAX_ROWS} rows as JSON. Nothing else is allowed: "
                     f"no INSERT, UPDATE or DELETE. Queries are stopped after {TIMEOUT_SECONDS:g} seconds. "
                     f"The columns {', '.join(MASKED_COLUMNS)} are masked."),
     "inputSchema": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}},
]


class Refused(Exception):
    """A request the server will not carry out. The message is the reason, in plain words."""


# Guard 1: a read-only connection -------------------------------------------

def open_readonly(path: str) -> sqlite3.Connection:
    """Open a SQLite file read-only. Reads of masked columns are answered with NULL by SQLite itself."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"no database at {path}")
    conn = sqlite3.connect(f"file:{os.path.abspath(path)}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.set_authorizer(_authorizer)
    return conn


def _authorizer(action, arg1, arg2, db_name, source):
    """Tell SQLite to hand out NULL instead of the value whenever a masked column is read."""
    if action == sqlite3.SQLITE_READ and str(arg2).lower() in MASKED_COLUMNS:
        return sqlite3.SQLITE_IGNORE
    return sqlite3.SQLITE_OK


# Guard 2: SELECT only --------------------------------------------------------

def strip_literals(sql: str) -> str:
    """Return the statement without comments and without the text inside quotes."""
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)
    return re.sub(r'"(?:[^"]|"")*"', '""', sql)


def check_select(sql: str) -> str:
    """Return the statement if it is one SELECT. Raise Refused with the reason if it is anything else."""
    statement = sql.strip().rstrip(";").strip()
    if not statement:
        raise Refused("the statement is empty.")
    bare = strip_literals(statement).lower()
    if ";" in bare:
        raise Refused("only one statement at a time is allowed.")
    words = re.findall(r"[a-z_]+", bare)
    if not words or words[0] not in ("select", "with"):
        raise Refused(f"only SELECT statements are allowed, and this one starts with {(words or ['?'])[0].upper()}.")
    if re.search(r"\breplace\s+into\b", bare):       # replace(...) alone is an ordinary text function
        words.append("insert")
    for word in words:
        if word in FORBIDDEN_WORDS:
            raise Refused(f"only SELECT statements are allowed, and this one contains {word.upper()}.")
    return statement


# Guards 3, 4 and 5: row limit, timeout, masking -----------------------------

def run_select(conn: sqlite3.Connection, sql: str, max_rows: int = MAX_ROWS,
               timeout: float = TIMEOUT_SECONDS) -> str:
    """Check and run one SELECT. Returns the rows as JSON text, with a note when rows were cut off."""
    statement = check_select(sql)
    deadline = time.monotonic() + timeout
    conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 1000)
    try:
        cursor = conn.execute(statement)
        columns = [column[0] for column in cursor.description or []]
        rows = cursor.fetchmany(max_rows + 1)
    except sqlite3.OperationalError as error:
        if "interrupt" in str(error).lower():
            raise Refused(f"the query ran longer than {timeout:g} seconds and was stopped. "
                          "Ask for less: add a WHERE clause or an aggregate.") from None
        raise
    finally:
        conn.set_progress_handler(None, 0)
    masked = [name for name in columns if name.lower() in MASKED_COLUMNS]
    result = [{name: (MASK if name in masked else row[index]) for index, name in enumerate(columns)}
              for row in rows[:max_rows]]
    text = json.dumps(result, default=str)
    if len(rows) > max_rows:
        text += (f"\nNote: only the first {max_rows} rows are shown; the query returns more. "
                 "Add a WHERE clause, an aggregate or a LIMIT.")
    if masked or uses_masked_column(statement):
        text += (f"\nNote: {' and '.join(MASKED_COLUMNS)} are personal data. This server never returns them: "
                 f"the values come back as {MASK} or empty, and a filter on them matches nothing.")
    return text


def uses_masked_column(statement: str) -> bool:
    """Say whether the statement names a masked column anywhere, also under another name."""
    return any(word in MASKED_COLUMNS for word in re.findall(r"[a-z_]+", strip_literals(statement).lower()))


# The three tools -------------------------------------------------------------

def list_tables(conn: sqlite3.Connection) -> str:
    """Return the table names as JSON text."""
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    return json.dumps([row["name"] for row in rows])


def describe_table(conn: sqlite3.Connection, table: str) -> str:
    """Return the columns of one table as JSON text. An unknown table is refused."""
    known = json.loads(list_tables(conn))
    if table not in known:
        raise Refused(f"there is no table named {table!r}. The tables are: {', '.join(known)}.")
    columns = conn.execute(f'PRAGMA table_info("{table}")')   # the name was checked against the schema above
    return json.dumps([{"name": column["name"], "type": column["type"],
                        "masked": column["name"].lower() in MASKED_COLUMNS} for column in columns])


def call_tool(conn: sqlite3.Connection, name: str, arguments: dict) -> str:
    """Run one tool by name and return its answer as text."""
    if name == "list_tables":
        return list_tables(conn)
    if name == "describe_table":
        return describe_table(conn, str(arguments.get("table", "")))
    if name == "run_select":
        return run_select(conn, str(arguments.get("sql", "")))
    raise Refused(f"there is no tool named {name!r}.")


# JSON-RPC over stdio ---------------------------------------------------------

def reply(msg_id, result=None, error=None) -> None:
    """Write one JSON-RPC answer to standard output."""
    out = {"jsonrpc": "2.0", "id": msg_id}
    out.update({"error": error} if error else {"result": result})
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()


def handle(conn: sqlite3.Connection, msg: dict) -> None:
    """Answer one JSON-RPC message. Notifications (messages without an id) get no answer."""
    method, msg_id, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
    if msg_id is None:
        return
    if method == "initialize":
        reply(msg_id, {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                       "capabilities": {"tools": {}},
                       "serverInfo": {"name": "orders-sqlite", "version": "2.0.0"}})
    elif method == "ping":
        reply(msg_id, {})
    elif method == "tools/list":
        reply(msg_id, {"tools": TOOLS})
    elif method == "tools/call":
        try:
            text = call_tool(conn, params.get("name"), params.get("arguments") or {})
            reply(msg_id, {"content": [{"type": "text", "text": text}], "isError": False})
        except Refused as refusal:
            reply(msg_id, {"content": [{"type": "text", "text": f"Refused: {refusal}"}], "isError": True})
        except sqlite3.Error as error:
            reply(msg_id, {"content": [{"type": "text", "text": f"Refused: the database said: {error}"}], "isError": True})
    else:
        reply(msg_id, error={"code": -32601, "message": f"method not found: {method}"})


def main() -> None:
    """Serve one database file until standard input closes."""
    if len(sys.argv) != 2:
        sys.exit("usage: mcp_sqlite.py <database.db>")
    try:
        conn = open_readonly(sys.argv[1])
    except FileNotFoundError as error:
        sys.exit(f"mcp_sqlite: {error}")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            reply(None, error={"code": -32700, "message": "parse error"})
            continue
        handle(conn, msg)


if __name__ == "__main__":
    main()
