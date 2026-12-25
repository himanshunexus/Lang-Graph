# Tool calling chatbot

[`CHATBOAT_TOOLS/`](CHATBOAT_TOOLS/) combines a Gemini-backed LangGraph
assistant with three tools: web search, a calculator, and a live stock quote
lookup.

## How a request flows

1. Gemini receives the conversation and tool schemas.
2. `tools_condition` routes tool requests to LangGraph's `ToolNode`.
3. Tool results return to the model so it can produce a response.
4. `MemorySaver` keeps conversations separate by thread ID while the process
   is running.

The calculator validates operations and rejects division by zero. Web search
uses DDGS; stock quotes use Yahoo Finance's chart endpoint. External services
can time out or rate-limit, and the backend reports those cases as notices.

## Files

- [`CHATBOAT_TOOLS/backend.py`](CHATBOAT_TOOLS/backend.py) — tools, graph,
  Gemini setup, and chat functions.
- [`CHATBOAT_TOOLS/frontend.py`](CHATBOAT_TOOLS/frontend.py) — Streamlit
  conversation UI.
- [`CHATBOAT_TOOLS/tests/test_backend.py`](CHATBOAT_TOOLS/tests/test_backend.py)
  — focused tool and error-handling tests.

## Run

From this chapter directory, install `CHATBOAT_TOOLS/requirements.txt` into
the workspace environment. Add `GEMINI_API_KEY` to a local `.env` file, then
run:

```bash
cd CHATBOAT_TOOLS
../../.venv/bin/pip install -r requirements.txt
../../.venv/bin/streamlit run frontend.py
```

Run the tests with
`../../.venv/bin/python -m unittest discover -s tests -v`.
