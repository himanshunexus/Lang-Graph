# Gemini + Manim MCP

This project connects Gemini to a local Manim MCP server over stdio. The server
renders a fixed linear-transformation scene from validated numeric inputs; it
does not execute Python code supplied by the model.

The Manim code in the video summary accepts arbitrary Python for execution and
its cleanup tool accepts a caller-provided path. This project intentionally
uses a constrained tool instead.

## System prerequisites (macOS)

Install Manim's native rendering dependencies:

```bash
brew install pkg-config cairo pango ffmpeg
```

## Python setup

The workspace-root `.env` should contain `GEMINI_API_KEY` (or
`GOOGLE_API_KEY`). It is loaded locally by `client.py` and is never printed.

```bash
cd "/Users/mahi../Desktop/LANG GRAPH/09_manim"
uv sync
```

The `uv` project uses Python 3.12 or later. You may set `GEMINI_MODEL` to
override the default `gemini-3.5-flash-lite`.

## Run

```bash
uv run python client.py
```

Try: `Show matrix [[0, -1], [1, 0]] rotating vector [2, 1].`
Type `exit` to quit. The MCP client starts `manim_server.py` automatically.
Rendered MP4 files are saved in `renders/` by default; set `MANIM_OUTPUT_DIR`
to choose another output folder.

## Inspect and test

```bash
uv run fastmcp inspect manim_server.py
uv run fastmcp dev inspector manim_server.py
uv run python -m unittest discover -s tests -v
```

The MCP Inspector can inspect the tool schema without rendering a video. To
render a real animation, the native dependencies and Manim must be installed.
