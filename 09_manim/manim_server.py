import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

from fastmcp import FastMCP


PROJECT_DIR = Path(__file__).resolve().parent
SCENE_PATH = PROJECT_DIR / "manim_scene.py"
OUTPUT_DIR = Path(
    os.getenv("MANIM_OUTPUT_DIR", str(PROJECT_DIR / "renders"))
).expanduser()
RENDER_TIMEOUT_SECONDS = 180
MAX_PARAMETER_ABS_VALUE = 5.0

mcp = FastMCP(
    "Local Manim Renderer",
    instructions=(
        "Render a fixed, safe Manim animation showing a 2D vector and a 2x2 "
        "linear transformation. This server accepts numeric scene parameters "
        "only; it does not execute user-provided Python code."
    ),
)


def validate_scene_parameters(
    a11: float,
    a12: float,
    a21: float,
    a22: float,
    vector_x: float,
    vector_y: float,
) -> dict[str, float]:
    parameters = {
        "a11": a11,
        "a12": a12,
        "a21": a21,
        "a22": a22,
        "vector_x": vector_x,
        "vector_y": vector_y,
    }
    for name, value in parameters.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a finite number.")
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number.")
        if abs(value) > MAX_PARAMETER_ABS_VALUE:
            raise ValueError(
                f"{name} must be between {-MAX_PARAMETER_ABS_VALUE:g} "
                f"and {MAX_PARAMETER_ABS_VALUE:g}."
            )

    result_x = a11 * vector_x + a12 * vector_y
    result_y = a21 * vector_x + a22 * vector_y
    if abs(result_x) > 20 or abs(result_y) > 20:
        raise ValueError(
            "The transformed vector is too large to fit clearly in the animation."
        )
    return {name: float(value) for name, value in parameters.items()}


@mcp.tool
def render_linear_transformation(
    a11: float,
    a12: float,
    a21: float,
    a22: float,
    vector_x: float,
    vector_y: float,
) -> dict[str, object]:
    """Render a local MP4 showing a 2x2 matrix transforming a 2D vector."""
    parameters = validate_scene_parameters(
        a11,
        a12,
        a21,
        a22,
        vector_x,
        vector_y,
    )
    result_x = a11 * vector_x + a12 * vector_y
    result_y = a21 * vector_x + a22 * vector_y
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    render_id = uuid4().hex
    output_path = OUTPUT_DIR / f"linear_transformation_{render_id}.mp4"

    environment = os.environ.copy()
    environment["MANIM_TRANSFORM_PARAMS"] = json.dumps(parameters)

    with tempfile.TemporaryDirectory(
        prefix=f".manim-{render_id}-",
        dir=OUTPUT_DIR,
    ) as working_directory:
        command = [
            sys.executable,
            "-m",
            "manim",
            "-ql",
            "--disable_caching",
            "-o",
            "linear_transformation",
            str(SCENE_PATH),
            "LinearTransformationScene",
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=working_directory,
                env=environment,
                capture_output=True,
                text=True,
                timeout=RENDER_TIMEOUT_SECONDS,
                check=False,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "Manim is not installed in this project's environment. "
                "Run `uv sync` and install the system prerequisites listed in README.md."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"Manim rendering exceeded {RENDER_TIMEOUT_SECONDS} seconds."
            ) from exc

        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            raise RuntimeError(
                "Manim rendering failed. Check the Manim/Pango/FFmpeg "
                f"installation. Renderer output: {detail[-4000:]}"
            )

        rendered_videos = list(Path(working_directory).rglob("linear_transformation.mp4"))
        if len(rendered_videos) != 1:
            raise RuntimeError(
                "Manim finished without producing the expected MP4 output."
            )
        shutil.move(str(rendered_videos[0]), output_path)
        output_path.chmod(0o600)

    return {
        "status": "rendered",
        "video_path": str(output_path),
        "matrix": [[a11, a12], [a21, a22]],
        "input_vector": [vector_x, vector_y],
        "transformed_vector": [result_x, result_y],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
