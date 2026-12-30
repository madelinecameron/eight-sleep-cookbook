#!/usr/bin/env python3
"""Compare two seven-day windows ending on the last wake date or --end."""

import argparse
import json
import statistics
import sys
from datetime import date, timedelta


def report(nights, end, target):
    by_day = {}
    for row in nights:
        day = date.fromisoformat(row["date"])
        minutes = row.get("minutes")
        if minutes is None:
            continue
        if day in by_day or not 0 < minutes <= 1440:
            raise ValueError(f"Duplicate or invalid night on {day}")
        by_day[day] = row
    lines = []
    medians = []
    for last in (end - timedelta(days=7), end):
        first = last - timedelta(days=6)
        rows = [row for d, row in by_day.items() if first <= d <= last]
        values = [r["minutes"] for r in rows]
        median = statistics.median(values) if values else None
        medians.append(median)
        lines.append(f"{first} through {last}  |  {len(rows)}/7 nights")
        if values:
            gap = sum(max(0, target - m) for m in values)
            lines.append(f"  Median {median:g} min, total below target {gap:g} min")
        for below, label in [(True, "Below target"), (False, "At or above")]:
            tasks = [
                r["tasks"]
                for r in rows
                if r.get("tasks") is not None and (r["minutes"] < target) == below
            ]
            if tasks:
                lines.append(
                    f"  {label}  |  {statistics.mean(tasks):.1f} tasks/day ({len(tasks)} days)"
                )
    if None not in medians:
        lines.append(f"Median change {medians[1] - medians[0]:+g} min")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--target", type=int, default=420, help="minutes per night")
    args = parser.parse_args()
    data = json.load(sys.stdin)
    if not data:
        parser.error("no nights supplied")
    print(
        report(
            data,
            args.end or max(date.fromisoformat(n["date"]) for n in data),
            args.target,
        )
    )
