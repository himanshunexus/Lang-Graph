# Gemini MCP Client

A small terminal chatbot that connects to a local arithmetic MCP server over
stdio, discovers its tools, gives those tools to Gemini, executes requested
tool calls, and returns the final answer.

This project uses LangChain's current built-in `langchain.mcp.MCPAdapter`.
The older standalone `langchain-mcp-adapters` package shown in some tutorials
has been archived.

## Setup

The Gemini key is loaded from the workspace-root `.env` file at
`../.env` relative to this folder. It should define `GEMINI_API_KEY` (or
`GOOGLE_API_KEY`). The key is read locally and is never printed.

```bash
cd "/Users/mahi../Desktop/LANG GRAPH/08_mcp_client"
uv sync
```

Optional: set `GEMINI_MODEL` in the shell or workspace-root `.env` to override
the default `gemini-3.5-flash-lite`.

## Run

```bash
uv run python client.py
```

Try: `Multiply 12 and 15 using the math tool.` Type `exit` to quit. The client
starts `math_server.py` as an MCP stdio subprocess, so do not start the server
separately.

To inspect the server tools in the MCP Inspector:

```bash
uv run fastmcp dev inspector math_server.py
```

## Test

```bash
uv run python -m unittest discover -s tests -v
uv run fastmcp inspect math_server.py
```
