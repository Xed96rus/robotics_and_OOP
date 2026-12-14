import unittest
from dataclasses import FrozenInstanceError

from ball_sorter.domain.models import Ball, Color, Plan, Point


class DomainModelTests(unittest.TestCase):
    def setUp(self):
        self.center = Point(0.20, 0.05, 0.03)
        self.ball = Ball("ball_1", Color.BLUE, self.center)
        self.approach = Point(0.20, 0.05, 0.13)
        self.bin_position = Point(0.40, 0.20, 0.15)
        self.plan = Plan(self.ball, self.approach, self.center, self.bin_position)

    def test_plan_and_nested_values_are_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            self.plan.drop = self.center
        with self.assertRaises(FrozenInstanceError):
            self.plan.ball.color = Color.RED
        with self.assertRaises(FrozenInstanceError):
            self.plan.ball.position.z = 0.0
