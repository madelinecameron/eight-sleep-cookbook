import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from connector import eight_sleep


def daily(nights, day):
    for row in sorted(nights, key=lambda row: row["date"]):
        if day - timedelta(days=6) <= date.fromisoformat(row["date"]) <= day:
            yield {
                "day": row["date"],
                "sleep_score": row["sleep_score"],
                "hrv": row["hrv_avg"],
                "average_hr": row["hr_avg"],
                "bedtime": row["bedtime"],
                "wake_time": row["wake_time"],
            }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--daily", action="store_true", help="Print a short entry per day")
    args = p.parse_args()
    day = (
        date.today() - timedelta(days=int(args.daily))
        if args.live
        else date(2026, 4, 12)
    )
    if args.live:
        try:
            nights = eight_sleep.nights(day)
        except eight_sleep.ToolError as error:
            p.error(str(error))
    else:
        sample = json.loads(Path(__file__).with_name("history.json").read_text())
        nights = [eight_sleep.night(row) for row in sample["days"]]
    for row in daily(nights, day) if args.daily else nights:
        print(json.dumps(row))
