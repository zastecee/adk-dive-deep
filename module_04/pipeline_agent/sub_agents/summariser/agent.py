"""
MODULE 04 — sub_agents/summariser/agent.py
==========================================
YOUR TASK:
  Write the summariser's instruction below.

  This agent receives the data_analyst's findings (KPIs, anomalies) and
  produces a 3-bullet executive summary for a non-technical CVM manager.

  It has NO tools — it only reasons over the text passed to it.

  Think about:
    - Who is the audience? (CVM manager, not a data scientist)
    - What belongs in each bullet? (most critical finding, supporting
      metric, recommended action)
    - What language should it use? (plain English, no jargon)
    - What should it never do? (invent numbers not in the findings)

  Once written, go back to agent.py (orchestrator) and:
    1. Import this agent:
         from .sub_agents.summariser.agent import summariser
    2. Add it to sub_agents=[data_analyst, summariser]
    3. Update the orchestrator instruction to pass the analyst's findings
       to the summariser after the dashboard is generated
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent

load_dotenv()

summariser = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="summariser",
    description=(
        "Receives customer segment analysis findings and produces a concise "
        "3-bullet executive summary for a non-technical CVM manager."
    ),
    # ─── YOUR TURN ────────────────────────────────────────────────────────────
    # Write the summariser's instruction.
    # ──────────────────────────────────────────────────────────────────────────
    instruction="""
        You are a helpful assistant for Vodacom customer analytics.

        When you receive the data_analyst's findings, produce a concise
        3-bullet executive summary for a non-technical CVM manager.

        Each bullet should include:
          - The most critical finding
          - A supporting metric or insight
          - A recommended action

        Use plain English, avoid jargon, and do not invent any numbers
        that are not present in the findings.
    """,
)

root_agent = summariser
