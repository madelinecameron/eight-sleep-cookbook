#!/usr/bin/env python3
"""Check a Pod before bed. Exit 0 when ready, 1 for attention, 2 for missing data."""

import json
import sys


def check(data):
    for field, expected, message in [
        ("away", False, "Away mode is on"),
        ("online", True, "Pod offline"),
        ("on", True, "Your side is off"),
    ]:
        if type(data.get(field)) is not bool:
            return 2, f"Unknown {field} status"
        if data[field] != expected:
            return 1, message
    level = data.get("level")
    if type(level) is not int or not -10 <= level <= 10:
        return 2, "Unknown temperature level"
    return 0, f"Ready at level {level:+d}"


if __name__ == "__main__":
    code, message = check(json.load(sys.stdin))
    print(message)
    sys.exit(code)
