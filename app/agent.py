"""
agent.py  —  LangGraph-based Sales Intelligence Agent

Architecture:
  User query
      |
  LangGraph Agent (Llama-3 via Groq)
      |
  ┌───┴────────────────────┐
  │  Tool: sql_query_tool  │   ← converts NL to SQL, queries SQLite
  │  Tool: schema_tool     │   ← returns DB schema for context
  └───┬────────────────────┘
      |
  Final answer streamed back to FastAPI
"""

import os
import sqlite3
import re
from typing import Annotated, TypedDict, Sequence
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "data/sales.db")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL_NAME = "llama-3.3-70b-versatile"


# ─── Database helpers ────────────────────────────────────────────────────────

def get_db_schema() -> str:
    """Return CREATE TABLE statements for all tables."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY name")
    schema = "\n\n".join(row[0] for row in cur.fetchall() if row[0])
    conn.close()
    return schema


def run_sql(query: str) -> list[dict]:
    """Execute a SELECT query and return rows as list of dicts."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        cur.execute(query)
        rows = [dict(row) for row in cur.fetchall()]
    except Exception as e:
        rows = [{"error": str(e)}]
    finally:
        conn.close()
    return rows


# ─── Tools ───────────────────────────────────────────────────────────────────

@tool
def schema_tool() -> str:
    """
    Returns the full database schema (table names, columns, types).
    Call this first when you need to understand what data is available
    before writing a SQL query.
    """
    return get_db_schema()


@tool
def sql_query_tool(query: str) -> str:
    """
    Executes a SQL SELECT query against the sales CRM database and returns results.

    Args:
        query: A valid SQLite SELECT statement. Do NOT include INSERT, UPDATE, DELETE, or DROP.

    Returns:
        Query results as a formatted string. Limited to 50 rows.
    """
    # Safety: only allow SELECT
    clean = query.strip().upper()
    if not clean.startswith("SELECT"):
        return "Error: Only SELECT queries are permitted."

    rows = run_sql(query)
    if not rows:
        return "No results found."
    if "error" in rows[0]:
        return f"SQL Error: {rows[0]['error']}"

    # Format as readable table
    rows = rows[:50]
    headers = list(rows[0].keys())
    col_widths = {h: max(len(h), max(len(str(r.get(h, ""))) for r in rows)) for h in headers}
    sep = " | ".join("-" * col_widths[h] for h in headers)
    header_row = " | ".join(h.ljust(col_widths[h]) for h in headers)
    data_rows = [
        " | ".join(str(r.get(h, "")).ljust(col_widths[h]) for h in headers)
        for r in rows
    ]
    return "\n".join([header_row, sep] + data_rows)


TOOLS = [schema_tool, sql_query_tool]


# ─── LangGraph Agent ─────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]


SYSTEM_PROMPT = """You are SalesIntel, an enterprise AI assistant for sales analytics.
You have access to a CRM database with three tables:
  - sales_reps (rep_id, name, region, quota)
  - deals (deal_id, rep_id, company, industry, product, stage, deal_value, probability, created_date, close_date)
  - activities (activity_id, deal_id, rep_id, activity_type, activity_date, notes)

Your job:
1. Understand the user's question about sales performance, pipeline, or rep activity.
2. Use schema_tool if you need to inspect the database structure.
3. Use sql_query_tool to query the database with a precise SQLite SELECT statement.
4. Interpret the results and answer clearly and concisely.
5. Always format numbers as currency or percentages where appropriate.
6. If you cannot answer from the data, say so clearly.

Never fabricate data. Always base your answers on actual query results.
"""


def build_agent():
    llm = ChatGroq(
        api_key=GROQ_API_KEY,
        model=MODEL_NAME,
        temperature=0,
    ).bind_tools(TOOLS)

    tool_node = ToolNode(TOOLS)

    def call_model(state: AgentState):
        from langchain_core.messages import SystemMessage
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(state["messages"])
        response = llm.invoke(messages)
        return {"messages": [response]}

    def should_continue(state: AgentState):
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", tool_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


# ─── Public interface ─────────────────────────────────────────────────────────

_agent = None

def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


def chat(user_message: str) -> str:
    """Send a message to the agent and return its final text response."""
    agent = get_agent()
    result = agent.invoke({"messages": [HumanMessage(content=user_message)]})
    final = result["messages"][-1]
    if hasattr(final, "content"):
        return final.content
    return str(final)
