# Gemini MCP client

This chapter builds a terminal client that connects Gemini to a local
arithmetic MCP server using LangChain's `MCPAdapter`.

## Request flow

1. `client.py` starts `math_server.py` over stdio through the adapter.
2. The client discovers the tools and binds them to Gemini.
3. Gemini can request `add_numbers`, `multiply_numbers`, or
   `divide_numbers`.
4. The client executes each tool and sends its result back to the model.
5. The model produces the final conversational response.

The client is asynchronous and keeps the conversation messages so the model
can reason over returned tool results. The local math server rejects
division by zero.

## Setup and run

The project uses `uv` and reads `GEMINI_API_KEY` from the workspace-root
`.env`; do not copy the key into this folder or commit it.

```bash
uv sync
uv run python client.py
uv run python -m unittest discover -s tests -v
```

The client starts the math server automatically. See
[`README.md`](README.md) for tool inspection and model configuration.
