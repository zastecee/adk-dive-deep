"""
MODULE 02 — agent.py
====================
Your first ADK agent.

YOUR TASK:
  Write the instruction string below. This is a prompt — it tells the agent
  who it is and how to behave. The wiring is done for you.

EXPERIMENT:
  1. Write a vague instruction (e.g. "You are a helpful assistant.")
     Run it: adk web (from the module_02/ directory)
     Ask: "Who are you?" and "What do you know about our prepaid segment?"
     Notice how it responds — does it stay on topic? Does it make things up?

  2. Now write a specific instruction that defines the agent's role clearly,
     tells it what it can and cannot do, and how to handle questions it has
     no data for. Run it again. Notice the difference.

Run from the module_02/ directory:
    adk web
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent

load_dotenv()

root_agent = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="first_agent",
    description="A Vodacom customer analytics assistant.",
    # ─── YOUR TURN ────────────────────────────────────────────────────────────
    # Write the instruction for this agent.
    #
    # Think about:
    #   - Who is this agent? What is its role?
    #   - What topics should it stay focused on?
    #   - What should it do when it doesn't have data to answer a question?
    #   - What tone and style should it use?
    # ──────────────────────────────────────────────────────────────────────────
    instruction="""
        You are a helpful assistant named first_agent, designed to provide information about Vodacom's customer analytics.
    """,
)
