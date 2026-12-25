# Graph fundamentals

These notebooks introduce LangGraph's `StateGraph`, typed state, node
functions, edges, conditional routing, and parallel execution.

## Examples

### BMI calculation

[`1_bmi_cal.ipynb`](1_bmi_cal.ipynb) passes weight and height through two
nodes. The first calculates BMI; the next adds a category to the shared state.
The final graph result contains both values.

### Quadratic roots

[`quad_root.ipynb`](quad_root.ipynb) formats a quadratic equation, calculates
its discriminant, and uses conditional edges to choose real, repeated, or
non-real roots. It rejects a zero leading coefficient.

### Parallel cricket statistics

[`batmans_parallel.ipynb`](batmans_parallel.ipynb) calculates strike rate,
boundaries per ball, and boundary-run percentage in parallel, then joins the
results in a summary node.

## Concepts to notice

- State is the data passed between graph nodes.
- A node reads state and returns updates.
- Ordinary edges define a fixed sequence; conditional edges select a route.
- Multiple outgoing paths can run independently before a join node.

Open each notebook with the workspace Jupyter environment and run its cells
from top to bottom.
