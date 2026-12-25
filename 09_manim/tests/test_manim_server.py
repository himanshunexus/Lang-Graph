import math
import unittest

from manim_server import validate_scene_parameters


class ManimParameterTests(unittest.TestCase):
    def test_valid_rotation_parameters_compute_transformed_vector(self) -> None:
        parameters = validate_scene_parameters(0, -1, 1, 0, 2, 1)
        transformed_x = (
            parameters["a11"] * parameters["vector_x"]
            + parameters["a12"] * parameters["vector_y"]
        )
        transformed_y = (
            parameters["a21"] * parameters["vector_x"]
            + parameters["a22"] * parameters["vector_y"]
        )
        self.assertEqual((transformed_x, transformed_y), (-1, 2))

    def test_non_finite_matrix_value_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "finite number"):
            validate_scene_parameters(math.inf, 0, 0, 1, 1, 1)

    def test_large_transformed_vector_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "too large"):
            validate_scene_parameters(5, 5, 5, 5, 5, 5)


if __name__ == "__main__":
    unittest.main()
