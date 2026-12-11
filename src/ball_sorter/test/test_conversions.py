import unittest

from geometry_msgs.msg import Point as RosPoint
from ball_sorting_interfaces.msg import DetectedTarget, DetectedTargets

from ball_sorter.domain.models import Ball, Color, Point
from ball_sorter_ros.node import BallSorterNode


class BallsFromMessageTests(unittest.TestCase):
    def test_empty_snapshot(self):
        self.assertEqual(BallSorterNode.balls_from_message(DetectedTargets()), [])

    def test_only_unknown_color(self):
        msg = DetectedTargets(targets=[DetectedTarget(name="green_1", color="green")])
        self.assertEqual(BallSorterNode.balls_from_message(msg), [])

    def test_preserves_detector_order_and_copies_positions(self):
        blue = DetectedTarget(name="b7", color="blue", position=RosPoint(x=-0.2, y=0.1, z=0.03))
        red = DetectedTarget(name="r3", color="red", position=RosPoint(x=0.4, y=-0.2, z=0.05))
        green = DetectedTarget(name="g1", color="green")
        expected_blue = Ball("b7", Color.BLUE, Point(-0.2, 0.1, 0.03))
        expected_red = Ball("r3", Color.RED, Point(0.4, -0.2, 0.05))

        for targets, expected in (
            ([blue, green, red], [expected_blue, expected_red]),
            ([red, green, blue], [expected_red, expected_blue]),
        ):
            with self.subTest(first=targets[0].name):
                self.assertEqual(BallSorterNode.balls_from_message(DetectedTargets(targets=targets)), expected)
