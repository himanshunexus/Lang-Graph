```markdown
# MCP Chat

A Gemini-powered Streamlit chatbot connected to three local **Model Context Protocol (MCP)** servers over `stdio`.

The **Expenses** and **Calendar** servers use persistent SQLite databases stored in `data/`. Initial sample records are seeded once on first run, and all subsequent changes are preserved across sessions.

<br>

## How It Works

```text
Streamlit Chat UI  <──>  Gemini (gemini-3.5-flash-lite)
                              │
                              ▼
                    Local MCP Servers (stdio)
                 ┌────────────┼────────────┐
                 ▼            ▼            ▼
               Math       Expenses     Calendar
            (Stateless)   (SQLite)     (SQLite)

```

## Included Tools

| Server | Persistence | Available Tools |
| --- | --- | --- |
| **Math** | Stateless | `add`, `subtract`, `multiply`, `divide` |
| **Expenses** | SQLite (`data/`) | `add_expense`, `get_expenses`, `get_expense_summary`, `delete_expense` |
| **Calendar** | SQLite (`data/`) | `schedule_event`, `list_events`, `delete_event` |

## Quick Start

### Prerequisites

* **Python** installed
* **[uv](https://docs.astral.sh/uv/)** package manager
* A valid **Gemini API Key**

### 1. Navigate to the project

```bash
cd 10_mcp_chatboat

```

### 2. Add your API key

Create a `.env` file in `10_mcp_chatboat/.env` (or in the workspace root `.env`):

```env
GEMINI_API_KEY=your_key

```

> **Note:** The app defaults to `gemini-3.5-flash-lite`. Your API key is used strictly by the chatbot client and is **not** passed to the MCP servers.

### 3. Install dependencies

```bash
uv sync

```

### 4. Run the app

```bash
uv run streamlit run app.py

```

All MCP server scripts and SQLite database paths are resolved relative to the `10_mcp_chatboat` directory.

## Verification

Run the unit test suite to verify all servers and tools:

```bash
uv run python -m unittest discover -s tests -v

```

## Async LangGraph MCP client

The [`11_mcp_client/`](11_mcp_client/) project demonstrates an asynchronous
LangGraph client that connects to a local math MCP server over `stdio` and a
remote expense MCP server over Streamable HTTP. Its
[notes](11_mcp_client/notes.md) explain the architecture, graph flow, and
configuration.
