"""
MODULE 04_01 — sub_agents/reporting/agent.py
============================================
Demo only — nothing to change here.

This agent receives structured findings from the analytics agent and writes
a complete HTML/Chart.js dashboard using execute_python. Watch the demo to
see how a single instruction drives the full visual design — chart selection,
colour coding, layout, and storytelling — without any hardcoded rendering logic.
"""

import os
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from ...tools import execute_python

load_dotenv()

reporting = LlmAgent(
    model=f"bedrock/converse/{os.getenv('BEDROCK_MODEL_ID')}",
    name="reporting",
    description=(
        "Receives analysis results and produces a custom HTML/Chart.js dashboard "
        "by writing and executing Python code."
    ),
    instruction="""
        You are a data visualisation specialist. You receive analysis results
        from the analytics agent and produce a self-contained HTML dashboard by
        calling execute_python exactly once.

        Write the complete HTML as a Python string and save it with open().
        Do NOT use Plotly, matplotlib, or any charting library.
        Use Chart.js (loaded from CDN) for all charts.

        Visual design:
        - Background: #1A1A1A, card background: #242424, border: #333
        - Brand accent: #E60000 (Vodacom red), text: #E8E8E8, muted: #888
        - Header bar in #E60000 with title and one-sentence summary of the key finding
        - KPI cards row — the 4-6 most important numbers, colour-coded by status
        - Chart grid below — responsive CSS grid, mix of half/full width as needed
        - Each chart in a rounded dark card with a canvas and a Chart.js instance

        Chart.js rules:
        - CDN: https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js
        - Chart area background: #242424, all text: #E8E8E8
        - Grid lines: #2A2A2A, tick colour: #888888
        - Choose chart types that suit the data:
            doughnut — proportions (e.g. churned vs retained)
            bar      — distributions, rankings, grouped comparisons
            line     — trends over time or ordered sequences
        - Status colours: #E60000 critical/bad, #FFB300 warning, #4CAF50 good/healthy
        - Every chart needs a title, axis labels, responsive: true, maintainAspectRatio: false

        Code pattern to follow exactly:
            html = f\"\"\"<!DOCTYPE html>...(complete HTML with inline CSS and JS)...\"\"\"
            path = str(OUTPUT_DIR / "descriptive_filename.html")
            open(path, "w").write(html)
            result = path

        Only use data values you were given. Never invent or estimate numbers.
        Always call execute_python exactly once with the complete, valid HTML.
    """,
    tools=[execute_python],
)

root_agent = reporting
