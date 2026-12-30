import argparse
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from connector import notify, signals

START = time(21, 0)


def night_of(now):
    """The evening date the night started on, or None before START."""
    if now.time() >= START:
        return now.date()
    if now.hour < 12:
        return now.date() - timedelta(days=1)
    return None


def reminder(tasks, night, in_bed):
    if night is None or in_bed is not True:
        return None
    for task in tasks:
        if task.get("due") and date.fromisoformat(task["due"]) <= night:
            return f"Bedtime: {task['content']}"
    return None


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument(
        "--state", default=Path.home() / ".local/state/sleep-cookbook/bedtime.json"
    )
    p.add_argument("--send", nargs=argparse.REMAINDER)
    args = p.parse_args()
    if args.send is not None and (not args.live or not args.send):
        p.error("--send requires --live and a command")
    if args.live:
        night = night_of(datetime.now())
        if not night or notify.sent(args.state, night):
            sys.exit(0)
        message = reminder(json.load(sys.stdin), night, signals.value("in_bed"))
    else:
        data = json.loads(Path(__file__).with_name("bedtime.json").read_text())
        night = night_of(datetime.fromisoformat(data["now"]))
        message = reminder(data["open_tasks"], night, data["in_bed"])
    if message:
        notify.deliver(args.send, message, args.state, night)
