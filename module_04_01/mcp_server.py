"""
MODULE 04_01 — mcp_server.py
=============================
Oracle MCP server built with FastMCP.

Exposes two tools to the analytics agent:
  - list_tables  : returns table names in the Oracle schema
  - execute_sql  : runs a SELECT query and returns rows as a list of dicts

ADK launches this file as a subprocess automatically via StdioConnectionParams.

In production, run it as an HTTP service:
    fastmcp run mcp_server.py --transport streamable-http --port 8080
Then swap StdioConnectionParams for StreamableHTTPConnectionParams in the agent.

Configuration (set in .env):
  ORACLE_CONNECTION_STRING  e.g. 127.0.0.1:1521/FREEPDB1
  ORACLE_USERNAME
  ORACLE_PASSWORD
"""

import os
import oracledb
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("oracle-mcp-server")


def get_connection():
    return oracledb.connect(
        user=os.getenv("ORACLE_USERNAME"),
        password=os.getenv("ORACLE_PASSWORD"),
        dsn=os.getenv("ORACLE_CONNECTION_STRING"),
    )


@mcp.tool()
def list_tables() -> list[str]:
    """List all tables in the Oracle schema."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT table_name FROM user_tables ORDER BY table_name")
            return [row[0] for row in cur.fetchall()]


@mcp.tool()
def execute_sql(sql: str) -> list[dict]:
    """
    Execute a read-only SQL SELECT query against the Oracle database.
    Returns results as a list of row dicts.

    Args:
        sql: A SQL SELECT statement to execute.
    """
    if not sql.strip().upper().startswith("SELECT"):
        raise ValueError("Only SELECT statements are allowed.")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            columns = [col[0].lower() for col in cur.description]
            return [dict(zip(columns, row)) for row in cur.fetchall()]


if __name__ == "__main__":
    mcp.run()
