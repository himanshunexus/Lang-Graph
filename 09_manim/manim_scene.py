import json
import os

import numpy as np
from manim import ApplyMatrix, Arrow, BLUE_D, Create, NumberPlane, Scene, VGroup, YELLOW


class LinearTransformationScene(Scene):
    def construct(self) -> None:
        parameters = json.loads(os.environ["MANIM_TRANSFORM_PARAMS"])
        matrix = np.array(
            [
                [parameters["a11"], parameters["a12"], 0],
                [parameters["a21"], parameters["a22"], 0],
                [0, 0, 1],
            ],
            dtype=float,
        )
        vector = np.array(
            [parameters["vector_x"], parameters["vector_y"], 0],
            dtype=float,
        )

        plane = NumberPlane(
            x_range=[-5, 5, 1],
            y_range=[-5, 5, 1],
            background_line_style={"stroke_color": BLUE_D, "stroke_opacity": 0.6},
        )
        arrow = Arrow(
            start=np.zeros(3),
            end=vector,
            buff=0,
            color=YELLOW,
            stroke_width=6,
        )
        scene_objects = VGroup(plane, arrow)

        self.play(Create(plane), run_time=1)
        self.play(Create(arrow), run_time=0.7)
        self.play(ApplyMatrix(matrix, scene_objects), run_time=2)
        self.wait(1)
