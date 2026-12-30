import argparse
import json
import os
from datetime import date, datetime, timedelta
from typing import Any

from connector import mcp

SOURCE = "eight_sleep"
STAGES = {"light": "light_s", "deep": "deep_s", "rem": "rem_s", "awake": "awake_s"}


def _seconds_between(start: str | None, end: str | None) -> int | None:
    if not start or not end:
        return None
    return round(
        (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    )


def to_row(night: dict[str, Any]) -> dict[str, Any]:
    """eight-sleep-mcp dates a night by the morning it ends, which is sleep_nights.night too."""
    stages = night.get("stage_minutes") or {}
    row = {
        "night": date.fromisoformat(night["date"]),
        "source": SOURCE,
        "processing": bool(night.get("processing")),
        "sleep_score": night.get("sleep_score"),
        "fitness_score": night.get("fitness_score"),
        "time_in_bed_s": _seconds_between(
            night.get("presence_start"), night.get("presence_end")
        ),
        "time_slept_s": night.get("time_slept_s"),
        "hr_avg": night.get("avg_heart_rate"),
        "hrv_avg": night.get("avg_hrv"),
        "breath_rate_avg": night.get("avg_breath_rate"),
        "bed_temp_c": night.get("bed_temp_c"),
        "room_temp_c": night.get("room_temp_c"),
        "raw": night,
    }
    for stage, column in STAGES.items():
        minutes = stages.get(stage)
        row[column] = round(minutes * 60) if minutes is not None else None
    return row


def _round(value, digits=0):
    if value is None:
        return None
    return round(value, digits) if digits else round(value)


def sleep_row(nights, day):
    """The columns for the wake date; {}
    without one."""
    for n in nights:
        if n.get("night") == day.isoformat():
            return {
                "sleep_score": _round(n.get("sleep_score")),
                "hrv": n.get("hrv_avg"),
                "resting_hr": n.get("hr_avg"),
                "bedtime": n.get("bedtime"),
                "wake_time": n.get("wake_time"),
            }
    return {}


def daily(nights, day):
    for back in range(6, -1, -1):
        morning = day - timedelta(days=back)
        row = sleep_row(nights, morning)
        if row:
            yield {"day": morning.isoformat(), **row}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument(
        "--daily", action="store_true", help="Read the daily metrics from Doctor"
    )
    args = p.parse_args()
    day = date.today() - timedelta(days=1) if args.live else date(2026, 4, 12)
    if args.live:
        if args.daily:
            data = mcp.read(
                os.environ["DOCTOR_MCP_URL"],
                "sleep",
                {"since": (day - timedelta(days=6)).isoformat()},
            )
        else:
            data = mcp.read(
                os.environ["EIGHT_SLEEP_MCP_URL"], "get_sleep_history", {"days": 7}
            )
    else:
        with open(
            os.path.join(
                os.path.dirname(__file__),
                "daily.json" if args.daily else "history.json",
            )
        ) as source:
            data = json.load(source)
    nights = data.get("nights") or []
    rows = daily(nights, day) if args.daily else map(to_row, nights)
    for row in rows:
        print(json.dumps(row, default=str))
