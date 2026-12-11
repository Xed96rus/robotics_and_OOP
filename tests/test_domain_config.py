import math
import unittest
from dataclasses import FrozenInstanceError, replace

from ball_sorter.domain.config import SorterConfig
from ball_sorter.domain.models import Point


class SorterConfigTests(unittest.TestCase):
    def setUp(self):
        self.blue = Point(0.40, 0.20, 0.15)
        self.red = Point(0.40, -0.20, 0.15)
        self.config = SorterConfig(self.blue, self.red, 0.10)

    def test_valid_config_preserves_scene_parameters(self):
        self.config.validate()
        self.assertEqual(self.config.blue_bin_drop_pose, self.blue)
        self.assertEqual(self.config.red_bin_drop_pose, self.red)
        self.assertEqual(self.config.pregrasp_height, 0.10)

    def test_config_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            self.config.pregrasp_height = 0.20

    def test_rejects_invalid_height_at_creation(self):
        for height in (0.0, -0.1, math.nan, math.inf, -math.inf):
            with self.subTest(height=height), self.assertRaises(ValueError):
                SorterConfig(self.blue, self.red, height)

    def test_rejects_nonfinite_coordinates_in_either_bin(self):
        for field in ("blue_bin_drop_pose", "red_bin_drop_pose"):
            for axis in ("x", "y", "z"):
                for value in (math.nan, math.inf, -math.inf):
                    with self.subTest(field=field, axis=axis, value=value):
                        point = replace(getattr(self.config, field), **{axis: value})
                        with self.assertRaises(ValueError):
                            replace(self.config, **{field: point})
