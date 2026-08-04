"""
MODULE 04 — tools.py
====================
Complete — nothing to change here. Your work is in agent.py and
sub_agents/data_analyst/agent.py.

Four tools for the full pipeline.

generate_dashboard() is fully dynamic. The agent decides:
  - Which charts to include
  - What data goes in each chart
  - What to highlight and why
  - What the dashboard title and summary say

The tool receives a structured chart specification and renders it into a
self-contained HTML file using Chart.js. The tool knows nothing about
customer segments, KPIs, or business logic — that reasoning all happens
in the agent. This means the same tool works with any dataset: add a
customer reviews dataset tomorrow, and the agent passes new chart specs
to the same generate_dashboard() tool without any changes to the tool itself.

Tools:
  1. query_customer_data()  — fetches raw CSV records
  2. calculate_kpis()       — churn, ARPU, top-up freq, data usage
  3. detect_anomalies()     — flags elevated churn, low engagement, ARPU drops
  4. generate_dashboard()   — renders whatever chart spec the agent provides

Run directly to test without ADK:
    cd module_04
    python -m pipeline_agent.tools
"""

import csv
import json
import statistics
from datetime import datetime
from pathlib import Path

DATA_PATH  = Path(__file__).parent.parent.parent / "data" / "customers.csv"
OUTPUT_DIR = Path(__file__).parent.parent.parent / "output"

VALID_SEGMENTS = [
    "high_value_prepaid",
    "mid_value_prepaid",
    "low_value_prepaid",
]


# ── TOOL 1 ────────────────────────────────────────────────────────────────────

def query_customer_data(segment: str, month: str) -> dict:
    """
    Fetch raw customer records for a specific segment and month.

    Call this FIRST before any analysis. Returns the raw records
    needed by calculate_kpis() and detect_anomalies().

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

        return {"segment": segment, "month": month,
                "record_count": len(records), "records": records}
    except Exception as e:
        return {"error": f"query_customer_data failed: {e}"}


# ── TOOL 2 ────────────────────────────────────────────────────────────────────

def calculate_kpis(segment: str, month: str) -> dict:
    """
    Calculate KPIs for a customer segment: churn rate, ARPU,
    average top-up frequency, and average data usage.

    Call this after query_customer_data() confirms data exists.

    Args:
        segment: Customer segment name
        month:   Month in YYYY-MM format

    Returns:
        dict with: segment, month, customer_count, churn_rate,
        churn_rate_pct, arpu, avg_top_up_count, avg_data_usage_mb.
        Returns an 'error' key if something goes wrong.
    """
    try:
        result = query_customer_data(segment, month)
        if "error" in result:
            return result
        if result["record_count"] == 0:
            return {"error": f"No data for {segment} in {month}"}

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


# ── TOOL 3 ────────────────────────────────────────────────────────────────────

def detect_anomalies(segment: str, month: str) -> dict:
    """
    Identify anomalies in a customer segment: elevated churn,
    low engagement, and ARPU drops below threshold.

    Call this after calculate_kpis() to surface actionable signals.
    Use the anomaly types and severities to decide which charts to
    emphasise when calling generate_dashboard().

    Args:
        segment: Customer segment name
        month:   Month in YYYY-MM format

    Returns:
        dict with: segment, month, anomaly_count, anomalies list.
        Each anomaly has: type, severity ('WARNING'|'CRITICAL'), description, value.
        Returns an 'error' key if something goes wrong.
    """
    try:
        kpis = calculate_kpis(segment, month)
        if "error" in kpis:
            return kpis

        anomalies = []
        churn = kpis["churn_rate"]

        if churn >= 0.25:
            anomalies.append({"type": "churn", "severity": "CRITICAL",
                               "description": f"Churn rate critically high at {kpis['churn_rate_pct']}.",
                               "value": churn})
        elif churn >= 0.15:
            anomalies.append({"type": "churn", "severity": "WARNING",
                               "description": f"Churn rate elevated at {kpis['churn_rate_pct']}.",
                               "value": churn})
        if kpis["avg_top_up_count"] < 2.0:
            anomalies.append({"type": "engagement", "severity": "WARNING",
                               "description": f"Low top-up frequency: {kpis['avg_top_up_count']:.1f}/month.",
                               "value": kpis["avg_top_up_count"]})
        if segment == "high_value_prepaid" and kpis["arpu"] < 50.0:
            anomalies.append({"type": "arpu", "severity": "WARNING",
                               "description": f"ARPU below threshold: ZAR {kpis['arpu']:.2f}.",
                               "value": kpis["arpu"]})

        return {"segment": segment, "month": month,
                "anomaly_count": len(anomalies), "anomalies": anomalies}
    except Exception as e:
        return {"error": f"detect_anomalies failed: {e}"}


# ── TOOL 4 ────────────────────────────────────────────────────────────────────

def generate_dashboard(
    title: str,
    summary: str,
    charts: list,
    anomalies: list,
    filename: str = "dashboard",
) -> dict:
    """
    Render a fully dynamic, interactive HTML dashboard from a chart specification
    provided by the agent. Saves the file to the output/ folder.

    The agent decides everything about the dashboard — which charts to include,
    what data goes in them, what colours to use, and what the summary says.
    This tool is a pure renderer: it takes the spec and produces the HTML.
    It has no knowledge of business logic, KPIs, or segment rules.

    This means the tool works with ANY data the agent has access to — customer
    KPIs, review scores, network metrics, churn data — without any changes.

    Args:
        title:     Dashboard title shown in the header, e.g. "High Value Prepaid — March 2025"
        summary:   One or two sentence plain-text summary of key findings,
                   shown below the header. Written by the agent based on what it found.
        charts:    List of chart specification dicts. Each dict must contain:

                   Required keys:
                     - type (str): Chart type. One of:
                         'bar'       — vertical bar chart
                         'bar_h'     — horizontal bar chart
                         'line'      — line chart (good for trends)
                         'doughnut'  — doughnut / ring chart
                         'pie'       — pie chart
                         'scatter'   — scatter plot (requires x/y data format)
                     - title (str): Chart title shown above the chart
                     - labels (list[str]): X-axis labels or segment names

                   Data keys (provide ONE of these):
                     - data (list[float]): Single dataset — one value per label
                     - datasets (list[dict]): Multiple datasets for grouped/multi-line charts.
                       Each dataset dict must have:
                         - label (str): Dataset name shown in legend
                         - data (list[float]): Values
                         - color (str, optional): Hex colour for this dataset

                   Optional keys:
                     - colors (list[str]): Hex colours per bar/slice, e.g. ["#E60000", "#4CAF50"]
                     - color (str): Single hex colour applied to all bars/the line
                     - width (str): 'full' spans the full row width, 'half' takes half (default: 'half')
                     - y_label (str): Y-axis label
                     - x_label (str): X-axis label
                     - annotation (str): Small text shown below the chart, e.g. "Threshold: 15%"

        anomalies: List of anomaly dicts to show in the anomaly panel at the bottom.
                   Each dict must have:
                     - severity (str): 'CRITICAL' or 'WARNING'
                     - description (str): Human-readable description of the anomaly
                   Pass an empty list [] if there are no anomalies.

        filename:  Base filename for the output file (no extension).
                   Defaults to 'dashboard'. Use something descriptive like
                   'churn_analysis_2025_03' or 'reviews_vs_churn'.

    Returns:
        dict with keys:
          - 'dashboard_path': absolute path to the generated HTML file
          - 'chart_count': number of charts rendered
          - 'anomaly_count': number of anomalies shown
          - 'error': present only if something went wrong

    Examples:

        # Churn-focused dashboard after detecting a CRITICAL churn anomaly
        generate_dashboard(
            title="High Value Prepaid — March 2025",
            summary="Churn is critically elevated at 25.0%. ARPU and engagement are healthy.",
            charts=[
                {
                    "type": "doughnut",
                    "title": "Churn vs Retained",
                    "labels": ["Churned", "Retained"],
                    "data": [19, 57],
                    "colors": ["#E60000", "#2E7D32"],
                    "width": "half"
                },
                {
                    "type": "bar",
                    "title": "Top-up Count for Churned vs Retained Customers",
                    "labels": ["0-2", "3-5", "6-8", "9-11", "12+"],
                    "datasets": [
                        {"label": "Churned", "data": [8, 6, 3, 1, 1], "color": "#E60000"},
                        {"label": "Retained", "data": [5, 14, 20, 12, 6], "color": "#4CAF50"}
                    ],
                    "width": "half"
                },
                {
                    "type": "bar",
                    "title": "ARPU Distribution (ZAR)",
                    "labels": ["0-50", "50-100", "100-200", "200-300", "300+"],
                    "data": [2, 8, 24, 28, 14],
                    "color": "#00B0CA",
                    "width": "full",
                    "annotation": "Threshold: ZAR 50"
                }
            ],
            anomalies=[
                {"severity": "CRITICAL", "description": "Churn rate critically high at 25.0%."}
            ],
            filename="churn_analysis_2025_03"
        )

        # Cross-dataset: customer reviews vs churn (when reviews data is available)
        generate_dashboard(
            title="Customer Reviews vs Churn — Q1 2025",
            summary="Customers with review scores below 3 churn at 3x the rate of satisfied customers.",
            charts=[
                {
                    "type": "bar",
                    "title": "Churn Rate by Review Score",
                    "labels": ["1 star", "2 stars", "3 stars", "4 stars", "5 stars"],
                    "data": [0.48, 0.31, 0.18, 0.09, 0.04],
                    "colors": ["#E60000", "#FF5252", "#FFB300", "#4CAF50", "#2E7D32"],
                    "y_label": "Churn Rate",
                    "annotation": "Threshold: 15% churn"
                },
                {
                    "type": "scatter",
                    "title": "Review Score vs Top-up Amount",
                    "labels": [],
                    "data": [
                        {"x": 1, "y": 45}, {"x": 2, "y": 98}, {"x": 3, "y": 187},
                        {"x": 4, "y": 243}, {"x": 5, "y": 312}
                    ],
                    "color": "#9C2AA0",
                    "x_label": "Review Score", "y_label": "Avg Top-up (ZAR)"
                }
            ],
            anomalies=[
                {"severity": "WARNING", "description": "32% of customers rated below 3 stars."}
            ],
            filename="reviews_vs_churn_q1_2025"
        )
    """
    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        if not charts:
            return {"error": "charts list is empty — provide at least one chart specification"}

        html = _build_html(title, summary, charts, anomalies)
        safe_filename = filename.replace(" ", "_").replace("/", "_")
        path = OUTPUT_DIR / f"{safe_filename}.html"
        path.write_text(html, encoding="utf-8")

        return {
            "dashboard_path": str(path.resolve()),
            "chart_count":    len(charts),
            "anomaly_count":  len(anomalies),
        }

    except Exception as e:
        return {"error": f"generate_dashboard failed: {e}"}


# ── HTML RENDERER ─────────────────────────────────────────────────────────────

def _build_html(title: str, summary: str, charts: list, anomalies: list) -> str:
    generated_at = datetime.now().strftime("%d %B %Y, %H:%M")
    has_anomalies = len(anomalies) > 0
    status_color  = "#E60000" if has_anomalies else "#4CAF50"
    status_label  = f"{len(anomalies)} Anomaly/Anomalies Detected" if has_anomalies else "No Anomalies"

    # Build chart JS blocks
    chart_blocks_js  = ""
    chart_blocks_html = ""
    GRID_COLOR = "#2A2A2A"
    TICK_COLOR = "#888888"

    for i, chart in enumerate(charts):
        cid       = f"chart_{i}"
        ctype     = chart.get("type", "bar")
        ctitle    = chart.get("title", f"Chart {i+1}")
        labels    = chart.get("labels", [])
        width     = chart.get("width", "half")
        y_label   = chart.get("y_label", "")
        x_label   = chart.get("x_label", "")
        annotation = chart.get("annotation", "")
        col_class  = "full" if width == "full" else "half"

        # Resolve datasets
        if "datasets" in chart:
            # Multiple datasets (grouped bar, multi-line)
            ds_list = chart["datasets"]
            DEFAULT_COLORS = ["#E60000", "#00B0CA", "#9C2AA0", "#4CAF50", "#FFB300", "#ABB400"]
            datasets_json = json.dumps([
                {
                    "label": ds.get("label", f"Series {j+1}"),
                    "data": ds.get("data", []),
                    "backgroundColor": ds.get("color", DEFAULT_COLORS[j % len(DEFAULT_COLORS)]) + "CC",
                    "borderColor": ds.get("color", DEFAULT_COLORS[j % len(DEFAULT_COLORS)]),
                    "borderWidth": 2,
                    "borderRadius": 4,
                    "tension": 0.4,
                    "fill": False,
                    "pointBackgroundColor": ds.get("color", DEFAULT_COLORS[j % len(DEFAULT_COLORS)]),
                }
                for j, ds in enumerate(ds_list)
            ])
        elif ctype == "scatter":
            # Scatter uses x/y pairs
            color = chart.get("color", "#E60000")
            raw_data = chart.get("data", [])
            datasets_json = json.dumps([{
                "label": ctitle,
                "data": raw_data,
                "backgroundColor": color + "99",
                "borderColor": color,
                "pointRadius": 6,
                "pointHoverRadius": 8,
            }])
        else:
            # Single dataset
            raw_data = chart.get("data", [])
            color    = chart.get("color", "#E60000")
            colors   = chart.get("colors", [])

            if colors:
                bg_colors = json.dumps([c + "CC" for c in colors])
                bd_colors = json.dumps(colors)
            else:
                bg_colors = json.dumps([color + "CC"] * len(raw_data))
                bd_colors = json.dumps([color] * len(raw_data))

            datasets_json = json.dumps([{
                "data": raw_data,
                "backgroundColor": json.loads(bg_colors),
                "borderColor": json.loads(bd_colors),
                "borderWidth": 2 if ctype in ("line",) else 1,
                "borderRadius": 4 if ctype in ("bar", "bar_h") else 0,
                "tension": 0.4,
                "fill": False,
                "pointBackgroundColor": color,
                "pointRadius": 4,
                "hoverOffset": 6,
            }])

        # Map bar_h to Chart.js indexAxis
        chartjs_type = {
            "bar":      "bar",
            "bar_h":    "bar",
            "line":     "line",
            "doughnut": "doughnut",
            "pie":      "pie",
            "scatter":  "scatter",
        }.get(ctype, "bar")

        index_axis = '"y"' if ctype == "bar_h" else '"x"'
        show_legend = "true" if ("datasets" in chart or ctype in ("doughnut", "pie")) else "false"
        is_polar = ctype in ("doughnut", "pie")
        cutout = '"60%"' if ctype == "doughnut" else '"0%"'

        scales_block = "" if is_polar else f"""
          scales: {{
            x: {{
              indexAxis: {index_axis},
              ticks: {{color:'{TICK_COLOR}', font:{{size:11}}}},
              grid: {{color:'{GRID_COLOR}'}},
              title: {{ display: {'true' if x_label else 'false'}, text: '{x_label}', color: '{TICK_COLOR}' }},
            }},
            y: {{
              ticks: {{color:'{TICK_COLOR}', font:{{size:11}}}},
              grid: {{color:'{GRID_COLOR}'}},
              beginAtZero: true,
              title: {{ display: {'true' if y_label else 'false'}, text: '{y_label}', color: '{TICK_COLOR}' }},
            }},
          }},"""

        chart_blocks_js += f"""
new Chart(document.getElementById('{cid}'), {{
  type: '{chartjs_type}',
  data: {{
    labels: {json.dumps(labels)},
    datasets: {datasets_json},
  }},
  options: {{
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: {index_axis},
    cutout: {cutout},
    plugins: {{
      legend: {{
        display: {show_legend},
        position: 'bottom',
        labels: {{ color: '{TICK_COLOR}', font: {{size: 11}}, padding: 14 }},
      }},
    }},
    {scales_block}
  }},
}});\n"""

        annotation_html = f'<div class="chart-annotation">{annotation}</div>' if annotation else ""

        chart_blocks_html += f"""
    <div class="chart-card {col_class}">
      <div class="chart-title">{ctitle}</div>
      <div class="chart-wrap"><canvas id="{cid}"></canvas></div>
      {annotation_html}
    </div>"""

    # Anomaly panel rows
    anomaly_rows_html = ""
    for a in anomalies:
        sev   = a.get("severity", "WARNING")
        desc  = a.get("description", "")
        icon  = "🔴" if sev == "CRITICAL" else "🟡"
        color = "#FF5252" if sev == "CRITICAL" else "#FFB300"
        anomaly_rows_html += f"""
      <div class="anomaly-row" style="border-left:4px solid {color}">
        <span class="anomaly-icon">{icon}</span>
        <div>
          <div class="anomaly-severity" style="color:{color}">{sev}</div>
          <div class="anomaly-desc">{desc}</div>
        </div>
      </div>"""

    if not anomaly_rows_html:
        anomaly_rows_html = """
      <div class="anomaly-row" style="border-left:4px solid #4CAF50">
        <span class="anomaly-icon">✅</span>
        <div>
          <div class="anomaly-severity" style="color:#4CAF50">ALL CLEAR</div>
          <div class="anomaly-desc">No anomalies detected. Performing within expected ranges.</div>
        </div>
      </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  :root{{--red:#E60000;--dark:#1A1A1A;--card:#242424;--border:#333;--text:#E8E8E8;--muted:#888}}
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{background:var(--dark);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-size:14px;line-height:1.6}}

  .header{{background:var(--red);padding:1.4rem 2rem;display:flex;align-items:flex-start;justify-content:space-between;gap:2rem}}
  .brand{{display:flex;align-items:center;gap:.5rem;margin-bottom:.35rem}}
  .vv{{width:20px;height:20px;background:#fff;border-radius:50%;color:var(--red);font-weight:900;font-size:11px;text-align:center;line-height:20px;flex-shrink:0}}
  .brand-label{{font-size:.7rem;color:rgba(255,255,255,.65);letter-spacing:.12em;text-transform:uppercase}}
  .header h1{{font-size:1.35rem;font-weight:700;color:#fff;letter-spacing:-.02em;line-height:1.2}}
  .header-summary{{font-size:.85rem;color:rgba(255,255,255,.8);margin-top:.4rem;max-width:600px;line-height:1.5}}
  .header-right{{text-align:right;color:rgba(255,255,255,.7);font-size:.78rem;flex-shrink:0}}
  .badge{{display:inline-block;margin-top:.35rem;padding:.2rem .7rem;border-radius:20px;font-size:.72rem;font-weight:600;border:1px solid;white-space:nowrap}}

  .container{{max-width:1200px;margin:0 auto;padding:1.5rem 2rem 3rem}}

  .chart-grid{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:1.25rem}}
  .chart-card{{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:1.1rem}}
  .chart-card.full{{grid-column:span 2}}
  .chart-card.half{{grid-column:span 1}}
  .chart-title{{font-size:.7rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin-bottom:.9rem;font-weight:500}}
  .chart-wrap{{position:relative;height:220px}}
  .chart-annotation{{font-size:.72rem;color:var(--muted);margin-top:.6rem;font-style:italic}}

  .anomaly-panel{{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:1.1rem;margin-bottom:1.25rem}}
  .anomaly-panel-title{{font-size:.7rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin-bottom:.9rem;font-weight:500}}
  .anomaly-row{{display:flex;align-items:flex-start;gap:.9rem;padding:.75rem 1rem;border-radius:6px;background:rgba(255,255,255,.025);margin-bottom:.5rem}}
  .anomaly-row:last-child{{margin-bottom:0}}
  .anomaly-icon{{font-size:1rem;flex-shrink:0;margin-top:2px}}
  .anomaly-severity{{font-size:.7rem;font-weight:700;letter-spacing:.08em}}
  .anomaly-desc{{font-size:.85rem;color:var(--text);margin-top:.1rem}}

  .footer{{text-align:center;color:var(--muted);font-size:.72rem;padding-top:1rem;border-top:1px solid var(--border)}}
</style>
</head>
<body>

<div class="header">
  <div>
    <div class="brand">
      <span class="vv">v</span>
      <span class="brand-label">Vodacom Customer Analytics</span>
    </div>
    <h1>{title}</h1>
    <div class="header-summary">{summary}</div>
  </div>
  <div class="header-right">
    <div>Generated {generated_at}</div>
    <div class="badge" style="color:#fff;background:{status_color}33;border-color:{status_color}66">
      {status_label}
    </div>
  </div>
</div>

<div class="container">
  <div class="chart-grid">
    {chart_blocks_html}
  </div>

  <div class="anomaly-panel">
    <div class="anomaly-panel-title">Anomaly Detection Results</div>
    {anomaly_rows_html}
  </div>

  <div class="footer">
    <span class="vv" style="display:inline-block;vertical-align:middle;margin-right:.3rem">v</span>
    Customer Segment Intelligence Agent &nbsp;·&nbsp; {title}
  </div>
</div>

<script>
{chart_blocks_js}
</script>

</body>
</html>"""


# ── Quick test ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Simulate what the agent would pass after analysing high_value_prepaid
    # with a CRITICAL churn anomaly + a cross-dataset reviews comparison

    result = generate_dashboard(
        title="High Value Prepaid — March 2025",
        summary=(
            "Churn is critically elevated at 25.0%. "
            "Customers with fewer than 3 top-ups churn at 3x the segment average. "
            "ARPU is healthy at ZAR 261."
        ),
        charts=[
            {
                "type": "doughnut",
                "title": "Churn vs Retained",
                "labels": ["Churned", "Retained"],
                "data": [19, 57],
                "colors": ["#E60000", "#2E7D32"],
                "width": "half",
            },
            {
                "type": "bar",
                "title": "Top-up Frequency — Churned vs Retained",
                "labels": ["0-2", "3-5", "6-8", "9-11", "12+"],
                "datasets": [
                    {"label": "Churned",   "data": [9, 5, 3, 1, 1], "color": "#E60000"},
                    {"label": "Retained",  "data": [4, 12, 22, 13, 6], "color": "#2E7D32"},
                ],
                "width": "half",
                "y_label": "Customers",
            },
            {
                "type": "bar",
                "title": "ARPU Distribution (ZAR)",
                "labels": ["0-50", "50-100", "100-200", "200-300", "300-400", "400+"],
                "data": [2, 6, 18, 28, 16, 6],
                "color": "#00B0CA",
                "width": "full",
                "annotation": "All segments above ZAR 50 threshold — ARPU is healthy",
            },
        ],
        anomalies=[
            {"severity": "CRITICAL",
             "description": "Churn rate critically high at 25.0%. Immediate retention action required."},
        ],
        filename="churn_analysis_high_value_2025_03",
    )

    if "error" in result:
        print(f"✗ {result['error']}")
    else:
        print(f"✓ Dashboard saved to:\n  {result['dashboard_path']}")
        print(f"  Charts: {result['chart_count']}  |  Anomalies: {result['anomaly_count']}")
        print("\nOpen the HTML file in your browser.")
