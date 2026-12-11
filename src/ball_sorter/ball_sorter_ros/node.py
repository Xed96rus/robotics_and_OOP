from math import hypot, isclose, isfinite

import rclpy
from geometry_msgs.msg import Point as RosPoint
from geometry_msgs.msg import Pose, PoseArray, Quaternion
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from ball_sorter.domain.config import SorterConfig
from ball_sorter.domain.geometry import GraspGeometry
from ball_sorter.domain.models import Ball, Color, Plan, Point
from ball_sorter.domain.sorter import BallSorter
from ball_sorting_interfaces.msg import DetectedTargets
from .target_source import RosTargetSource


_COLORS_BY_NAME = {color.name.lower(): color for color in Color}


class BallSorterNode(Node):
    def __init__(self, **node_options) -> None:
        super().__init__("ball_sorter", **node_options)
        config = self._load_config()
        self._frame_id = self._parameter("frame_id", "base_link")
        if not self._frame_id.strip():
            raise ValueError("frame_id must be nonempty")
        orientation = self._parameter("grasp_orientation", [0.0, 0.0, 0.0, 1.0])
        if len(orientation) != 4 or not isclose(hypot(*orientation), 1.0, abs_tol=1e-6):
            raise ValueError("grasp_orientation must be a unit quaternion [x, y, z, w]")
        x, y, z, w = orientation
        self._orientation = Quaternion(x=x, y=y, z=z, w=w)
        period = self._parameter("plan_period_sec", 0.1)
        if not isfinite(period) or period <= 0:
            raise ValueError("plan_period_sec must be finite and positive")

        source = RosTargetSource(self, frame_id=self._frame_id, convert=self.balls_from_message)
        self._sorter = BallSorter(source, GraspGeometry(config))
        self._publisher = self.create_publisher(PoseArray, "/ball_sorter/plan", 1)
        self._timer = self.create_timer(period, self._on_timer)
        self.get_logger().info(
            f"Сортировщик готов. Система координат {self._frame_id}, "
            f"период планирования {period:g} с."
        )

    def _parameter(self, name, default):
        return self.declare_parameter(
            name, default, ParameterDescriptor(read_only=True)
        ).value

    def _drop_point(self, name: str, default: list[float]) -> Point:
        coordinates = self._parameter(name, default)
        if len(coordinates) != 3:
            raise ValueError(f"{name} must contain three coordinates [x, y, z]")
        return Point(*coordinates)

    def _load_config(self) -> SorterConfig:
        return SorterConfig(
            blue_bin_drop_pose=self._drop_point("blue_bin_drop_pose", [0.4, 0.2, 0.15]),
            red_bin_drop_pose=self._drop_point("red_bin_drop_pose", [0.4, -0.2, 0.15]),
            pregrasp_height=self._parameter("pregrasp_height", 0.1),
        )

    @staticmethod
    def balls_from_message(msg: DetectedTargets) -> list[Ball]:
        """Convert supported targets to domain balls in detector order."""
        balls = []
        for target in msg.targets:
            color = _COLORS_BY_NAME.get(target.color)
            if color is None:
                continue
            position = target.position
            balls.append(Ball(target.name, color, Point(position.x, position.y, position.z)))
        return balls

    def plan_to_message(self, plan: Plan) -> PoseArray:
        return PoseArray(poses=[
            Pose(position=RosPoint(x=point.x, y=point.y, z=point.z), orientation=self._orientation)
            for point in (plan.pregrasp, plan.grasp, plan.drop)
        ])

    def _on_timer(self) -> None:
        plan = self._sorter.next_plan()
        if plan is not None:
            message = self.plan_to_message(plan)
            message.header.frame_id = self._frame_id
            message.header.stamp = self.get_clock().now().to_msg()
            self._publisher.publish(message)


def main(args=None) -> None:
    rclpy.init(args=args)
    try:
        node = BallSorterNode()
        try:
            rclpy.spin(node)
        finally:
            node.destroy_node()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()
