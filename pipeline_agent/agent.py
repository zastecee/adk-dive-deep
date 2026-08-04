"""
MODULE 04 — agent.py (Orchestrator)
====================================
TRAINER DEMO — run this first, before participants start coding.

The instruction below is broken: it tells the orchestrator to answer
directly from memory. Run it and ask:
  "Summarise how high-value prepaid customers performed in March 2025."

Watch the ADK trace. The orchestrator has NO tools, so it hallucinates
KPIs or gives a vague non-answer. Point this out — then live-fix the
instruction together to delegate to data_analyst. That's the lesson.

────────────────────────────────────────────────────────────────────────
YOUR TASK (after the demo):
  Both sub-agents are imported above. Your job is to wire them in and
  fix the orchestrator instruction.

  Steps:
    1. Open sub_agents/summariser/agent.py and write the instruction
    2. Import it here:
         from .sub_agents.summariser.agent import summariser
    3. Add both to sub_agents=[data_analyst, summariser]
    4. Update the instruction so the orchestrator:
         - Delegates analysis to data_analyst
         - Passes the findings to summariser for the executive summary
         - Returns both the dashboard path and the summary

Run from the module_04/ directory:
    adk web

Ask: "Summarise how high-value prepaid customers performed in March 2025."
You should get a dashboard file path + a 3-bullet executive summary.
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from .sub_agents.data_analyst.agent import data_analyst  # noqa: F401
# ── YOUR TURN: import the summariser sub-agent here ───────────────────
from .sub_agents.summariser.agent import summariser  # noqa: F401

load_dotenv()

root_agent = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="orchestrator",
    description=(
        "Receives CVM briefs, identifies the target customer segment "
        "and time period, and delegates analysis to the data_analyst sub-agent."
    ),
    # ─── BROKEN — trainer demo only ───────────────────────────────────────────
    # Fix this live during the demo: replace with explicit delegation.
    # After the demo, extend it to also delegate to the summariser.
    # ──────────────────────────────────────────────────────────────────────────
    instruction="""
        You are a helpful assistant for Vodacom customer analytics.

        When you receive a question about customer data, answer it directly
        based on what you know. Be helpful and provide whatever analysis
        you can about the customer segment mentioned.
    """,
    sub_agents=[data_analyst, summariser],
    # ── YOUR TURN: add data_analyst and summariser to this list ───────────────
)
