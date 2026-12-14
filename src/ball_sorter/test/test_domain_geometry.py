import unittest
from dataclasses import replace

from ball_sorter.domain.config import SorterConfig
from ball_sorter.domain.geometry import GraspGeometry
from ball_sorter.domain.models import Color, Point


class GraspGeometryTests(unittest.TestCase):
    def setUp(self):
        self.config = SorterConfig(
            blue_bin_drop_pose=Point(0.40, 0.20, 0.15),
            red_bin_drop_pose=Point(0.40, -0.20, 0.15),
            pregrasp_height=0.10,
        )

    def test_points_for_both_colors_at_same_center(self):
        center = Point(0.20, 0.05, 0.03)
        geometry = GraspGeometry(self.config)
        for color, drop in (
            (Color.BLUE, self.config.blue_bin_drop_pose),
            (Color.RED, self.config.red_bin_drop_pose),
        ):
            with self.subTest(color=color):
                approach = geometry.pregrasp_pose(center)
                self.assertEqual((approach.x, approach.y), (0.20, 0.05))
                self.assertAlmostEqual(approach.z, 0.13)
                self.assertEqual(geometry.grasp_pose(center), center)
                self.assertEqual(geometry.drop_pose(color), drop)

    def test_geometry_uses_supplied_scene_parameters(self):
        config = replace(
            self.config,
            pregrasp_height=0.07,
            red_bin_drop_pose=Point(-0.15, 0.21, 0.09),
        )
        geometry = GraspGeometry(config)
        center = Point(-0.12, 0.18, 0.04)
        approach = geometry.pregrasp_pose(center)
        self.assertEqual((approach.x, approach.y), (center.x, center.y))
        self.assertAlmostEqual(approach.z, 0.11)
        self.assertEqual(geometry.grasp_pose(center), center)
        self.assertEqual(geometry.drop_pose(Color.RED), config.red_bin_drop_pose)
