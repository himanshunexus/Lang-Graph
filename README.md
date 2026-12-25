# LangGraph Learning Workspace

This workspace is arranged from introductory concepts to complete chat apps.

## Learning path

1. **Setup** — [0_test_installation.ipynb](./00_setup/0_test_installation.ipynb)
2. **Graph fundamentals** — learn state and nodes with [1_bmi_cal.ipynb](./01_graph_fundamentals/1_bmi_cal.ipynb), routing with [quad_root.ipynb](./01_graph_fundamentals/quad_root.ipynb), and parallel branches with [batmans_parallel.ipynb](./01_graph_fundamentals/batmans_parallel.ipynb).
3. **LLM workflows** — start with [2_simple_llm_workflow.ipynb](./02_llm_workflows/2_simple_llm_workflow.ipynb), then try [essay_review.ipynb](./02_llm_workflows/essay_review.ipynb), [reviwe&reply.ipynb](./02_llm_workflows/reviwe%26reply.ipynb), and [x_post.ipynb](./02_llm_workflows/x_post.ipynb).
4. **Memory and persistence** — compare [persistence.ipynb](./03_memory_and_persistence/persistence.ipynb) with [persistence_properties.ipynb](./03_memory_and_persistence/persistence_properties.ipynb).
5. **Tool calling** — explore search, calculator, and stock quote tools in [CHATBOAT_TOOLS](./04_tool_calling/CHATBOAT_TOOLS/).
6. **Streamlit chat apps** — progress from [Basic_chatBoat.ipynb](./05_streamlit_chatbots/Basic_chatBoat.ipynb), through [UI_CHATBOAT](./05_streamlit_chatbots/UI_CHATBOAT/), [CHATBOAT_STREAM](./05_streamlit_chatbots/CHATBOAT_STREAM/), and [CHATBOAT_RESUME_NODB](./05_streamlit_chatbots/CHATBOAT_RESUME_NODB/), to SQLite-backed [CHATBOAT_RESUME](./05_streamlit_chatbots/CHATBOAT_RESUME/).
7. **MCP fundamentals** — compare the SDK and FastMCP examples in [06_mcp](./06_mcp/).
8. **Remote-ready tools** — explore the user-scoped SQLite expense ledger in [07_remote_mcp](./07_remote_mcp/).
9. **MCP clients** — connect Gemini to a local server in [08_mcp_client](./08_mcp_client/).
10. **Manim MCP** — render constrained linear-transformation animations in [09_manim](./09_manim/).
11. **MCP chatbot** — combine local math, expenses, calendar, Gemini, and Streamlit in [10_mcp_chatboat](./10_mcp_chatboat/).
12. **LangGraph MCP client** — connect a LangGraph tool loop to local and remote MCP servers in [11_mcp_client](./11_mcp_client/).

## Workspace files

- `.venv/` is a local Python environment and is not included in the repository.
- `.env` files contain local credentials and are not included. Add API keys locally and never commit them.
- `.github/` contains workspace configuration.
- `CHATBOAT_RESUME/chat_history.sqlite` contains local conversation history. It is runtime data and should not be published.

Each chapter folder contains a `notes.md` guide describing its examples,
important code paths, concepts, and run instructions.

Activate the shared environment from the workspace root:

```bash
source .venv/bin/activate
```

Run a Streamlit app from its own directory, for example:

```bash
cd 05_streamlit_chatbots/CHATBOAT_STREAM
../../.venv/bin/streamlit run frontend.py
```

Run the tools chatbot:

```bash
cd 04_tool_calling/CHATBOAT_TOOLS
../../.venv/bin/python backend.py
```

`CHATBOAT_RESUME_NODB` keeps threads in memory. `CHATBOAT_RESUME` stores conversation checkpoints and titles in SQLite.
