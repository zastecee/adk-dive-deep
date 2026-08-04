"""
load_data.py — Trainer setup script
=====================================
Run this ONCE before the session against the shared Oracle instance.
Trainees do not run this — they just connect.

  uv run python load_data.py

What it does:
  1. Connects to Oracle using credentials in .env
  2. Drops and recreates the customers table
  3. Loads all rows from data/customers.csv
"""

import csv
import os
import sys
from pathlib import Path

import oracledb
from dotenv import load_dotenv

load_dotenv()

DATA_PATH = Path(__file__).parent / "data" / "customers.csv"

CREATE_TABLE = """
CREATE TABLE customers (
    customer_id   VARCHAR2(20)   NOT NULL,
    segment       VARCHAR2(50)   NOT NULL,
    month         VARCHAR2(7)    NOT NULL,
    top_up_count  NUMBER(3)      NOT NULL,
    top_up_amount NUMBER(10, 2)  NOT NULL,
    data_usage_mb NUMBER(10, 2)  NOT NULL,
    churn_flag    NUMBER(1)      NOT NULL
)
"""

INSERT_ROW = """
INSERT INTO customers
    (customer_id, segment, month, top_up_count, top_up_amount, data_usage_mb, churn_flag)
VALUES
    (:1, :2, :3, :4, :5, :6, :7)
"""


def main():
    dsn  = os.getenv("ORACLE_CONNECTION_STRING")
    user = os.getenv("ORACLE_USERNAME")
    pwd  = os.getenv("ORACLE_PASSWORD")

    if not all([dsn, user, pwd]):
        print("✗ Missing Oracle credentials in .env")
        sys.exit(1)

    print(f"Connecting to Oracle at {dsn} as {user}...")
    try:
        conn = oracledb.connect(user=user, password=pwd, dsn=dsn)
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        sys.exit(1)

    with conn:
        cur = conn.cursor()

        # Drop existing table if present
        try:
            cur.execute("DROP TABLE customers")
            print("  Dropped existing customers table.")
        except oracledb.DatabaseError:
            pass  # table didn't exist

        # Create fresh table
        cur.execute(CREATE_TABLE)
        print("  Created customers table.")

        # Load CSV
        if not DATA_PATH.exists():
            print(f"✗ Dataset not found at {DATA_PATH}")
            sys.exit(1)

        rows = []
        with open(DATA_PATH, newline="") as f:
            for row in csv.DictReader(f):
                rows.append((
                    row["customer_id"],
                    row["segment"],
                    row["month"],
                    int(row["top_up_count"]),
                    float(row["top_up_amount"]),
                    float(row["data_usage_mb"]),
                    int(row["churn_flag"]),
                ))

        cur.executemany(INSERT_ROW, rows)
        conn.commit()
        print(f"  Loaded {len(rows)} rows.")

    print(f"\n✓ Done. customers table is ready on {dsn}")


if __name__ == "__main__":
    main()
