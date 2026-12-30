import argparse
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from connector import eight_sleep

TZ = ZoneInfo(os.environ["TZ"]) if os.environ.get("TZ") else None


def week_bounds(now):
    """[start, end) of the week ending now: the last seven days up to now."""
    end = now
    start = datetime.combine(now.date() - timedelta(days=7), now.timetz())
    return start, end


def clock(minutes):
    """Minutes after midnight as 11:40pm; past midnight wraps."""
    minutes = round(minutes) % (24 * 60)
    h, m = divmod(minutes, 60)
    return f"{h % 12 or 12}:{m:02d}{'am' if h < 12 else 'pm'}"


def summarize_sleep(nights, start, end):
    hours, bedtimes = [], []
    for n in nights:
        if not (
            start.date().isoformat() <= (n.get("date") or "") <= end.date().isoformat()
        ):
            continue
        if n.get("time_slept_s"):
            hours.append(n["time_slept_s"] / 3600)
        began = n.get("bedtime")
        if began:
            local = datetime.fromisoformat(began.replace("Z", "+00:00")).astimezone(TZ)
            minutes = local.hour * 60 + local.minute
            bedtimes.append(minutes + 24 * 60 if minutes < 12 * 60 else minutes)
    return {
        "sleep_h": round(sum(hours) / len(hours), 1) if hours else None,
        "bedtime_min": round(sum(bedtimes) / len(bedtimes)) if bedtimes else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    now = datetime.now(TZ) if args.live else datetime(2026, 4, 12, 18)
    start, end = week_bounds(now)
    if args.live:
        try:
            nights = eight_sleep.nights(
                end.date(), (end.date() - start.date()).days + 1
            )
        except eight_sleep.ToolError as error:
            parser.error(str(error))
    else:
        with open(os.path.join(os.path.dirname(__file__), "nights.json")) as source:
            nights = json.load(source)["nights"]
    report = summarize_sleep(nights, start, end)
    bedtime = report["bedtime_min"]
    print(
        json.dumps(
            {
                "sleep_h": report["sleep_h"],
                "bedtime": clock(bedtime) if bedtime is not None else None,
            }
        )
    )
