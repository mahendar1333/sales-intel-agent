# SalesIntel — Enterprise AI Sales Agent

> A production-grade AI chatbot that connects to a CRM database and answers natural language questions about sales pipeline, rep performance, and deal analytics — powered by **LangGraph**, **Groq (Llama 3)**, and **FastAPI**.

---

## Demo

Ask questions like:
- *"Who is the top performing sales rep this quarter?"*
- *"What is the total pipeline value broken down by stage?"*
- *"Show me all deals over $100k currently in Negotiation"*
- *"Which product has the highest win rate?"*
- *"How many activities has Aisha Patel logged this month?"*

The agent figures out the right SQL query, runs it against the database, and returns a business-ready answer — no SQL knowledge required.

---

## Architecture

```
User Query (Natural Language)
        │
        ▼
  ┌─────────────────────────────────────────┐
  │         LangGraph Agent                 │
  │   (Llama 3 70B via Groq API)            │
  │                                         │
  │  Decides whether to:                    │
  │  1. Call schema_tool → inspect DB       │
  │  2. Call sql_query_tool → run SELECT    │
  │  3. Return final answer directly        │
  └─────────┬───────────────────────────────┘
            │
    ┌───────┴────────┐
    │                │
schema_tool    sql_query_tool
    │                │
    └───────┬────────┘
            │
      SQLite CRM Database
      ┌─────────────────┐
      │  sales_reps     │
      │  deals          │
      │  activities     │
      └─────────────────┘
            │
      FastAPI Backend (:8000)
            │
      Chat UI (HTML/JS)
```

### Tech Stack

| Layer | Technology |
|---|---|
| LLM | Llama 3 70B via Groq (free tier) |
| Agent Framework | LangGraph (StateGraph + ToolNode) |
| LLM Orchestration | LangChain |
| Backend API | FastAPI + Uvicorn |
| Database | SQLite (swappable for PostgreSQL) |
| Frontend | Vanilla HTML / CSS / JS |

---

## Project Structure

```
sales-intel-agent/
├── app/
│   ├── agent.py        # LangGraph agent, tools, state graph
│   └── main.py         # FastAPI app and endpoints
├── data/
│   └── seed_db.py      # Seeds SQLite with realistic CRM data
├── frontend/
│   └── index.html      # Chat UI
├── .env.example        # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Quickstart

### 1. Clone and install

```bash
git clone https://github.com/mahendar1333/sales-intel-agent.git
cd sales-intel-agent
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get a free Groq API key

Sign up at [console.groq.com](https://console.groq.com) — free, no credit card required.

### 3. Set up environment

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### 4. Seed the database

```bash
python data/seed_db.py
```

This creates `data/sales.db` with:
- 5 sales reps across 5 regions
- 120 deals with realistic stages, values, and dates
- ~400 sales activities

### 5. Run the server

```bash
uvicorn app.main:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

---

## API Reference

### POST `/chat`

Send a natural language question to the agent.

**Request:**
```json
{
  "message": "Who closed the most deals last quarter?",
  "session_id": "user-123"
}
```

**Response:**
```json
{
  "response": "Based on the database, Sofia Reyes closed the most deals last quarter with 8 Closed Won deals totaling $612,400 in revenue.",
  "session_id": "user-123"
}
```

### GET `/health`
Returns agent and model status.

### GET `/schema`
Returns the full database schema for transparency.

---

## How the Agent Works

The agent uses a **LangGraph StateGraph** with two nodes:

1. **agent node** — calls Llama 3 with the user's question and available tools
2. **tools node** — executes whichever tool the LLM selected

The agent loops between these nodes until it has a final answer:

```
agent → tools → agent → tools → agent → END
```

**Tools available:**
- `schema_tool` — returns CREATE TABLE statements so the agent knows what columns exist
- `sql_query_tool` — executes a SELECT query and returns formatted results (SELECT only, no mutations)

The system prompt instructs the agent to always ground its answers in actual query results and never fabricate data.

---

## Extending This Project

**Swap SQLite for PostgreSQL:**
```python
# In agent.py, replace:
conn = sqlite3.connect(DB_PATH)
# With:
import psycopg2
conn = psycopg2.connect(os.getenv("DATABASE_URL"))
```

**Add conversation memory:**
```python
from langgraph.checkpoint.sqlite import SqliteSaver
memory = SqliteSaver.from_conn_string("data/memory.db")
agent = graph.compile(checkpointer=memory)
```

**Add more tools:**
- `forecast_tool` — runs a regression model on historical deal data
- `export_tool` — exports query results to CSV
- `alert_tool` — flags deals at risk based on activity patterns

---

## Sample Questions to Try

| Category | Question |
|---|---|
| Rep Performance | "Rank all reps by total closed revenue" |
| Pipeline | "What is the weighted pipeline value right now?" |
| Products | "Which product has the highest average deal size?" |
| Activity | "Which rep has the most logged activities this month?" |
| Deals | "Show me all Healthcare deals in the Proposal stage" |
| Win Rate | "What is our overall win rate across all reps?" |

---

## Author

**Mahendar Reddy Lakkireddy**
AI/ML Engineer with 3+ years of experience in LLM agent development, ML pipelines, and enterprise data systems.

[LinkedIn](https://linkedin.com/in/mahendar-reddy) · [GitHub](https://github.com/mahendar1333)
