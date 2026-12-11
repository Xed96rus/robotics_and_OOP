import os
import signal
import subprocess
import time
import unittest
from uuid import uuid4

import rclpy
from geometry_msgs.msg import Point, PoseArray
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import Header

from ball_sorting_interfaces.msg import DetectedTarget, DetectedTargets


class PlanStreamTests(unittest.TestCase):
    def setUp(self):
        # Isolate this run from other detectors and sorters in the workspace.
        prefix = f"/test_{uuid4().hex}"
        targets_topic = prefix + "/targets_detector/detected_targets"
        plan_topic = prefix + "/ball_sorter/plan"
        self.period = 0.05
        self.sorter = subprocess.Popen([
            "ros2", "run", "ball_sorter", "ball_sorter", "--ros-args",
            "-r", f"/targets_detector/detected_targets:={targets_topic}",
            "-r", f"/ball_sorter/plan:={plan_topic}",
            "-p", f"plan_period_sec:={self.period}",
        ], start_new_session=True)
        self.addCleanup(self.stop_sorter)

        context = Context()
        rclpy.init(context=context)
        self.addCleanup(context.shutdown)
        peer = rclpy.create_node("plan_stream_probe", context=context)
        self.addCleanup(peer.destroy_node)
        self.executor = SingleThreadedExecutor(context=context)
        self.executor.add_node(peer)
        self.addCleanup(self.executor.shutdown)
        self.plans = []
        self.publisher = peer.create_publisher(DetectedTargets, targets_topic, 1)
        sub = peer.create_subscription(PoseArray, plan_topic, self.plans.append, 10)
        self.spin_until(lambda: self.publisher.get_subscription_count() and sub.get_publisher_count())

    def stop_sorter(self):
        if self.sorter.poll() is None:
            os.killpg(self.sorter.pid, signal.SIGINT)
            try:
                self.sorter.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(self.sorter.pid, signal.SIGKILL)
                self.sorter.wait()

    def spin_until(self, condition):
        deadline = time.monotonic() + 10
        while not condition():
            self.assertIsNone(self.sorter.poll(), "Sorter exited during the scenario")
            self.assertLess(time.monotonic(), deadline, "Timed out waiting for ROS")
            self.executor.spin_once(timeout_sec=self.period)

    def send(self, *targets):
        self.publisher.publish(DetectedTargets(header=Header(frame_id="base_link"), targets=list(targets)))

    def expect_silence(self):
        # Allow in-flight plans to arrive, then observe eight full timer periods.
        settle = time.monotonic() + 3 * self.period
        self.spin_until(lambda: time.monotonic() >= settle)
        count = len(self.plans)
        end = time.monotonic() + 8 * self.period
        self.spin_until(lambda: time.monotonic() >= end)
        self.assertEqual(len(self.plans), count, "Sorter kept publishing after the snapshot cleared")

    def expect_plan(self, center, drop):
        self.plans.clear()
        self.spin_until(lambda: len(self.plans) >= 2)
        for plan in self.plans:
            self.assertEqual(plan.header.frame_id, "base_link")
            self.assertEqual(len(plan.poses), 3)
            approach, grasp, release = [pose.position for pose in plan.poses]
            self.assertEqual((approach.x, approach.y), (center.x, center.y))
            self.assertAlmostEqual(approach.z, center.z + 0.1)
            self.assertEqual(grasp, center)
            self.assertEqual(release, drop)

    def test_red_then_silence_then_blue(self):
        green = DetectedTarget(name="green_1", color="green")
        red = DetectedTarget(name="red_1", color="red", position=Point(x=0.20, y=0.05, z=0.03))
        blue = DetectedTarget(name="blue_1", color="blue", position=Point(x=0.24, y=0.08, z=0.04))

        self.send(green, red, blue)
        self.expect_plan(red.position, Point(x=0.4, y=-0.2, z=0.15))
        self.send(green)
        self.expect_silence()
        self.send()
        self.expect_silence()
        self.send(blue)
        self.expect_plan(blue.position, Point(x=0.4, y=0.2, z=0.15))
        # Also prove an empty snapshot clears an actively published plan.
        self.send()
        self.expect_silence()
