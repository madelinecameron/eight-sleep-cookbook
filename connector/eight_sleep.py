"""Read the official Eight Sleep tools through a signed-in MCPorter connection."""

import json
import os
import re
import subprocess
from datetime import date, timedelta


class ToolError(Exception):
    pass


def run(*args, timeout=90):
    try:
        result = subprocess.run(
            ["mcporter", *args], capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError:
        raise ToolError(
            "Install MCPorter and sign in first. See connector/README.md."
        ) from None
    except subprocess.TimeoutExpired:
        raise ToolError("MCPorter timed out.") from None
    if result.returncode:
        raise ToolError(
            result.stderr.strip() or "Check the connection with mcporter list --schema."
        )
    try:
        data = json.loads(result.stdout)
    except ValueError:
        raise ToolError("Expected JSON from MCPorter. Check the tool output.") from None
    if isinstance(data, dict) and (data.get("issue") or data.get("isError")):
        raise ToolError("MCP call failed. Check the server and account permissions.")
    return data


def call(tool, arguments=None, *, server=None, timeout=90):
    if tool in {"get_sleep_days", "list_alarms", "get_device_status"}:
        server = os.getenv("EIGHT_SERVER", "eight-official")
    elif not server or tool not in {"roku_status", "roku_play_youtube"}:
        raise ToolError("Unsupported tool or missing Roku connection.")
    return run(
        "call",
        f"{server}.{tool}",
        "--args",
        json.dumps(arguments or {}),
        "--no-oauth",
        "--output",
        "json",
        timeout=timeout,
    )


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def field(obj, *names):
    if not isinstance(obj, dict):
        return None
    fields = {key(k): v for k, v in obj.items()}
    for name in names:
        if key(name) in fields:
            return fields[key(name)]
    return None


def records(data, *names):
    rows = data if isinstance(data, list) else field(data, *names, "data")
    if isinstance(rows, dict):
        rows = field(rows, *names)
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise ToolError(
            f"Expected a list of {names[0]}. Check the response in MCPorter."
        )
    return rows


def sleep_args(start, end):
    server = os.getenv("EIGHT_SERVER", "eight-official")
    schema = run("list", server, "--schema", "--json", "--no-oauth")
    tool = next(
        (t for t in schema.get("tools", []) if t["name"] == "get_sleep_days"), None
    )
    if not tool:
        raise ToolError("get_sleep_days is unavailable. Check read_sleep permission.")
    inputs = tool.get("inputSchema", {})
    args = {}
    for name in inputs.get("properties", {}):
        if key(name) in ("start", "startdate", "from", "fromdate", "since"):
            args[name] = start.isoformat()
        elif key(name) in ("end", "enddate", "to", "todate", "until"):
            args[name] = end.isoformat()
        elif key(name) in ("days", "numberofdays", "lastdays"):
            args[name] = max((end - start).days + 1, (date.today() - start).days + 1)
    missing = set(inputs.get("required", [])) - args.keys()
    if missing:
        raise ToolError(f"Unrecognized get_sleep_days inputs: {sorted(missing)}")
    return args


def night(row):
    day = field(row, "date", "day", "sleep_date", "night")
    seconds = field(
        row,
        "time_slept_s",
        "sleep_duration_seconds",
        "total_sleep_seconds",
        "time_asleep_seconds",
        "sleep_duration_s",
        "total_sleep_time_seconds",
    )
    minutes = field(
        row,
        "sleep_duration_minutes",
        "time_asleep_minutes",
        "total_sleep_minutes",
        "sleep_minutes",
        "minutes_asleep",
    )
    if seconds is None and type(minutes) in (int, float):
        seconds = minutes * 60
    if (
        not isinstance(day, str)
        or type(seconds) not in (int, float)
        or not 0 <= seconds <= 86400
    ):
        raise ToolError(
            "Check the sleep date and duration units in get_sleep_days. See connector/README.md."
        )
    return {
        "date": date.fromisoformat(day).isoformat(),
        "time_slept_s": seconds,
        "sleep_score": field(row, "sleep_score", "score"),
        "bedtime": field(row, "bedtime", "bed_time", "sleep_start", "start_time"),
        "wake_time": field(row, "wake_time", "wake_up_time", "sleep_end", "end_time"),
        "hr_avg": field(
            row,
            "avg_heart_rate",
            "average_heart_rate",
            "hr_avg",
            "average_heart_rate_bpm",
        ),
        "hrv_avg": field(row, "avg_hrv", "average_hrv", "hrv_avg", "average_hrv_ms"),
        "raw": row,
    }


def nights(end, days=7):
    start = end - timedelta(days=days - 1)
    data = call("get_sleep_days", sleep_args(start, end))
    rows = [night(row) for row in records(data, "days", "sleep_days")]
    return [r for r in rows if start.isoformat() <= r["date"] <= end.isoformat()]


def alarm_rows():
    rows = records(call("list_alarms"), "alarms")
    result = []
    for row in rows:
        enabled = field(row, "enabled", "is_enabled")
        if enabled is False:
            continue
        skipped = field(
            row,
            "skipped",
            "next_skipped",
            "skip_next",
            "is_next_skipped",
            "next_ring_skipped",
            "is_next_ring_skipped",
        )
        if enabled is not True or type(skipped) is not bool:
            raise ToolError(
                "Cannot confirm alarm enabled and skip flags. Check list_alarms before running."
            )
        stamp = field(
            row, "next", "next_ring", "next_ring_at", "next_alarm_at", "next_trigger_at"
        )
        days = field(row, "repeat_days", "days_of_week", "days") or []
        at = field(row, "time", "local_time", "alarm_time")
        if not stamp and not (at and days):
            raise ToolError("No alarm time found. Check list_alarms.")
        if not isinstance(days, list) or not all(isinstance(d, str) for d in days):
            raise ToolError("Check the repeat days returned by list_alarms.")
        result.append(
            {
                "time": at,
                "next": stamp,
                "enabled": True,
                "skipped": skipped,
                "repeat_days": [d.lower() for d in days],
            }
        )
    return result


def away_mode():
    data = call("get_device_status")
    away = field(
        data,
        "away",
        "away_mode",
        "is_away",
        "away_mode_enabled",
        "is_away_mode_enabled",
    )
    if type(away) is not bool:
        raise ToolError("Cannot confirm away mode. Check get_device_status.")
    return away
