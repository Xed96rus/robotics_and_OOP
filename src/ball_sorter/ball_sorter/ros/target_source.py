from collections.abc import Callable

from rclpy.node import Node

from ball_sorting_interfaces.msg import DetectedTargets
from ball_sorter.domain.models import Ball


class RosTargetSource:
    """Expose the latest detector snapshot in the configured scene frame."""

    def __init__(
        self, node: Node, *, convert: Callable[[DetectedTargets], list[Ball]], frame_id: str = "base_link"
    ) -> None:
        self._convert = convert
        self._frame_id = frame_id
        self._logger = node.get_logger()
        self._targets: list[Ball] = []
        self._subscription = node.create_subscription(
            DetectedTargets, "/targets_detector/detected_targets", self._on_message, 1
        )

    def _on_message(self, msg: DetectedTargets) -> None:
        if msg.header.frame_id != self._frame_id:
            self._targets = []
            self._logger.warning(
                f"Cleared targets: expected frame {self._frame_id!r}, "
                f"received {msg.header.frame_id!r}"
            )
            return
        self._targets = self._convert(msg)

    def current_targets(self) -> list[Ball]:
        return self._targets.copy()
