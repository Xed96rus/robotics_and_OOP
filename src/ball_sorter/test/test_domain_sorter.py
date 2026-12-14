import unittest
from unittest.mock import create_autospec

from ball_sorter.domain.config import SorterConfig
from ball_sorter.domain.geometry import GraspGeometry
from ball_sorter.domain.models import Ball, Color, Plan, Point
from ball_sorter.domain.sorter import BallSorter
from ball_sorter.domain.targets import TargetSource


class BallSorterTests(unittest.TestCase):
    def setUp(self):
        self.blue = Ball("blue_1", Color.BLUE, Point(0.20, 0.05, 0.03))
        self.red = Ball("red_1", Color.RED, Point(-0.15, 0.08, 0.05))
        self.config = SorterConfig(Point(0.4, 0.2, 0.15), Point(0.4, -0.2, 0.15), 0.1)
        self.geometry = GraspGeometry(self.config)
        self.source = create_autospec(TargetSource, instance=True)
        self.source.current_targets.return_value = [self.blue, self.red]

    def test_builds_plan_for_first_ball_by_default(self):
        sorter = BallSorter(self.source, self.geometry)
        self.assertEqual(sorter.next_plan(), Plan(
            ball=self.blue,
            pregrasp=Point(0.20, 0.05, 0.03 + 0.1),
            grasp=self.blue.position,
            drop=self.config.blue_bin_drop_pose,
        ))

    def test_custom_selector_determines_all_waypoints(self):
        sorter = BallSorter(self.source, self.geometry, selector=lambda balls: balls[-1])
        self.assertEqual(sorter.next_plan(), Plan(
            ball=self.red,
            pregrasp=Point(-0.15, 0.08, 0.05 + 0.1),
            grasp=self.red.position,
            drop=self.config.red_bin_drop_pose,
        ))

    def test_selector_can_decline_all_targets_without_using_geometry(self):
        geometry = create_autospec(GraspGeometry, instance=True)
        sorter = BallSorter(self.source, geometry, selector=lambda balls: None)
        self.assertIsNone(sorter.next_plan())
        self.assertEqual(geometry.method_calls, [])
        self.source.current_targets.assert_called_once_with()

    def test_skips_unknown_color_before_planning(self):
        green = Ball("green_1", "green", self.blue.position)
        self.source.current_targets.return_value = [green, self.red, self.blue]
        sorter = BallSorter(self.source, self.geometry)
        plan = sorter.next_plan()
        self.assertEqual(plan.ball, self.red)
        self.assertEqual(plan.drop, self.config.red_bin_drop_pose)

    def test_only_unknown_colors_yield_no_plan(self):
        self.source.current_targets.return_value = [Ball("green_1", "green", self.red.position)]
        sorter = BallSorter(self.source, self.geometry)
        self.assertIsNone(sorter.next_plan())

    def test_custom_selector_receives_only_supported_targets(self):
        green = Ball("green_1", "green", self.blue.position)
        self.source.current_targets.return_value = [self.red, self.blue, green]

        def choose_last(balls):
            self.assertEqual(balls, [self.red, self.blue])
            return balls[-1]

        sorter = BallSorter(self.source, self.geometry, selector=choose_last)
        self.assertEqual(sorter.next_plan().ball, self.blue)

    def test_reads_one_snapshot_per_call(self):
        self.source.current_targets.side_effect = [[], [self.red]]
        sorter = BallSorter(self.source, self.geometry)
        self.assertIsNone(sorter.next_plan())
        self.source.current_targets.assert_called_once_with()
        self.assertEqual(sorter.next_plan().ball, self.red)
        self.assertEqual(self.source.current_targets.call_count, 2)


class InMemoryTargetSource:
    def __init__(self) -> None:
        self.targets: list[Ball] = []

    def current_targets(self) -> list[Ball]:
        return self.targets.copy()


class BallSorterScenarioTests(unittest.TestCase):
    def test_plans_follow_snapshots_and_preserve_previous_plan(self):
        blue = Ball("blue_1", Color.BLUE, Point(0.20, 0.05, 0.03))
        red = Ball("red_1", Color.RED, Point(-0.15, 0.08, 0.02))
        config = SorterConfig(Point(0.4, 0.2, 0.15), Point(0.4, -0.2, 0.15), 0.1)
        source = InMemoryTargetSource()
        sorter = BallSorter(source, GraspGeometry(config))

        self.assertIsNone(sorter.next_plan())

        source.targets = [blue, red]
        blue_plan = sorter.next_plan()
        expected_blue = Plan(
            ball=blue,
            pregrasp=Point(0.20, 0.05, 0.03 + 0.1),
            grasp=blue.position,
            drop=config.blue_bin_drop_pose,
        )
        self.assertEqual(blue_plan, expected_blue)

        source.targets = [red]
        red_plan = sorter.next_plan()
        self.assertEqual(red_plan, Plan(
            ball=red,
            pregrasp=Point(-0.15, 0.08, 0.02 + 0.1),
            grasp=red.position,
            drop=config.red_bin_drop_pose,
        ))

        self.assertEqual(sorter.next_plan(), red_plan)
        self.assertEqual(blue_plan, expected_blue)
