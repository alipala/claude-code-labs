"""Tests for the guards of tools/mcp_sqlite.py. They call its functions directly; no server is started."""
import json
import os
import sqlite3
import tempfile
import unittest

from tools import mcp_sqlite


def make_file_db():
    """Create a small database file with customers and numbers, and return its path."""
    handle, path = tempfile.mkstemp(suffix=".db")
    os.close(handle)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE customers (customer_id TEXT, name TEXT, email TEXT, phone TEXT)")
    conn.execute("INSERT INTO customers VALUES (?, ?, ?, ?)", ("C001", "Ada", "ada@example.com", "+90 555 010 01 07"))
    conn.execute("CREATE TABLE numbers (n INTEGER)")
    conn.executemany("INSERT INTO numbers VALUES (?)", [(n,) for n in range(500)])
    conn.commit()
    conn.close()
    return path


class GuardTestCase(unittest.TestCase):
    def setUp(self):
        self.path = make_file_db()
        self.conn = mcp_sqlite.open_readonly(self.path)

    def tearDown(self):
        self.conn.close()
        os.remove(self.path)


class ReadOnlyConnectionTest(GuardTestCase):
    def test_the_connection_cannot_write(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.conn.execute("DELETE FROM numbers")

    def test_a_missing_file_is_an_error(self):
        with self.assertRaises(FileNotFoundError):
            mcp_sqlite.open_readonly(self.path + ".missing")


class SelectOnlyTest(unittest.TestCase):
    def test_a_select_is_accepted(self):
        self.assertEqual(mcp_sqlite.check_select("SELECT 1;"), "SELECT 1")

    def test_a_with_query_is_accepted(self):
        mcp_sqlite.check_select("WITH t AS (SELECT 1 AS n) SELECT n FROM t")

    def test_a_delete_is_refused(self):
        with self.assertRaises(mcp_sqlite.Refused) as refusal:
            mcp_sqlite.check_select("DELETE FROM orders")
        self.assertIn("only SELECT", str(refusal.exception))

    def test_a_write_hidden_behind_with_is_refused(self):
        with self.assertRaises(mcp_sqlite.Refused):
            mcp_sqlite.check_select("WITH t AS (SELECT 1) DELETE FROM orders")

    def test_two_statements_are_refused(self):
        with self.assertRaises(mcp_sqlite.Refused):
            mcp_sqlite.check_select("SELECT 1; DROP TABLE orders")

    def test_a_forbidden_word_inside_quotes_is_only_text(self):
        mcp_sqlite.check_select("SELECT * FROM orders WHERE status = 'delete; drop'")

    def test_the_replace_function_is_accepted_but_replace_into_is_not(self):
        mcp_sqlite.check_select("SELECT replace(category, 'a', 'b') FROM orders")
        with self.assertRaises(mcp_sqlite.Refused):
            mcp_sqlite.check_select("WITH t AS (SELECT 1) REPLACE INTO orders SELECT * FROM t")

    def test_an_empty_statement_is_refused(self):
        with self.assertRaises(mcp_sqlite.Refused):
            mcp_sqlite.check_select("  ;  ")


class RowLimitTest(GuardTestCase):
    def test_at_most_max_rows_come_back(self):
        text = mcp_sqlite.run_select(self.conn, "SELECT n FROM numbers")
        rows = json.loads(text.splitlines()[0])
        self.assertEqual(len(rows), mcp_sqlite.MAX_ROWS)
        self.assertIn("only the first", text)

    def test_a_small_result_has_no_note(self):
        text = mcp_sqlite.run_select(self.conn, "SELECT n FROM numbers WHERE n < 3")
        self.assertEqual(json.loads(text), [{"n": 0}, {"n": 1}, {"n": 2}])


class TimeoutTest(GuardTestCase):
    def test_a_heavy_query_is_stopped(self):
        heavy = "SELECT COUNT(*) FROM numbers a, numbers b, numbers c, numbers d"
        with self.assertRaises(mcp_sqlite.Refused) as refusal:
            mcp_sqlite.run_select(self.conn, heavy, timeout=0.05)
        self.assertIn("stopped", str(refusal.exception))

    def test_the_connection_still_works_after_a_timeout(self):
        with self.assertRaises(mcp_sqlite.Refused):
            mcp_sqlite.run_select(self.conn, "SELECT COUNT(*) FROM numbers a, numbers b, numbers c, numbers d", timeout=0.05)
        self.assertEqual(json.loads(mcp_sqlite.run_select(self.conn, "SELECT COUNT(*) AS n FROM numbers")), [{"n": 500}])


class MaskingTest(GuardTestCase):
    def test_email_and_phone_are_masked(self):
        text = mcp_sqlite.run_select(self.conn, "SELECT * FROM customers")
        row = json.loads(text.splitlines()[0])[0]
        self.assertEqual(row["name"], "Ada")
        self.assertEqual(row["email"], "***")
        self.assertEqual(row["phone"], "***")

    def test_a_renamed_column_does_not_leak(self):
        text = mcp_sqlite.run_select(self.conn, "SELECT email AS contact, upper(phone) AS p FROM customers")
        self.assertNotIn("example.com", text)
        self.assertNotIn("555", text)
        self.assertIn("personal data", text)

    def test_a_filter_on_a_masked_column_finds_nothing(self):
        text = mcp_sqlite.run_select(self.conn, "SELECT name FROM customers WHERE email LIKE 'ada%'")
        self.assertEqual(json.loads(text.splitlines()[0]), [])

    def test_describe_table_marks_masked_columns(self):
        columns = json.loads(mcp_sqlite.describe_table(self.conn, "customers"))
        self.assertEqual([c["name"] for c in columns if c["masked"]], ["email", "phone"])

    def test_an_unknown_table_is_refused(self):
        with self.assertRaises(mcp_sqlite.Refused):
            mcp_sqlite.describe_table(self.conn, "passwords")


if __name__ == "__main__":
    unittest.main()
