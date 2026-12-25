# Notes: Building a LangGraph MCP Client

This guide explains how the client in this folder connects Gemini to both a
local math server and a remote expense server. It focuses on the architecture
and the roles of LangGraph, MCP, and asynchronous Python.

## 1. Why MCP?

Without a shared tool protocol, each chatbot integration needs custom code for
each external service. If an API changes, every client may need a separate
update.

MCP separates tool providers from AI clients:

- An **MCP server** publishes tools and implements their behavior.
- An **MCP client** discovers those tools and sends calls to the server.
- An **AI application** chooses when to call a tool and interprets its result.

The server owns the integration details. Compatible clients can reuse the
same server without reimplementing its API calls.

## 2. Project architecture

```mermaid
flowchart LR
    U[User prompt] --> G[LangGraph]
    G --> L[Gemini with bound MCP tools]
    L -->|tool call| T[ToolNode]
    T -->|stdio| M[Local math MCP server]
    T -->|Streamable HTTP| E[Remote expense MCP server]
    M --> T
    E --> T
    T -->|tool result| G
    G -->|final response| U
```

`client.py` is the orchestrator. `math_server.py` is a separate local process.
The expense server runs elsewhere and is reached over HTTP. This project is
only the client; it does not duplicate or host the expense service.

## 3. MCP transports

### `stdio` for a local process

The client starts `math_server.py` as a child process and communicates with it
over standard input and output. This is a good fit for a local tool because it
does not need a listening network port.

The server path is resolved relative to `client.py`, so the project can be
moved without editing a machine-specific absolute path. MCP protocol messages
use stdout; server diagnostics should go to stderr.

### Streamable HTTP for a remote server

The expense server is configured with a URL and the
`streamable_http` transport. This supports a server hosted separately from the
client. The endpoint can be changed with `EXPENSE_MCP_URL`.

Remote endpoints are external dependencies: they may be unavailable,
require authentication, change their tools, or impose rate limits. Do not send
credentials to an endpoint unless you trust it and know its authentication
requirements.

## 4. Async Python and tool discovery

MCP clients and LangGraph support asynchronous operations. Functions declared
with `async def` can wait for model and network responses without blocking the
event loop.

`build_mcp_client()` describes both server connections. Then
`await client.get_tools()` asks the servers for their available tools. The
adapter converts their MCP tool definitions into LangChain tools, which the
Gemini model and LangGraph `ToolNode` can use.

The math server is launched only when a tool call needs its process. Remote
calls use the configured URL. Tool implementations stay on their respective
servers rather than being copied into the chatbot.

## 5. LangGraph control flow

The graph has two nodes:

1. **`chat_node`** calls Gemini with the current messages and discovered tools.
2. **`tools`** is a `ToolNode` that executes the model's tool calls.

The graph starts at `chat_node`. `tools_condition` examines the assistant
message:

- If it contains tool calls, the graph routes to `tools`.
- If it contains a final answer, the graph ends.

After tool execution, an edge returns control to `chat_node`. Gemini can then
use the tool results, request another tool, or answer the user. This loop is
managed by the graph rather than a manually written tool-call loop.

The `ChatState` message field uses `add_messages`, a reducer that appends new
messages and handles message updates. The graph therefore retains the assistant
tool-call message and matching tool result for the next model invocation.

## 6. Request lifecycle

For a prompt such as “Multiply 12 and 15”:

1. The client creates a `HumanMessage`.
2. LangGraph passes the message to the Gemini-backed chat node.
3. Gemini selects the `multiply` tool and returns a structured tool call.
4. `tools_condition` routes execution to `ToolNode`.
5. `ToolNode` invokes the MCP adapter, which sends the request to the local
   math server over stdio.
6. The server returns the result; the graph adds it as a tool message.
7. Control returns to Gemini, which produces a human-readable answer.

For an expense question, the same flow routes to the remote expense server
using Streamable HTTP.

## 7. Streaming

`graph.astream(..., stream_mode="values")` yields graph states as the run
progresses. The CLI prints assistant messages as they become available. This
shows updates during a multi-step request, including tool calls and the final
response.

The Google model wrapper may return an assistant tool-call message without
displayable text. In that case, the tool result and subsequent assistant
response appear in later graph states.

## 8. Configuration and secrets

- `GEMINI_API_KEY` authenticates the model client. It is loaded with
  `python-dotenv` from the project `.env` or the workspace-root `.env`.
- `GEMINI_MODEL` optionally selects a different Gemini model.
- `EXPENSE_MCP_URL` optionally selects the remote Streamable HTTP endpoint.
- `.env` is ignored by Git. `.env.example` contains placeholders only.

The Gemini key is not included in the MCP server configuration. The local math
server does not need access to model credentials.

The default model is `gemini-3.5-flash-lite`, which has worked with the
workspace's configured key. If you choose a different model, confirm that it
is enabled for your Gemini API account and supports tool calling.

## 9. Error handling and limitations

The graph and MCP adapter surface connection, tool, and model errors to the
caller. The interactive CLI reports a failed prompt and continues, allowing
another prompt without hiding the failure.

The remote endpoint is not controlled by this project. If it becomes
unavailable, configure another Streamable HTTP MCP server with compatible
expense tools. If that server requires authentication, use its documented
credential mechanism and never commit tokens.

This is a learning-oriented terminal client. A production service would also
need operational logging, retry and timeout policies, authentication and
authorization design, input/output limits, and deployment-specific lifecycle
management.

## 10. Key files

| File | Responsibility |
| --- | --- |
| `client.py` | Gemini configuration, MCP connections, LangGraph, CLI |
| `math_server.py` | Local arithmetic MCP tools |
| `pyproject.toml` | Python dependencies and `uv` project metadata |
| `.env.example` | Safe configuration template |
| `tests/test_client.py` | Offline graph and configuration tests |
