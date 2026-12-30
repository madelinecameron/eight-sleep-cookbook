import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from connector import notify


def night_of(now):
    """Keep reminders after midnight on the same evening until local noon."""
    return (now - timedelta(hours=12)).date()


def reminder(tasks, night, target=None):
    for task in tasks:
        if task.get("done", False) is not False:
            continue
        if target is not None and task["content"] != target:
            continue
        if task.get("due") and date.fromisoformat(task["due"]) > night:
            continue
        return f"Still to do: {task['content']}"
    return None


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Remind someone about an unfinished task.")
    p.add_argument(
        "--live", action="store_true", help="Read a JSON task array from stdin"
    )
    p.add_argument("--task", help="Only check this exact task title")
    p.add_argument(
        "--state", default=Path.home() / ".local/state/sleep-cookbook/bedtime.json"
    )
    p.add_argument(
        "--send", nargs=argparse.REMAINDER, help="Append the reminder to this command"
    )
    args = p.parse_args()
    if args.send is not None and (not args.live or not args.send):
        p.error("--send requires --live and a command")
    night = night_of(datetime.now())
    if args.send and notify.sent(args.state, night):
        sys.exit(0)
    if args.live:
        tasks = json.load(sys.stdin)
    else:
        tasks = json.loads(Path(__file__).with_name("bedtime.json").read_text())
    message = reminder(tasks, night, args.task)
    if message:
        notify.deliver(args.send, message, args.state, night)
