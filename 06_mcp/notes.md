# Model Context Protocol (MCP)

This chapter introduces MCP servers and tools, starting with the Python MCP
SDK and then using FastMCP for a small local stdio server.

## Examples

- [`BASIC_MCP/firstmcp.py`](BASIC_MCP/firstmcp.py) uses the MCP server API to
  expose `roll_dice` and `add_numbers`.
- [`FASTMCP_BASICS/server.py`](FASTMCP_BASICS/server.py) exposes Desk File
  tools: list Desktop item names/types, roll a die, and add two numbers.
  Listing reports names and types without reading file contents.

## Run the FastMCP server

```bash
cd FASTMCP_BASICS
uv sync
uv run fastmcp run server.py
```

The server uses stdio, so an MCP client or Inspector launches it as a child
process. Keep protocol output on stdout and send diagnostics to stderr.

The basic MCP SDK example can be run with the workspace Python environment
after installing its documented `mcp` dependency:

```bash
../.venv/bin/python BASIC_MCP/firstmcp.py
```

Tools are model-callable interfaces. Validate arguments in each tool and
return only the information needed for the requested operation.
