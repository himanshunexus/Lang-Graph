# Streamlit chatbots

This chapter progresses from a notebook chatbot to several Streamlit
interfaces, including streamed responses, in-memory conversation threads, and
SQLite-backed conversation history.

## Projects

- [`Basic_chatBoat.ipynb`](Basic_chatBoat.ipynb) — a basic LangGraph chat graph
  with message state, a memory checkpointer, and a thread ID.
- [`UI_CHATBOAT/`](UI_CHATBOAT/) — a minimal Streamlit chat interface backed
  by an in-memory checkpointed graph.
- [`CHATBOAT_STREAM/`](CHATBOAT_STREAM/) — streams model message chunks into
  the Streamlit UI; conversation state remains in memory.
- [`CHATBOAT_RESUME_NODB/`](CHATBOAT_RESUME_NODB/) — supports multiple
  conversation threads, but does not persist them across backend restarts.
- [`CHATBOAT_RESUME/`](CHATBOAT_RESUME/) — stores LangGraph checkpoints and
  conversation titles in SQLite, and can restore conversations by thread ID.

## Run a Streamlit project

Install the requirements for the selected app, configure its Gemini key in a
local `.env`, then run from that app's directory. For example:

```bash
cd CHATBOAT_STREAM
../../.venv/bin/streamlit run frontend.py
```

Use the same command from the other app directories. The API-key files and
SQLite conversation database are local runtime data and are intentionally not
part of the public repository.
