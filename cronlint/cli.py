'''Command line entry point for cronlint.'''
from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

from .overlap import find_overlaps
from .parser import parse_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='cronlint')
    parser.add_argument('path', type=Path, help='crontab file to inspect')
    parser.add_argument('--window', type=int, default=60, help='minutes to scan')
    parser.add_argument('--start', help='ISO timestamp for the scan clock')
    parser.add_argument('--csv', action='store_true', help='emit findings as CSV')
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.window < 1:
        print('cronlint: --window must be positive', file=sys.stderr)
        return 2
    try:
        start = datetime.fromisoformat(args.start) if args.start else datetime.now()
    except ValueError:
        print('cronlint: --start must be an ISO timestamp', file=sys.stderr)
        return 2
    try:
        schedules, errors = parse_file(args.path)
    except OSError as exc:
        print(f'cronlint: {exc}', file=sys.stderr)
        return 2
    rows: list[tuple[str, str, str, str]] = []
    for error in errors:
        rows.append(('invalid', error, '', ''))
    for when, left, right in find_overlaps(schedules, args.window, start):
        rows.append(('overlap', when.isoformat(timespec='minutes'), left.command, right.command))
    if args.csv:
        writer = csv.writer(sys.stdout)
        writer.writerow(['kind', 'detail', 'left', 'right'])
        writer.writerows(rows)
    else:
        for kind, detail, left, right in rows:
            if kind == 'invalid':
                print(f'invalid {detail}')
            else:
                print(f'overlap {detail} {left} <> {right}')
    return 1 if rows else 0


if __name__ == '__main__':
    raise SystemExit(main())
