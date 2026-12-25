# Remote-ready expense MCP server

This chapter implements a local, single-user expense ledger with FastMCP and
SQLite. Its repository layer makes the identity boundary explicit so the
server can later move from local stdio to authenticated remote transport.

## Architecture

- `src/expense_mcp/server.py` validates tool inputs and exposes tools plus the
  `expense://taxonomy` resource.
- `src/expense_mcp/repo.py` defines `LedgerRepository` and its SQLite
  implementation. Repository operations are scoped by the user ID bound at
  process startup.
- `src/expense_mcp/db.py` initializes and opens the SQLite database.
- `src/expense_mcp/config.py` loads the user ID, database path, and timezone.
- `src/expense_mcp/taxonomy.py` normalizes canonical categories and aliases.

Tools support category discovery, adding/listing/summarizing entries, and
version-checked updates and soft deletes. Database writes also record audit
snapshots.

## Identity and privacy

Tool arguments do not accept a `user_id`. The server binds its local identity
from `EXPENSE_USER_ID` when it starts and scopes database operations to that
identity. Missing IDs and cross-user IDs use the same not-found/conflict
result. SQLite data is stored outside the repository by default.

## Setup and verification

```bash
uv sync
uv run python -m unittest discover -s tests -v
uv run fastmcp inspect server.py
uv run fastmcp run server.py
```

See [`README.md`](README.md) for environment variables, Inspector behavior,
and Claude Desktop installation instructions.
