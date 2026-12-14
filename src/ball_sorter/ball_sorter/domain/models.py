from dataclasses import dataclass
from enum import Enum, auto


@dataclass(frozen=True)
class Point:
    """Cartesian coordinates in metres in the shared scene frame."""

    x: float
    y: float
    z: float


class Color(Enum):
    BLUE = auto()
    RED = auto()


@dataclass(frozen=True)
class Ball:
    name: str
    color: Color
    position: Point


@dataclass(frozen=True)
class Plan:
    ball: Ball
    pregrasp: Point
    grasp: Point
    drop: Point
