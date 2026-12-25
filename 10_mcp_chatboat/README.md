# MCP Chat

A Gemini-powered Streamlit chatbot that connects to three local stdio MCP
servers: math, expenses, and calendar. The expense and calendar servers use
persistent SQLite databases in `data/`; they seed their initial sample records
once and preserve subsequent changes.

## Setup and run

Add `GEMINI_API_KEY=your_key` to `10_mcp_chatboat/.env` or the workspace-root
`.env`, then run. The app defaults to `gemini-3.5-flash-lite` because
`gemini-2.5-flash` returned 404 for the configured API key. Set `GEMINI_MODEL`
in `.env` to override the default if your account supports another model:

```bash
cd "/Users/mahi../Desktop/LANG GRAPH/10_mcp_chatboat"
uv sync
uv run streamlit run app.py
```

The MCP server scripts and database paths are resolved relative to this
project. The key is used only by the chatbot and is not passed to MCP servers.

## Included tools

- **Math:** `add`, `subtract`, `multiply`, `divide`
- **Expenses:** `add_expense`, `get_expenses`, `get_expense_summary`,
  `delete_expense`
- **Calendar:** `schedule_event`, `list_events`, `delete_event`

## Verify

```bash
uv run python -m unittest discover -s tests -v
```
