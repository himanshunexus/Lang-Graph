# Memory and persistence

This chapter shows how LangGraph checkpointers preserve state between graph
invocations and how thread IDs separate conversations.

## Notebooks

- [`persistence.ipynb`](persistence.ipynb) builds a joke workflow with
  generation and explanation nodes and an `InMemorySaver` checkpointer. It
  invokes the graph with separate thread IDs to demonstrate independent state.
- [`persistence_properties.ipynb`](persistence_properties.ipynb) explores
  checkpointed state, thread configuration, and branching from a saved
  execution.

## Important distinction

`InMemorySaver` stores checkpoints only in the running Python process. It is
useful for learning and quick demos, but its state disappears when the process
restarts. Use a persistent checkpointer when conversations must survive
restarts.

## Concepts to notice

- `thread_id` selects the conversation/checkpoint history.
- A checkpointer saves graph state at execution steps.
- Separate threads keep their state isolated.
- Checkpoints can be inspected and used as a starting point for another
  execution.

The notebooks call Gemini, so configure `GEMINI_API_KEY` in the workspace
`.env` and run them with the workspace Jupyter environment.
