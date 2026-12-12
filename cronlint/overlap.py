'''Find schedules that fire on the same minute inside a window.'''
from __future__ import annotations

from datetime import datetime, timedelta

from .parser import Schedule


def find_overlaps(
    schedules: list[Schedule],
    window_minutes: int,
    start: datetime,
) -> list[tuple[datetime, Schedule, Schedule]]:
    if window_minutes < 1:
        raise ValueError('window_minutes must be positive')
    cursor = start.replace(second=0, microsecond=0)
    end = cursor + timedelta(minutes=window_minutes)
    seen: set[tuple[int, int]] = set()
    overlaps: list[tuple[datetime, Schedule, Schedule]] = []
    while cursor < end:
        active = [schedule for schedule in schedules if schedule.matches(cursor)]
        for index, left in enumerate(active):
            for right in active[index + 1:]:
                key = (left.line_no, right.line_no)
                if key in seen:
                    continue
                seen.add(key)
                overlaps.append((cursor, left, right))
        cursor += timedelta(minutes=1)
    return overlaps
