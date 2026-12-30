#!/usr/bin/env python3
"""Create an importable calendar reminder unless an existing alarm covers it."""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone


def instant(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Include the UTC offset, e.g. 2026-04-13T09:00-04:00")
    return parsed.astimezone(timezone.utc)


def reminder(meeting, lead, alarms):
    wake = meeting - timedelta(minutes=lead)
    for alarm in alarms:
        if alarm["enabled"] is True and alarm["skipped"] is False and alarm.get("next"):
            delta = wake - instant(alarm["next"])
            if timedelta() <= delta <= timedelta(minutes=15):
                return None
    stamp = wake.strftime("%Y%m%dT%H%M%SZ")
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Sleep Cookbook//Wake//EN",
            "BEGIN:VEVENT",
            f"UID:wake-{stamp}@cookbook.invalid",
            f"DTSTAMP:{now}",
            f"DTSTART:{stamp}",
            "DURATION:PT1M",
            "SUMMARY:Time to get up",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:PT0S",
            "DESCRIPTION:Time to get up",
            "END:VALARM",
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("meeting", type=instant)
    parser.add_argument(
        "--lead",
        type=int,
        default=80,
        help="minutes for preparation, travel and buffer",
    )
    args = parser.parse_args()
    if args.lead <= 0:
        parser.error("lead must be positive")
    event = reminder(args.meeting, args.lead, json.load(sys.stdin))
    if not event:
        print("Already covered by an alarm within 15 minutes", file=sys.stderr)
        sys.exit(0)
    sys.stdout.buffer.write(event.encode())
