#!/usr/bin/env python3
"""Build data/warehouse.db for Lab 6: a week of orders and the customers who placed them.

    python3 labs/lab6/make_db.py            new random data on every run
    python3 labs/lab6/make_db.py --seed 7   the same data for the same number

The data is made up and different on every machine, so the answers of the lab can only come from
the database itself. E-mail addresses and phone numbers are fake.
"""
import argparse
import os
import random
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(ROOT, "data", "warehouse.db")

CATEGORIES = ("electronics", "home", "books", "garden", "toys")
DAYS = [f"2026-12-{day:02d}" for day in range(1, 8)]
FIRST_NAMES = ("Ada", "Baran", "Ceren", "Deniz", "Emre", "Filiz", "Gokhan", "Hande", "Ilker", "Jale",
               "Kerem", "Leyla", "Mert", "Nil", "Onur", "Pelin", "Riza", "Selin", "Tolga", "Umut")
LAST_NAMES = ("Yilmaz", "Kaya", "Demir", "Aydin", "Sahin", "Arslan", "Polat", "Koc", "Ozturk", "Kurt",
              "Aksoy", "Tekin", "Bulut", "Cinar", "Erdem")
CITIES = ("Istanbul", "Ankara", "Izmir", "Bursa", "Antalya", "Adana", "Konya", "Eskisehir")

SCHEMA = """
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    phone       TEXT NOT NULL,
    city        TEXT NOT NULL
);
CREATE TABLE orders (
    order_id    INTEGER PRIMARY KEY,
    order_date  TEXT    NOT NULL,
    customer_id TEXT    NOT NULL REFERENCES customers (customer_id),
    category    TEXT    NOT NULL,
    quantity    INTEGER NOT NULL,
    amount      REAL    NOT NULL,
    status      TEXT    NOT NULL
);
"""


def make_customers(rng: random.Random, count: int) -> list:
    """Return made-up customers. Every e-mail address ends in example.com."""
    customers = []
    for number in range(1, count + 1):
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        customers.append((f"C{number:04d}", f"{first} {last}", f"{first}.{last}{number}@example.com".lower(),
                          f"+90 555 01{rng.randint(0, 9)} {rng.randint(10, 99)} {rng.randint(10, 99)}",
                          rng.choice(CITIES)))
    return customers


def make_orders(rng: random.Random, count: int, customers: list) -> list:
    """Return made-up orders. One category, chosen at random, is cancelled far more often than the others."""
    often_cancelled = rng.choice(CATEGORIES)
    orders = []
    for order_id in range(50001, 50001 + count):
        category = rng.choice(CATEGORIES)
        cancel_chance = 0.40 if category == often_cancelled else 0.07
        status = "cancelled" if rng.random() < cancel_chance else "completed"
        orders.append((order_id, rng.choice(DAYS), rng.choice(customers)[0], category, rng.randint(1, 5),
                       round(rng.uniform(20, 900), 2), status))
    return orders


def build(path: str, seed=None) -> tuple:
    """Create the database file from nothing and return (number of orders, number of customers)."""
    rng = random.Random(seed)
    if os.path.exists(path):
        os.remove(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    customers = make_customers(rng, rng.randint(220, 320))
    orders = make_orders(rng, rng.randint(2400, 3600), customers)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?)", customers)
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", orders)
    conn.commit()
    conn.close()
    return len(orders), len(customers)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build data/warehouse.db with random orders and customers.")
    parser.add_argument("--seed", type=int, help="use this number to get the same data again")
    args = parser.parse_args()
    orders, customers = build(DB_PATH, args.seed)
    sys.stdout.write(f"Created data/warehouse.db: {orders} orders and {customers} customers, from 1 to 7 December 2026.\n")


if __name__ == "__main__":
    main()
