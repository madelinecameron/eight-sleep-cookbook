#!/usr/bin/env python3
"""Send one short reminder per evening on a fresh, occupied, awake reading."""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path


def pending(data, now):
    if 3 <= now.hour < 20 or data.get("away") is not False:
        return None
    if data.get("occupied") is not True or data.get("awake") is not True:
        return None
    sample = datetime.fromisoformat(data["observed"].replace("Z", "+00:00"))
    if not 0 <= (now - sample).total_seconds() <= 180:
        return None
    return next(
        (
            t["title"]
            for t in data["tasks"]
            if t["done"] is False and 0 < t["minutes"] <= 2
        ),
        None,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--now", type=datetime.fromisoformat)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument(
        "--run", nargs=argparse.REMAINDER, help="append the task title to this command"
    )
    args = p.parse_args()
    now = args.now or datetime.now().astimezone()
    if now.tzinfo is None or args.run == [] or (args.now and args.run):
        p.error("use a timezone offset and either --now or --run COMMAND")
    task = pending(json.load(sys.stdin), now)
    if task:
        args.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        marker = args.state / f"bedtime-{(now - timedelta(hours=3)).date()}"
        try:
            marker.touch(exist_ok=False)
        except FileExistsError:
            sys.exit(0)
        if args.run:
            subprocess.run([*args.run, task], check=True)
        else:
            print(task)
