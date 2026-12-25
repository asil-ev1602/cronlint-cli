'''Tests for cronlint parsing and overlap detection.'''
from __future__ import annotations

import unittest
from datetime import datetime

from cronlint.overlap import find_overlaps
from cronlint.parser import CronError, expand_field, parse_line


class ExpandFieldTest(unittest.TestCase):
    def test_step(self) -> None:
        self.assertEqual(expand_field('minute', '*/15', 0, 59), frozenset({0, 15, 30, 45}))

    def test_range_and_names(self) -> None:
        names = {'jan': 1, 'feb': 2, 'mar': 3}
        self.assertEqual(expand_field('month', 'jan-mar', 1, 12, names), frozenset({1, 2, 3}))

    def test_sunday_alias(self) -> None:
        self.assertEqual(expand_field('weekday', '7', 0, 7), frozenset({0}))

    def test_bad_range(self) -> None:
        with self.assertRaises(CronError):
            expand_field('hour', '5-2', 0, 23)


class ParseLineTest(unittest.TestCase):
    def test_valid_line(self) -> None:
        schedule = parse_line('*/10 8-9 * * mon-fri echo tick', 4)
        assert schedule is not None
        self.assertEqual(schedule.line_no, 4)
        self.assertEqual(schedule.command, 'echo tick')
        self.assertEqual(schedule.weekday, frozenset({1, 2, 3, 4, 5}))

    def test_comment_and_env_are_skipped(self) -> None:
        self.assertIsNone(parse_line('# comment', 1))
        self.assertIsNone(parse_line('PATH=/usr/bin', 2))

    def test_invalid_field_reports_line(self) -> None:
        with self.assertRaises(CronError):
            parse_line('bad * * * * echo nope', 9)


class OverlapTest(unittest.TestCase):
    def test_first_collision_is_reported_once(self) -> None:
        left = parse_line('*/15 * * * * left', 1)
        right = parse_line('0,15 * * * * right', 2)
        assert left and right
        found = find_overlaps([left, right], 30, datetime(2024, 1, 1, 0, 0))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][0], datetime(2024, 1, 1, 0, 0))

    def test_disjoint_schedules(self) -> None:
        left = parse_line('0 0 * * * left', 1)
        right = parse_line('1 0 * * * right', 2)
        assert left and right
        self.assertEqual(find_overlaps([left, right], 60, datetime(2024, 1, 1)), [])

    def test_zero_window_rejected(self) -> None:
        with self.assertRaises(ValueError):
            find_overlaps([], 0, datetime(2024, 1, 1))


if __name__ == '__main__':
    unittest.main()
