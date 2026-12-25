# Setup and installation check

This chapter is the starting point for the learning workspace. Its notebook
imports `StateGraph` from LangGraph to check that the framework is installed
and importable in the active Jupyter kernel.

## What to check

- Start Jupyter with the workspace's Python environment selected.
- Run the notebook cell and confirm that the LangGraph import completes.
- If the import fails, install the workspace dependencies into the same
  environment that Jupyter is using, then restart the kernel.

## Files

- [`0_test_installation.ipynb`](0_test_installation.ipynb) — minimal
  installation smoke check.

The notebook is intentionally small: later chapters introduce graph state,
nodes, routing, and model integrations.
