import time
import unittest
from uuid import uuid4

import rclpy
from geometry_msgs.msg import Point, PoseArray
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_msgs.msg import Header

from ball_sorting_interfaces.msg import DetectedTarget, DetectedTargets
from ball_sorter_ros.node import BallSorterNode


class BallSorterNodeTests(unittest.TestCase):
    def test_timer_publishes_configured_plan_only_with_targets(self):
        context = Context()
        rclpy.init(context=context)
        self.addCleanup(context.shutdown)
        prefix = f"/test_{uuid4().hex}"
        node = BallSorterNode(
            context=context,
            cli_args=["--ros-args", "-r", f"/ball_sorter/plan:={prefix}/plan",
                      "-r", f"/targets_detector/detected_targets:={prefix}/targets"],
            parameter_overrides=[
                Parameter("frame_id", value="scene"),
                Parameter("pregrasp_height", value=0.25),
                Parameter("red_bin_drop_pose", value=[0.6, -0.3, 0.1]),
                Parameter("grasp_orientation", value=[1.0, 0.0, 0.0, 0.0]),
                Parameter("plan_period_sec", value=0.02),
            ],
        )
        self.addCleanup(node.destroy_node)
        executor = SingleThreadedExecutor(context=context)
        executor.add_node(node)
        self.addCleanup(executor.shutdown)
        plans = []
        sub = node.create_subscription(PoseArray, prefix + "/plan", plans.append, 10)
        pub = node.create_publisher(DetectedTargets, prefix + "/targets", 1)

        def spin_until(condition):
            deadline = time.monotonic() + 5.0
            while not condition():
                self.assertLess(time.monotonic(), deadline, "Timed out waiting for ROS")
                executor.spin_once(timeout_sec=0.02)

        spin_until(lambda: pub.get_subscription_count() and sub.get_publisher_count())
        end = time.monotonic() + 0.12
        spin_until(lambda: time.monotonic() >= end)
        self.assertEqual(plans, [])

        pub.publish(DetectedTargets(header=Header(frame_id="scene"), targets=[
            DetectedTarget(color="green"),
            DetectedTarget(name="r1", color="red", position=Point(x=0.1, y=0.2, z=0.5)),
        ]))
        spin_until(lambda: len(plans) >= 2)
        for plan in plans:
            self.assertEqual(plan.header.frame_id, "scene")
            self.assertGreater(plan.header.stamp.sec, 0)
            self.assertEqual(
                [(p.position.x, p.position.y, p.position.z) for p in plan.poses],
                [(0.1, 0.2, 0.75), (0.1, 0.2, 0.5), (0.6, -0.3, 0.1)],
            )
            for pose in plan.poses:
                q = pose.orientation
                self.assertEqual((q.x, q.y, q.z, q.w), (1.0, 0.0, 0.0, 0.0))
