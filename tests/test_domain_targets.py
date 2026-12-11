import unittest

from ball_sorter.domain.models import Ball, Color, Point
from ball_sorter.domain.targets import TargetSource, select_target


class FixedTargetSource:
    def __init__(self, balls: list[Ball]) -> None:
        self.balls = balls

    def current_targets(self) -> list[Ball]:
        return self.balls


class SelectTargetTests(unittest.TestCase):
    def test_empty_list_returns_none(self):
        self.assertIsNone(select_target([]))

    def test_single_ball_is_selected(self):
        ball = Ball("ball_1", Color.BLUE, Point(0.20, 0.05, 0.03))
        self.assertIs(select_target([ball]), ball)

    def test_selects_first_in_source_order_and_preserves_snapshot(self):
        blue = Ball("ball_1", Color.BLUE, Point(0.20, 0.05, 0.03))
        red = Ball("ball_2", Color.RED, Point(0.25, 0.10, 0.03))
        for first, second in ((blue, red), (red, blue)):
            with self.subTest(first=first.name):
                source: TargetSource = FixedTargetSource([first, second])
                snapshot = source.current_targets()
                self.assertIs(select_target(snapshot), first)
                self.assertEqual(snapshot, [first, second])
