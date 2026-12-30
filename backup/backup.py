#!/usr/bin/env python3
"""Archive a daily MCP response without depending on its field names."""

import argparse
import json
import os
import subprocess
import tempfile
from datetime import date, timedelta
from pathlib import Path


def archive(folder, server, tool, params, today):
    folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    target = folder / f"{today}-{tool}.json"
    if target.exists():
        return target
    params = params.replace("@today", today.isoformat()).replace(
        "@yesterday", (today - timedelta(days=1)).isoformat()
    )
    if not isinstance(json.loads(params), dict):
        raise ValueError("--args must be a JSON object")
    response = subprocess.check_output(
        [
            "mcporter",
            "call",
            f"{server}.{tool}",
            "--args",
            params,
            "--no-oauth",
            "--output",
            "json",
        ]
    )
    data = json.loads(response)
    if not isinstance(data, (list, dict)) or (
        isinstance(data, dict) and (data.get("issue") or data.get("isError"))
    ):
        raise ValueError("Expected a successful JSON object or array from MCP")
    with tempfile.NamedTemporaryFile(dir=folder) as tmp:
        tmp.write(response)
        tmp.flush()
        try:
            os.link(tmp.name, target)
        except FileExistsError:
            pass
    return target


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--server", default=os.environ.get("EIGHT_SERVER", "eight-official"))
    p.add_argument(
        "--tool",
        choices=[
            "get_sleep_days",
            "get_sleep_sessions",
            "get_device_status",
            "get_temperature_settings",
            "list_alarms",
        ],
        default="get_sleep_days",
    )
    p.add_argument(
        "--args",
        default="{}",
        help="JSON object with optional @today and @yesterday dates",
    )
    args = p.parse_args()
    print(archive(args.folder, args.server, args.tool, args.args, date.today()))
