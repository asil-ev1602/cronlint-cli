'''Parse and validate five-field crontab expressions.'''
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

MONTHS = {
    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
    'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
}
WEEKDAYS = {
    'sun': 0, 'mon': 1, 'tue': 2, 'wed': 3, 'thu': 4, 'fri': 5, 'sat': 6,
}


class CronError(ValueError):
    '''Raised when a crontab field cannot be expanded.'''

    def __init__(self, field: str, token: str, reason: str) -> None:
        self.field = field
        self.token = token
        self.reason = reason
        super().__init__(f'{field}: {reason}: {token!r}')


@dataclass(frozen=True)
class Schedule:
    minute: frozenset[int]
    hour: frozenset[int]
    day: frozenset[int]
    month: frozenset[int]
    weekday: frozenset[int]
    command: str
    line_no: int

    def matches(self, when: datetime) -> bool:
        if when.minute not in self.minute:
            return False
        if when.hour not in self.hour:
            return False
        if when.month not in self.month:
            return False
        dom_ok = when.day in self.day
        dow_ok = (when.isoweekday() % 7) in self.weekday
        dom_any = self.day == frozenset(range(1, 32))
        dow_any = self.weekday == frozenset(range(7))
        if dom_any and dow_any:
            return True
        if dom_any:
            return dow_ok
        if dow_any:
            return dom_ok
        return dom_ok or dow_ok


def _atom(field: str, text: str, low: int, high: int, names: dict[str, int]) -> int:
    key = text.lower()
    if key in names:
        return names[key]
    if not text.isdigit():
        raise CronError(field, text, 'not a number or name')
    value = int(text)
    if not low <= value <= high:
        raise CronError(field, text, f'outside {low}..{high}')
    return value


def expand_field(
    field: str,
    spec: str,
    low: int,
    high: int,
    names: dict[str, int] | None = None,
) -> frozenset[int]:
    if not spec:
        raise CronError(field, spec, 'empty field')
    names = names or {}
    values: set[int] = set()
    for part in spec.split(','):
        if not part:
            raise CronError(field, spec, 'empty list item')
        base, slash, step_text = part.partition('/')
        step = 1
        if slash:
            if not step_text.isdigit():
                raise CronError(field, part, 'step is not a number')
            step = int(step_text)
            if step < 1:
                raise CronError(field, part, 'step must be positive')
        if base == '*':
            start, end = low, high
        elif '-' in base:
            left, right = base.split('-', 1)
            if not left or not right:
                raise CronError(field, part, 'incomplete range')
            start = _atom(field, left, low, high, names)
            end = _atom(field, right, low, high, names)
        else:
            start = end = _atom(field, base, low, high, names)
        if start > end:
            raise CronError(field, part, 'range start after end')
        values.update(range(start, end + 1, step))
    if field == 'weekday':
        values = {0 if value == 7 else value for value in values}
    return frozenset(values)


def parse_line(raw: str, line_no: int) -> Schedule | None:
    text = raw.strip()
    if not text or text.startswith('#'):
        return None
    if '=' in text:
        head = text.split('=', 1)[0].strip()
        if head and head.replace('_', '').isalnum() and not head[0].isdigit():
            return None
    parts = text.split(None, 5)
    if len(parts) != 6:
        raise CronError('line', text, 'expected five fields and a command')
    minute, hour, day, month, weekday, command = parts
    if not command.strip():
        raise CronError('command', command, 'empty command')
    return Schedule(
        minute=expand_field('minute', minute, 0, 59),
        hour=expand_field('hour', hour, 0, 23),
        day=expand_field('day', day, 1, 31),
        month=expand_field('month', month, 1, 12, MONTHS),
        weekday=expand_field('weekday', weekday, 0, 7, WEEKDAYS),
        command=command.strip(),
        line_no=line_no,
    )


def parse_file(path: Path) -> tuple[list[Schedule], list[str]]:
    schedules: list[Schedule] = []
    errors: list[str] = []
    for line_no, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        try:
            schedule = parse_line(raw, line_no)
        except CronError as exc:
            errors.append(f'line {line_no}: {exc}')
            continue
        if schedule is not None:
            schedules.append(schedule)
    return schedules, errors
