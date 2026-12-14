from dataclasses import dataclass
from math import isfinite

from .models import Point


@dataclass(frozen=True)
class SorterConfig:
    blue_bin_drop_pose: Point
    red_bin_drop_pose: Point
    pregrasp_height: float

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if not isfinite(self.pregrasp_height) or self.pregrasp_height <= 0:
            raise ValueError("pregrasp_height must be finite and positive")

        for name, point in (
            ("blue_bin_drop_pose", self.blue_bin_drop_pose),
            ("red_bin_drop_pose", self.red_bin_drop_pose),
        ):
            if not all(isfinite(value) for value in (point.x, point.y, point.z)):
                raise ValueError(f"{name} coordinates must be finite")
