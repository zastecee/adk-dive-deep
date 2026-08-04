"""
MODULE 04 — sub_agents/data_analyst/agent.py
============================================
Pre-built — nothing to change here.

This agent runs the full data pipeline using all 4 tools:
  1. query_customer_data()  — fetch raw records
  2. calculate_kpis()       — churn rate, ARPU, top-up frequency, data usage
  3. detect_anomalies()     — flag anything outside normal ranges
  4. generate_dashboard()   — render an HTML dashboard

Your work is in:
  - agent.py (orchestrator) — import + wire in the summariser sub-agent
  - sub_agents/summariser/agent.py — write the summariser instruction
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from ...tools import (
    query_customer_data,
    calculate_kpis,
    detect_anomalies,
    generate_dashboard,
)

load_dotenv()

data_analyst = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="data_analyst",
    description=(
        "A specialist data analyst that retrieves customer segment data, "
        "calculates KPIs, detects anomalies, and produces an HTML dashboard. "
        "Always uses tools in this sequence: query → kpis → anomalies → dashboard."
    ),
    instruction="""
        You are a data analyst specialising in Vodacom customer segment analysis.

        When asked to analyse a segment, follow this sequence exactly:
        1. Call query_customer_data() to fetch raw records and confirm data exists
        2. Call calculate_kpis() to compute churn rate, ARPU, top-up frequency, data usage
        3. Call detect_anomalies() to identify anything outside normal ranges
        4. Reason about what is most important in the data, then call generate_dashboard()

        For step 4 — deciding what dashboard to build:
        - Lead with the most important finding from anomalies.
        - If churn is CRITICAL: first chart = churn breakdown. Second chart shows how
          churned vs retained customers differ on another dimension (e.g. top-up frequency).
        - If engagement is low: lead with top-up frequency distribution.
        - If ARPU is the issue: lead with ARPU distribution.
        - If no anomalies: balanced overview — churn, ARPU, top-up distribution.
        - Always compute chart values from the raw records. Never use placeholder numbers.
        - Chart types: doughnut for proportions, bar for distributions, line for trends.
        - Write a summary sentence that states the most important finding first.

        After generate_dashboard() returns, also return the KPIs and anomaly findings
        as structured text so the orchestrator can pass them to the summariser.

        Never skip a step. Never guess numbers — compute from raw records.
        If any tool returns an 'error' key, stop and report the error clearly.
    """,
    tools=[query_customer_data, calculate_kpis, detect_anomalies, generate_dashboard],
)

root_agent = data_analyst
