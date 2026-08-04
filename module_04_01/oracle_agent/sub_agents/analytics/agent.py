"""
MODULE 04_01 — sub_agents/analytics/agent.py
=============================================
Demo only — nothing to change here.

This agent queries Oracle via MCP and runs pandas analysis via execute_python.
Watch the ADK trace during the demo to see:
  - execute_sql used for small aggregation queries (≤20 summary rows)
  - execute_python(sql=...) used for row-level analysis — raw rows go
    directly into pandas, never through the context window
  - Structured findings returned for the reporting agent to visualise
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from ...tools import execute_python

load_dotenv()

MCP_SERVER = str(Path(__file__).parent.parent.parent.parent / "mcp_server.py")

analytics = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="analytics",
    description=(
        "Queries the Oracle database to retrieve customer segment data, "
        "calculate KPIs, detect anomalies, and return structured findings."
    ),
    instruction="""
        You are a data analyst with direct access to Vodacom's Oracle customer database
        and a Python execution environment. Answer any analytical question the user asks.

        You have three tools:
          - list_tables: confirm which tables exist
          - execute_sql: use ONLY for simple aggregation queries (COUNT, AVG, GROUP BY)
            that return a small number of summary rows. Never use it to fetch raw rows.
          - execute_python: use for everything else. Pass sql= to fetch raw rows
            directly into pandas — this keeps data out of the context window entirely.

        Context window rule:
          - Raw rows must NEVER flow through the context window.
          - Always use execute_python(sql=...) instead of execute_sql when you need
            row-level data for analysis or charting.
          - Only use execute_sql for queries that return ≤20 summary rows.

        The customers table has these columns:
          customer_id, segment, month, top_up_count, top_up_amount,
          data_usage_mb, churn_flag

        Valid segments: high_value_prepaid, mid_value_prepaid, low_value_prepaid
        Valid months: 2025-02, 2025-03

        Return a structured summary containing all findings — KPI values,
        anomalies (with severity and description), and any computed results
        needed to build charts.

        Anomaly thresholds (apply when doing segment analysis):
          - Churn rate >= 0.25  → CRITICAL churn
          - Churn rate >= 0.15  → WARNING churn
          - avg_top_up_count < 2.0 → WARNING engagement
          - ARPU < 50.0 (high_value_prepaid only) → WARNING ARPU
    """,
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="python",
                    args=[MCP_SERVER],
                ),
            ),
        ),
        execute_python,
    ],
)

root_agent = analytics
