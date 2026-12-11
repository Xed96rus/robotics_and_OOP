from .config import SorterConfig
from .models import Color, Point


class GraspGeometry:
    """Calculate sorting waypoints in the scene frame with Z pointing up."""

    def __init__(self, config: SorterConfig) -> None:
        self._config = config

    def pregrasp_pose(self, ball_center: Point) -> Point:
        return Point(
            x=ball_center.x,
            y=ball_center.y,
            z=ball_center.z + self._config.pregrasp_height,
        )

    def grasp_pose(self, ball_center: Point) -> Point:
        return ball_center

    def drop_pose(self, color: Color) -> Point:
        return {
            Color.BLUE: self._config.blue_bin_drop_pose,
            Color.RED: self._config.red_bin_drop_pose,
        }[color]
