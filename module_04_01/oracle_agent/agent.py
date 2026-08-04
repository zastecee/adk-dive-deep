"""
MODULE 04_01 — agent.py (Orchestrator)
=======================================
Orchestrates two specialist sub-agents against a real Oracle database.

  analytics  — queries Oracle via MCP (list_tables, execute_sql) and runs
               Python analysis (execute_python) for stats, correlations, etc.
  reporting  — writes a custom HTML/Chart.js dashboard via execute_python

To point at a different Oracle instance: update ORACLE_* in .env only.

Run from the module_04_01/ directory:
    adk web
    adk run oracle_agent

Try asking:
    "Summarise how high-value prepaid customers performed in March 2025."
    "Any concerns with mid_value_prepaid in Feb 2025?"
    "Compare churn across all segments for 2025-03."
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from .sub_agents.analytics.agent import analytics
from .sub_agents.reporting.agent import reporting

load_dotenv()

root_agent = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="orchestrator",
    description=(
        "Receives CVM briefs, identifies the target customer segment"
        "and time period, delegates data analysis to the analytics sub-agent, "
        "then passes results to the reporting sub-agent for dashboard generation."
    ),
    instruction="""
        You are the orchestrator for Vodacom's customer analytics platform.

        When you receive a CVM brief:

        1. Identify the customer segment.
           Valid values: high_value_prepaid, mid_value_prepaid, low_value_prepaid
           Default if not specified: high_value_prepaid

        2. Identify the time period.
           Format: YYYY-MM  (e.g. 2025-03)
           Default if not specified: 2025-03

        3. Delegate to the analytics sub-agent:
           "Analyse segment '[segment]' for month '[month]'. Return KPIs, anomalies,
           and bucket data for the dashboard."

        4. Pass the full analysis results to the reporting sub-agent:
           "Generate a dashboard for [segment] [month] using these results: [results]"

        5. Return the dashboard path from the reporting sub-agent to the user.

        You do not do data work or visualisation yourself. Always delegate.
    """,
    sub_agents=[analytics, reporting],
)
