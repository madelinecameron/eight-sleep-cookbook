#!/usr/bin/env python3
"""Build an M3U playlist from a media library and seven nights on stdin."""

import argparse
import json
import sys
from datetime import date, timedelta
from statistics import median


def select(nights, library, budget, day):
    recent = sorted(
        (r["date"], r["minutes"])
        for r in nights
        if r.get("minutes")
        and day - timedelta(days=7) <= date.fromisoformat(r["date"]) < day
    )
    values = [v for _, v in recent]
    quiet = len(values) < 3 or median(values[-2:]) < median(values)
    preferred = "quiet" if quiet else "upbeat"
    seen = set()
    for item in sorted(library, key=lambda x: x["tone"] != preferred):
        path = item["path"]
        if not path or path.startswith("#") or "\n" in path or "\r" in path:
            raise ValueError("Invalid playlist path")
        if item.get("played") and date.fromisoformat(item["played"]) >= day - timedelta(
            days=7
        ):
            continue
        if path not in seen and 0 < item["minutes"] <= budget:
            yield path
            seen.add(path)
            budget -= item["minutes"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=argparse.FileType("r"))
    parser.add_argument("--minutes", type=int, default=30)
    parser.add_argument("--day", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    paths = list(
        select(json.load(sys.stdin), json.load(args.library), args.minutes, args.day)
    )
    if not paths:
        parser.error("no eligible tracks fit")
    print("#EXTM3U", *paths, sep="\n")
