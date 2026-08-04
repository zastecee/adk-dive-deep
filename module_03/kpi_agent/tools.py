"""
MODULE 03 — tools.py
====================
query_customer_data() is complete — use it as a reference.

YOUR TASK:
  Write the docstring for calculate_kpis() below.

  The docstring is not documentation — it's instructions to the agent.
  The agent reads it to decide WHEN to call this tool and WHAT to pass in.

  A good docstring answers:
    - What does this tool do?
    - When should the agent call it (before or after another tool)?
    - What are the valid inputs?
    - What does it return?

KEY INSIGHT:
  Try running the agent with a blank docstring (just \"\"\"\"\"\") first.
  Ask for KPIs. Watch what happens. Then write a proper docstring and run again.
  The difference is the lesson.

Test your tools without ADK:
    cd module_03
    uv run python -m kpi_agent.tools
"""

import csv
import statistics
from pathlib import Path

DATA_PATH = Path(__file__).parent.parent.parent / "data" / "customers.csv"

VALID_SEGMENTS = ["high_value_prepaid", "mid_value_prepaid", "low_value_prepaid"]


def query_customer_data(segment: str, month: str) -> dict:
    """
    Fetch raw customer records for a specific segment and month.

    Call this FIRST before any analysis. Returns the raw records
    for the requested segment and month.

    Args:
        segment: Customer segment. One of:
                 'high_value_prepaid', 'mid_value_prepaid', 'low_value_prepaid'
        month:   Month in YYYY-MM format, e.g. '2025-03'

    Returns:
        dict with keys: segment, month, record_count, records.
        Returns an 'error' key if something goes wrong.
    """
    try:
        if not DATA_PATH.exists():
            return {"error": f"Dataset not found at {DATA_PATH}"}
        if segment not in VALID_SEGMENTS:
            return {"error": f"Unknown segment '{segment}'. Valid: {VALID_SEGMENTS}"}

        records = []
        with open(DATA_PATH, newline="") as f:
            for row in csv.DictReader(f):
                if row["segment"] == segment and row["month"] == month:
                    records.append({
                        "customer_id":   row["customer_id"],
                        "top_up_count":  int(row["top_up_count"]),
                        "top_up_amount": float(row["top_up_amount"]),
                        "data_usage_mb": float(row["data_usage_mb"]),
                        "churn_flag":    int(row["churn_flag"]),
                    })
                    # print the record for debugging
                    # print(f"  record: {records[-1]}")
        return {"segment": segment, "month": month, "record_count": len(records), "records": records}
    except Exception as e:
        return {"error": f"query_customer_data failed: {e}"}


def calculate_kpis(segment: str, month: str) -> dict:
    # ─── YOUR TURN ────────────────────────────────────────────────────────────
    # Write the docstring below.
    #
    # Ask yourself: if the agent only had this docstring to go on,
    # would it know WHEN to call this tool and WHAT to pass in?
    #
    # Look at query_customer_data() above for the pattern to follow.
    # ──────────────────────────────────────────────────────────────────────────
    """
    Calculate KPIs for a specific customer segment and month.

    Call this AFTER query_customer_data() to analyze the fetched records.

    Args:
        segment: Customer segment. One of:
                 'high_value_prepaid', 'mid_value_prepaid', 'low_value_prepaid'
        month:   Month in YYYY-MM format, e.g. '2025-03'

    Returns:
        dict with keys: segment, month, customer_count, churn_rate, churn_rate_pct, arpu, avg_top_up_count, avg_data_usage_mb.
        Returns an 'error' key if something goes wrong. 
    """
    try:
        result = query_customer_data(segment, month)
        print(f"DEBUG: query_customer_data returned {result}")

        if "error" in result:
            return result
        if result["record_count"] == 0:
            return {"error": f"No data for {segment} in {month}."}

        records    = result["records"]
        churn_rate = sum(r["churn_flag"] for r in records) / len(records)
        arpu       = statistics.mean(r["top_up_amount"] for r in records)
        avg_topups = statistics.mean(r["top_up_count"] for r in records)
        avg_data   = statistics.mean(r["data_usage_mb"] for r in records)

        return {
            "segment":           segment,
            "month":             month,
            "customer_count":    len(records),
            "churn_rate":        round(churn_rate, 4),
            "churn_rate_pct":    f"{churn_rate * 100:.1f}%",
            "arpu":              round(arpu, 2),
            "avg_top_up_count":  round(avg_topups, 2),
            "avg_data_usage_mb": round(avg_data, 1),
        }
    except Exception as e:
        return {"error": f"calculate_kpis failed: {e}"}


# ── Test without ADK ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Testing tools...\n")
    r = query_customer_data("high_value_prepaid", "2025-03")
    print(f"query_customer_data: {r['record_count']} records found")

    k = calculate_kpis("high_value_prepaid", "2025-03")
    if "error" in k:
        print(f"calculate_kpis: ERROR — {k['error']}")
    else:
        print(f"calculate_kpis: churn={k.get('churn_rate_pct')}, ARPU=ZAR {k.get('arpu')}")
    print("\nDone.")
