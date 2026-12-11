import unittest
from dataclasses import FrozenInstanceError, replace

from ball_sorter.domain.models import Ball, Color, Plan, Point


class DomainModelTests(unittest.TestCase):
    def setUp(self):
        self.center = Point(0.20, 0.05, 0.03)
        self.ball = Ball("ball_1", Color.BLUE, self.center)
        self.approach = Point(0.20, 0.05, 0.13)
        self.bin_position = Point(0.40, 0.20, 0.15)
        self.plan = Plan(self.ball, self.approach, self.center, self.bin_position)

    def test_supported_colors(self):
        self.assertEqual(set(Color.__members__), {"BLUE", "RED"})
        self.assertNotEqual(Color.BLUE, Color.RED)

    def test_plan_records_selected_ball_and_waypoints(self):
        self.assertEqual(self.plan.ball.name, "ball_1")
        self.assertEqual(self.plan.ball.color, Color.BLUE)
        self.assertEqual(self.plan.ball.position, self.center)
        self.assertEqual(self.plan.pregrasp, self.approach)
        self.assertEqual(self.plan.grasp, self.center)
        self.assertEqual(self.plan.drop, self.bin_position)
        self.assertEqual((self.center.x, self.center.y, self.center.z), (0.20, 0.05, 0.03))

    def test_plan_and_nested_values_are_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            self.plan.drop = self.center
        with self.assertRaises(FrozenInstanceError):
            self.plan.ball.color = Color.RED
        with self.assertRaises(FrozenInstanceError):
            self.plan.ball.position.z = 0.0

    def test_new_observation_preserves_planned_position(self):
        updated_ball = replace(self.ball, position=Point(0.25, 0.05, 0.03))
        self.assertEqual(updated_ball.name, self.plan.ball.name)
        self.assertNotEqual(updated_ball.position, self.plan.ball.position)
        self.assertEqual(self.plan.ball.position, Point(0.20, 0.05, 0.03))
