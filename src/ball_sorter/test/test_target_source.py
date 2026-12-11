import time
import unittest
from uuid import uuid4

import rclpy
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import Header

from ball_sorting_interfaces.msg import DetectedTarget, DetectedTargets
from ball_sorter.domain.models import Ball, Color, Point
from ball_sorter_ros.node import BallSorterNode
from ball_sorter_ros.target_source import RosTargetSource


class RosTargetSourceTests(unittest.TestCase):
    def setUp(self):
        context = Context()
        rclpy.init(context=context)
        self.addCleanup(context.shutdown)
        topic = f"/test_targets_{uuid4().hex}"
        node = rclpy.create_node(
            "test_target_source", context=context,
            cli_args=["--ros-args", "-r", f"/targets_detector/detected_targets:={topic}"],
        )
        self.addCleanup(node.destroy_node)
        self.executor = SingleThreadedExecutor(context=context)
        self.executor.add_node(node)
        self.addCleanup(self.executor.shutdown)
        self.source = RosTargetSource(node, frame_id="test_base", convert=BallSorterNode.balls_from_message)
        self.publisher = node.create_publisher(DetectedTargets, topic, 1)
        self.wait_for(lambda: self.publisher.get_subscription_count() == 1)

    def wait_for(self, condition):
        deadline = time.monotonic() + 5.0
        while not condition():
            if time.monotonic() >= deadline:
                self.fail("Timed out waiting for ROS discovery or snapshot delivery")
            self.executor.spin_once(timeout_sec=0.05)

    def send(self, colors, expected, frame="test_base"):
        message = DetectedTargets(
            header=Header(frame_id=frame),
            targets=[DetectedTarget(name=color, color=color) for color in colors],
        )
        self.publisher.publish(message)
        self.wait_for(lambda: self.source.current_targets() == expected)

    def test_replaces_snapshot_and_returns_independent_list(self):
        red = Ball("red", Color.RED, Point(0.0, 0.0, 0.0))
        blue = Ball("blue", Color.BLUE, Point(0.0, 0.0, 0.0))
        self.assertEqual(self.source.current_targets(), [])
        self.send(["red", "green", "blue"], [red, blue])
        self.source.current_targets().clear()
        self.assertEqual(self.source.current_targets(), [red, blue])
        self.send(["blue"], [blue])
        self.send([], [])
        self.send(["red"], [red])
        self.send(["green"], [])

    def test_wrong_or_missing_frame_clears_snapshot_and_allows_recovery(self):
        red = Ball("red", Color.RED, Point(0.0, 0.0, 0.0))
        for frame in ("camera", ""):
            with self.subTest(frame=frame):
                self.send(["red"], [red])
                self.send(["blue"], [], frame=frame)
        self.send(["red"], [red])
