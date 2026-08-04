"""
MODULE 03 — agent.py
====================
YOUR TASK:
  1. Write the docstring for calculate_kpis() in tools.py
  2. Add calculate_kpis to the tools list below

Run from the module_03/ directory:
    adk web

Try asking:
    "What were the KPIs for high_value_prepaid in March 2025?"
    "How did mid_value_prepaid perform in February 2025?"
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
# from .tools import query_customer_data
# ── YOUR TURN: also import calculate_kpis once you've written its docstring ──
from .tools import calculate_kpis

load_dotenv()

root_agent = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="kpi_agent",
    description=(
        "Analyses Vodacom customer segment data. "
        "Fetches records and calculates KPIs including churn rate, ARPU, "
        "top-up frequency, and data usage."
    ),
    instruction="""
        You are a data analyst for Vodacom's customer analytics team.

        You have tools available to fetch customer data and calculate KPIs.
        Use them to answer questions about customer segment performance.

        Never make up numbers. Always use the tools.
        If a tool returns an error key, report it clearly.
    """,
    tools=[calculate_kpis],  # ── YOUR TURN: add calculate_kpis here once you've written its docstring ──
    # ── YOUR TURN: add calculate_kpis here once you've written its docstring ──
)
