#!/usr/bin/env python3
"""Poll once per minute. Save the next alarm and run a command seven minutes later."""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def moment(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Alarm and clock timestamps need a UTC offset")
    return dt


def decide(data, now, saved, delay):
    if data.get("away") is not False or data.get("occupied_before", True) is not True:
        return None, "cancel"
    candidates = []
    for alarm in data["alarms"]:
        if not alarm.get("next"):
            continue
        ring = moment(alarm["next"])
        if alarm.get("skipped") is True or alarm.get("enabled") is False:
            if saved == ring:
                saved = None
            continue
        if (
            alarm.get("enabled") is True
            and alarm.get("skipped") is False
            and ring > now
        ):
            candidates.append(ring)
    if saved and saved <= now:
        elapsed = (now - saved).total_seconds()
        if elapsed < delay * 60:
            return saved, "wait"
        if elapsed < (delay + 3) * 60:
            return saved, "start"
    return min(candidates, default=None), "arm" if candidates else "idle"


def poll(data, now, folder, delay, command):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    plan = folder / "next"
    saved = None
    if plan.exists():
        last = json.loads(plan.read_text())
        candidate = moment(last["ring"])
        checked = moment(last["checked"])
        if 0 <= (candidate - checked).total_seconds() <= 180:
            saved = candidate
    ring, action = decide(data, now, saved, delay)
    if ring is None:
        plan.unlink(missing_ok=True)
    elif action == "arm":
        temp = folder / f"next.{os.getpid()}"
        temp.write_text(
            json.dumps({"ring": ring.isoformat(), "checked": now.isoformat()})
        )
        temp.replace(plan)
    if action == "start":
        marker = folder / f"attempt-{ring.date()}"
        try:
            marker.touch(exist_ok=False)
        except FileExistsError:
            return "already attempted"
        if command:
            subprocess.run(command, check=True)
        else:
            return "dry run"
    return action


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--delay", type=int, default=7)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument(
        "--now", type=moment, help="simulate a tick without executing a command"
    )
    p.add_argument("--run", nargs=argparse.REMAINDER)
    args = p.parse_args()
    if args.delay < 0 or args.run == [] or (args.now and args.run):
        p.error("use a nonnegative delay and either --now or --run COMMAND")
    print(
        poll(
            json.load(sys.stdin),
            args.now or datetime.now(timezone.utc),
            args.state,
            args.delay,
            args.run,
        )
    )
