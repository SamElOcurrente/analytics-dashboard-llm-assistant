> **Note:** This repository is a short, self-contained example of the kind of work I do in the
> private repositories of the companies I have worked for. It is not production code and it
> contains no proprietary code, data or models. Paths, datasets and endpoints are placeholders:
> point them to your own data before running anything.

# analytics-dashboard-llm-assistant

A full-stack **analytics dashboard** over any table (CSV, Parquet or a Postgres query) with an
**LLM assistant** that answers questions by calling the same analytics functions the UI uses,
**PDF report export**, and **Keycloak** single sign-on.

```mermaid
flowchart LR
    B[Browser<br/>React + TS + Vite] -->|OIDC login| K[Keycloak]
    B -->|/api + JWT| A[FastAPI + Polars]
    A --> D[(CSV / Parquet / Postgres)]
    A -->|tool calling| L[OpenAI-compatible LLM<br/>vLLM, Ollama, ...]
    A -->|Jinja2 + WeasyPrint| P[PDF report]
```

## Features

- **Backend** (`backend/`): FastAPI + **Polars** (lazy queries), endpoints for schema, summary
  statistics, group-by aggregations and time series. Validates column names against the schema,
  so the UI and the LLM can only ask for what exists.
- **LLM assistant**: the model never writes SQL or code. It gets a small set of **tools**
  (`describe_columns`, `aggregate`, `timeseries`, `top_values`) and the backend executes them, so
  answers are grounded in real numbers. Works with any OpenAI-compatible server (vLLM with a
  tool-calling model, Ollama, a hosted API).
- **PDF export**: an HTML report rendered with Jinja2 (KPIs, tables and matplotlib charts) and
  converted with WeasyPrint.
- **Frontend** (`frontend/`): React + TypeScript + Vite, Recharts, a chat panel for the assistant,
  `keycloak-js` login with PKCE.
- **Auth**: JWT validation against Keycloak's JWKS; can be switched off for local development.

## Run it

```bash
cp .env.example .env          # set DATA_SOURCE and the LLM endpoint; passwords left empty
docker compose up -d --build
```

- UI: http://localhost:5173 (log in with a user created in the Keycloak admin console at
  http://localhost:8080; the realm `dashboard` and its client are imported at start-up).
- API docs: http://localhost:8001/docs

`DATA_SOURCE` can be `/data/your_table.parquet`, `/data/your_table.csv` or
`postgresql://user:pass@host/db::SELECT * FROM your_table`.

Development without Docker:

```bash
cd backend && uv sync --extra dev && AUTH_ENABLED=false DATA_SOURCE=/path/to/your/table.csv uv run uvicorn dashboard.api:app --reload --port 8001
cd frontend && npm install && VITE_AUTH_ENABLED=false npm run dev
```
