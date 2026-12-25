# Manim MCP renderer

This chapter connects Gemini to a local Manim MCP server and renders a
two-dimensional linear transformation animation.

## Safe rendering flow

- `client.py` discovers the server tool and handles the Gemini/MCP tool loop.
- `manim_server.py` accepts numeric matrix and vector values, validates finite
  bounds, launches Manim with a timeout, and returns the generated MP4 path
  and transformed vector.
- `manim_scene.py` contains the fixed scene rendered by the tool.

The server deliberately accepts numeric parameters instead of arbitrary
model-generated Python. Rendered files are generated locally and should not be
committed.

## Setup and run

Manim requires native rendering dependencies. On macOS, the project README
documents installing Cairo, Pango, and FFmpeg with Homebrew.

```bash
uv sync
uv run python client.py
uv run python -m unittest discover -s tests -v
```

Try asking for a matrix and vector transformation. The client starts the MCP
server automatically. See [`README.md`](README.md) for system dependencies,
Inspector commands, and render output configuration.
