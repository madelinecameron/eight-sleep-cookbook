import argparse
import json
import sys
from datetime import date
from pathlib import Path

from connector import notify, signals


def card(day, away, meals):
    if day.weekday() >= 5 or away is not False or not meals:
        return None
    meal = meals[day.weekday() % len(meals)]
    return f"Today: {meal['place']} {meal['meal']} ~${meal['price']}. {meal['link']}"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument(
        "--state", default=Path.home() / ".local/state/sleep-cookbook/meal.json"
    )
    p.add_argument("--send", nargs=argparse.REMAINDER)
    args = p.parse_args()
    if args.send is not None and (not args.live or not args.send):
        p.error("--send requires --live and a command")
    if args.live:
        day = date.today()
        if day.weekday() >= 5 or notify.sent(args.state, day):
            sys.exit(0)
        message = card(day, signals.value("away_from_home"), json.load(sys.stdin))
    else:
        meals = json.loads(Path(__file__).with_name("meals.json").read_text())
        day = date(2026, 4, 13)
        message = card(day, False, meals)
    if message:
        notify.deliver(args.send, message, args.state, day)
