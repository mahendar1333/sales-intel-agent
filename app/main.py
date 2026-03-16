"""
main.py  —  FastAPI backend for the Sales Intelligence Agent

Endpoints:
  GET  /              → serves the chat UI (frontend/index.html)
  POST /chat          → sends a message to the LangGraph agent
  GET  /health        → health check
  GET  /schema        → returns DB schema (for debugging/transparency)
"""

import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional
import uvicorn

from app.agent import chat, get_db_schema

app = FastAPI(
    title="SalesIntel — Enterprise Sales AI Agent",
    description="Natural language interface to your CRM database, powered by LangGraph + Groq (Llama 3)",
    version="1.0.0",
)

# Serve frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")


# ─── Request / Response models ────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"

class ChatResponse(BaseModel):
    response: str
    session_id: str


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return FileResponse("frontend/index.html")


@app.get("/health")
def health():
    return {"status": "ok", "model": "llama3-70b-8192 via Groq", "agent": "LangGraph"}


@app.get("/schema")
def schema():
    """Returns the database schema for transparency and debugging."""
    try:
        return JSONResponse({"schema": get_db_schema()})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    """
    Send a natural language question to the SalesIntel agent.

    The agent will:
    1. Inspect the DB schema if needed
    2. Generate and execute a SQL query
    3. Interpret results and return a business-ready answer

    Example questions:
    - "Who is the top performing sales rep this quarter?"
    - "What is the total pipeline value by stage?"
    - "Show me all deals over $100k in the Negotiation stage"
    - "Which product has the highest win rate?"
    - "How many deals does Aisha Patel have open right now?"
    """
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        response = chat(req.message)
        return ChatResponse(response=response, session_id=req.session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
