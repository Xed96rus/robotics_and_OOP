from collections.abc import Callable

from .geometry import GraspGeometry
from .models import Ball, Color, Plan
from .targets import TargetSource, select_target


class BallSorter:
    def __init__(
        self,
        source: TargetSource,
        geometry: GraspGeometry,
        selector: Callable[[list[Ball]], Ball | None] = select_target,
    ) -> None:
        self._source = source
        self._geometry = geometry
        self._selector = selector

    def next_plan(self) -> Plan | None:
        snapshot = self._source.current_targets()
        candidates = [ball for ball in snapshot if isinstance(ball.color, Color)]
        if not candidates:
            return None

        ball = self._selector(candidates)
        if ball is None:
            return None

        return Plan(
            ball=ball,
            pregrasp=self._geometry.pregrasp_pose(ball.position),
            grasp=self._geometry.grasp_pose(ball.position),
            drop=self._geometry.drop_pose(ball.color),
        )
