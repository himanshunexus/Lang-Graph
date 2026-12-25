# LLM workflows

This chapter uses Gemini calls inside LangGraph to build multi-step workflows.
The notebooks demonstrate a simple question-answer graph, structured
evaluation, sentiment-based routing, and a generation/evaluation loop.

## Notebooks

- [`2_simple_llm_workflow.ipynb`](2_simple_llm_workflow.ipynb) — a state with
  input and output text flows through one Gemini node.
- [`essay_review.ipynb`](essay_review.ipynb) — Pydantic structured output
  gives each essay evaluator a feedback string and bounded score. Language,
  analysis, and clarity evaluations run in parallel before aggregation.
- [`reviwe&reply.ipynb`](<reviwe&reply.ipynb>) — structured sentiment and
  diagnosis route a review to a positive response or a diagnosed negative
  response.
- [`x_post.ipynb`](x_post.ipynb) — a tweet is generated, evaluated, and
  optimized in a loop until it is approved.

## Configuration

The model calls load environment variables with `python-dotenv`. Set
`GEMINI_API_KEY` in the workspace-root `.env` before running model-backed
cells. Do not put a real key in a notebook or commit it.

Run the notebooks from top to bottom in a Jupyter kernel that has the
workspace dependencies installed. Model-backed cells require network access
and may incur API usage.
