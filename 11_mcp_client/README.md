# LangGraph MCP Client

An asynchronous terminal chatbot that uses Gemini through LangChain and
connects to tools using the Model Context Protocol (MCP). It connects to a
local arithmetic server over `stdio` and an expense server over
Streamable HTTP.

## Requirements

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/)
- A Gemini API key
- A reachable Streamable HTTP MCP expense server

## Configure

The project looks for `GEMINI_API_KEY` in either `11_mcp_client/.env` or the
workspace-root `.env`. The workspace-root file is already supported; do not
copy your secret into source code or commit it.

Optionally add `EXPENSE_MCP_URL` to the same `.env` file to select a different
Streamable HTTP MCP endpoint. The default is the demonstration endpoint from
the video summary. Set `GEMINI_MODEL` to override the default
`gemini-3.5-flash-lite` model.

To configure this project locally, copy `.env.example` to `.env` and replace
the placeholder key. `.env` is ignored by Git.

## Install and run

From this directory:

```bash
uv sync
uv run python client.py
```

Send one prompt and exit:

```bash
uv run python client.py --prompt "Give me my expenses for November."
```

Run the tests:

```bash
uv run python -m unittest discover -s tests -v
```

The math MCP server is started automatically by the client. The expense
service is remote and must be available at `EXPENSE_MCP_URL`; connection or
tool errors are shown in the terminal.

For the architecture and concepts, see [notes.md](notes.md).
