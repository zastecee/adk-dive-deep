"""
MODULE 04_01 — tools.py
=======================
One tool for the analytics pipeline:

  execute_python() — run Python (pandas/numpy/plotly) with an optional `sql`
                     parameter that fetches rows directly into the namespace,
                     bypassing the context window entirely.
"""

import json
import os
import traceback
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent.parent / "output"

_BLOCKED_IMPORTS = {
    "os", "sys", "subprocess", "shutil", "glob", "socket",
    "http", "urllib", "requests", "httpx", "ftplib", "smtplib",
    "pickle", "shelve", "dbm", "sqlite3", "ctypes", "cffi",
    "importlib", "pkgutil", "runpy", "code", "codeop",
    "multiprocessing", "threading", "concurrent", "asyncio",
    "signal", "resource", "platform", "builtins",
}

_SAFE_BUILTINS = {
    "abs", "all", "any", "bin", "bool", "bytes", "callable", "chr",
    "complex", "dict", "dir", "divmod", "enumerate", "filter", "float",
    "format", "frozenset", "getattr", "hasattr", "hash", "hex", "int",
    "isinstance", "issubclass", "iter", "len", "list", "map", "max",
    "min", "next", "object", "oct", "ord", "pow", "print", "range",
    "repr", "reversed", "round", "set", "setattr", "slice", "sorted",
    "str", "sum", "tuple", "type", "zip",
    "True", "False", "None",
    "__import__",
    "ValueError", "TypeError", "KeyError", "IndexError",
    "AttributeError", "StopIteration", "Exception", "RuntimeError",
    "NotImplementedError",
}


def _make_safe_open(output_dir: Path):
    """Return an open() replacement that only allows writes inside output_dir."""
    def safe_open(path, mode="r", **kwargs):
        p = Path(path).resolve()
        if any(m in mode for m in ("w", "a", "x")):
            output_dir.mkdir(parents=True, exist_ok=True)
            if not str(p).startswith(str(output_dir.resolve())):
                raise PermissionError(
                    f"Write access denied: '{p}'. "
                    f"Files may only be written to {output_dir}/"
                )
        else:
            raise PermissionError(
                "Read access via open() is not allowed. "
                "Use the sql parameter to fetch data instead."
            )
        return open(p, mode, **kwargs)  # noqa: WPS515
    return safe_open


def _check_ast(code: str) -> str | None:
    """Return an error message if the code contains disallowed constructs."""
    import ast

    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"Syntax error: {e}"

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else ([node.module] if node.module else [])
            )
            for name in names:
                root = (name or "").split(".")[0]
                if root in _BLOCKED_IMPORTS:
                    return f"Import of '{root}' is not allowed in execute_python."

        if isinstance(node, ast.Call):
            func = node.func
            name = None
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            if name in ("exec", "eval", "compile", "__import__", "breakpoint"):
                return f"Call to '{name}' is not allowed in execute_python."

        if isinstance(node, ast.Attribute):
            if node.attr in (
                "__class__", "__bases__", "__subclasses__",
                "__globals__", "__builtins__", "__loader__",
                "__spec__", "__code__", "__func__",
            ):
                return f"Access to '{node.attr}' is not allowed in execute_python."

    return None


def _fetch_rows(sql: str) -> list[dict]:
    """Run a SELECT and return rows as a list of dicts."""
    import oracledb
    conn = oracledb.connect(
        user=os.getenv("ORACLE_USERNAME"),
        password=os.getenv("ORACLE_PASSWORD"),
        dsn=os.getenv("ORACLE_CONNECTION_STRING"),
    )
    with conn, conn.cursor() as cur:
        cur.execute(sql)
        columns = [col[0].lower() for col in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def execute_python(code: str, sql: str | None = None, data: dict | None = None) -> dict:
    """
    Execute Python code for data analysis and visualisation.

    Prefer using the `sql` parameter over `data` whenever you need raw rows —
    it fetches directly into pandas without the rows ever appearing in the
    context window. Use `data` only for small, already-computed values (KPIs,
    aggregates, summary dicts) that you have from a previous tool call.

    Use this tool to:
      - Fetch raw rows and analyse them (correlations, percentiles, cohorts)
      - Build interactive Plotly dashboards saved as self-contained HTML
      - Perform any computation that goes beyond what a single SQL query expresses

    Available in the namespace (pre-imported — do not import them again):
      pd         — pandas
      np         — numpy
      px         — plotly.express   (fast, high-level charts)
      go         — plotly.graph_objects  (full layout control)
      statistics, math
      OUTPUT_DIR — Path to the output folder; use for fig.write_html()

    When sql is provided, the rows are available as `rows` (list of dicts)
    and as `df` (pandas DataFrame) in the code namespace.

    File writes are sandboxed to output/ only.

    The code MUST assign its final result to `result`.
      - For dashboards: save the file and set result to the file path string.
      - For analysis: set result to a dict or scalar with the findings.

    Args:
        code: Python code. Must assign output to `result`.
        sql:  Optional SELECT statement. Rows injected as `rows` and `df`.
              Use this instead of calling execute_sql separately — it keeps
              raw data out of the context window entirely.
        data: Optional dict of small named values injected as local variables.
              Use for passing aggregated results between tool calls, not raw rows.

    Returns:
        dict with 'result' on success, or 'error' on failure.

    Examples:

        # Fetch raw rows via sql and build a Plotly chart — zero context overhead
        execute_python(
            sql="SELECT top_up_count, top_up_amount, churn_flag FROM customers WHERE segment='high_value_prepaid' AND month='2025-03'",
            code=\"\"\"
fig = px.scatter(
    df, x="top_up_amount", y="top_up_count",
    color=df["churn_flag"].map({0: "Retained", 1: "Churned"}),
    color_discrete_map={"Churned": "#E60000", "Retained": "#4CAF50"},
    title="Top-up Behaviour — High Value Prepaid Mar 2025",
    template="plotly_dark",
    labels={"top_up_amount": "ARPU (ZAR)", "top_up_count": "Top-up Frequency"},
)
path = str(OUTPUT_DIR / "topup_scatter.html")
fig.write_html(path)
result = path
\"\"\"
        )

        # Correlation analysis — result returned as dict, not written to disk
        execute_python(
            sql="SELECT top_up_count, top_up_amount, data_usage_mb, churn_flag FROM customers WHERE segment='high_value_prepaid'",
            code=\"\"\"
result = {
    "topup_churn_corr": round(df["top_up_count"].corr(df["churn_flag"]), 4),
    "arpu_churn_corr": round(df["top_up_amount"].corr(df["churn_flag"]), 4),
    "churned_avg_arpu": round(df[df["churn_flag"]==1]["top_up_amount"].mean(), 2),
    "retained_avg_arpu": round(df[df["churn_flag"]==0]["top_up_amount"].mean(), 2),
}
\"\"\"
        )
    """
    import math
    import statistics as _statistics

    try:
        import numpy as np
        import pandas as pd
        import plotly.express as px
        import plotly.graph_objects as go
    except ImportError as e:
        return {"error": f"Missing dependency: {e}. Run: uv add pandas numpy plotly"}

    error = _check_ast(code)
    if error:
        return {"error": f"Security check failed: {error}"}

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    safe_builtins = {k: v for k, v in __builtins__.items() if k in _SAFE_BUILTINS}  # type: ignore[union-attr]
    safe_builtins["open"] = _make_safe_open(OUTPUT_DIR)

    namespace: dict = {
        "__builtins__": safe_builtins,
        "pd": pd,
        "np": np,
        "px": px,
        "go": go,
        "statistics": _statistics,
        "math": math,
        "json": json,
        "OUTPUT_DIR": OUTPUT_DIR,
    }

    if sql:
        if not sql.strip().upper().startswith("SELECT"):
            return {"error": "Only SELECT statements are allowed in the sql parameter."}
        try:
            rows = _fetch_rows(sql)
        except Exception as e:
            return {"error": f"SQL fetch failed: {e}"}
        namespace["rows"] = rows
        namespace["df"] = pd.DataFrame(rows)

    if data:
        namespace.update(data)

    try:
        exec(compile(code, "<execute_python>", "exec"), namespace)  # noqa: S102
    except Exception:
        return {"error": traceback.format_exc()}

    if "result" not in namespace:
        return {"error": "Code did not assign anything to `result`. Add: result = <your output>"}

    raw = namespace["result"]
    try:
        json.dumps(raw)
        return {"result": raw}
    except (TypeError, ValueError):
        return {"result": str(raw)}
