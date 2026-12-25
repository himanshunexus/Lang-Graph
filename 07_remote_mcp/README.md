# Local Expense Ledger MCP

This project is a local FastMCP server using SQLite over stdio. It never accepts
a `user_id` from an MCP tool call: each process binds its identity at startup
from `EXPENSE_USER_ID` (default `local_default_user`).

## Setup

```bash
uv sync
```

Optional environment variables:

- `EXPENSE_USER_ID` — local profile identifier bound to this server process.
- `EXPENSE_DB_PATH` — database file path. Default:
  `~/.local/share/expense_mcp/ledger.db`.
- `EXPENSE_TIMEZONE` — IANA timezone for audit timestamps. Default: `UTC`.

The database file is created with owner-only (`0600`) permissions. Logs go to
stderr; stdout is reserved for the MCP stdio protocol.

## Tools and resource

- `list_categories` and the `expense://taxonomy` resource expose canonical labels.
- `add_entry` writes positive integer minor currency units and an ISO `entry_date`.
- `list_entries` and `summarize_entries` use an inclusive start and exclusive end date.
- `update_entry` and `delete_entry` require the current `version`.
- Deletes are soft deletes; create/update/delete operations write before/after audit
  snapshots with actor `local_user`.
- All queries are scoped to the server-bound user. Cross-user IDs return the same
  `not_found_or_conflict` result as missing or stale IDs.

The built-in taxonomy is intentionally small and can be extended in
`src/expense_mcp/taxonomy.py`.

## Test and run

```bash
uv run python -m unittest discover -s tests -v
uv run fastmcp inspect server.py
uv run fastmcp dev inspector server.py
uv run fastmcp run server.py
```

`fastmcp run` starts the stdio server; it does not provide an interactive shell.
Use the Inspector or an MCP client to call its tools.

`fastmcp dev inspector server.py` launches an ad-hoc Inspector session whose
server list is read-only. Inspector cannot save per-server settings such as
the pagination toggle in that session. This does not affect tool calls;
`list_entries` returns its result as a tool response, not as MCP list pages.

To save Inspector server settings, start it with a writable catalog instead:

```bash
npx @modelcontextprotocol/inspector --catalog "$HOME/.mcp-inspector/mcp.json"
```

Add the server in the Inspector UI using the stdio command and arguments from
the Claude Desktop configuration.

## Claude Desktop

From this project directory:

```bash
uv run fastmcp install claude-desktop server.py --project . --name "Expense Tracker Local"
```

If using a non-default profile, pass the same `EXPENSE_USER_ID` to the Claude
server process when installing it. Do not add `user_id` to tool parameters.

## Remote migration seam

`LedgerRepository` includes a `user_id` parameter on every operation. The local
stdio server supplies its startup-bound identity; a future authenticated HTTP
server can supply a verified identity without putting identity in model-visible
tool arguments.
