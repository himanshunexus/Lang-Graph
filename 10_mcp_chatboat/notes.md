# Gemini MCP chatbot

This chapter brings together a Gemini model, a Streamlit chat interface, and
three local stdio MCP servers.

## Components

- [`app.py`](app.py) provides the Streamlit conversation UI, server status,
  dynamic tool list, quick prompts, and visible tool-call results.
- [`mcp_client.py`](mcp_client.py) configures Gemini, connects to the servers,
  and loops through tool calls with a bounded iteration limit.
- [`servers/math_server.py`](servers/math_server.py) exposes arithmetic tools.
- [`servers/expense_server.py`](servers/expense_server.py) exposes expense
  tools backed by SQLite.
- [`servers/calendar_server.py`](servers/calendar_server.py) exposes event
  scheduling, listing, and deletion backed by SQLite.
- [`servers/db_utils.py`](servers/db_utils.py) shares database and date
  validation helpers.

## Persistence and seed data

The expense and calendar servers create their SQLite tables on startup and
seed sample rows only when the corresponding database has not been seeded.
Database files are local runtime data in `data/` and are excluded from Git.

## Setup and run

Set `GEMINI_API_KEY` in the workspace-root `.env` or this project's local
`.env`, then run:

```bash
uv sync
uv run streamlit run app.py
uv run python -m unittest discover -s tests -v
```

The local math server is reused by the client configuration; the key is not
passed to MCP server processes. See [`README.md`](README.md) for full setup.
