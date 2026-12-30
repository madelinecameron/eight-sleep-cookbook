import json
import os
import random
from datetime import date
from pathlib import Path

STATE = Path.home() / ".local/state/sleep-cookbook"
BLOCKED_FILE = STATE / "wake-blocked.json"
PAUSE_FILE = STATE / "wake-pause.json"
DATA_FILE = Path(os.environ.get("WAKE_VIDEOS", Path(__file__).with_name("videos.json")))
THEMES = frozenset(
    {
        "discipline",
        "getting_up",
        "consistency",
        "work_ethic",
        "resilience",
        "failure",
        "courage",
        "confidence",
        "self_worth",
        "purpose",
        "ambition",
        "focus",
        "starting",
        "patience",
        "gratitude",
        "calm",
        "health",
        "growth",
        "responsibility",
        "time_is_short",
        "grief",
        "loneliness",
    }
)
TONES = ("intense", "steady", "gentle")
FIELDS = (
    "id",
    "title",
    "speaker",
    "channel",
    "minutes",
    "themes",
    "tone",
    "energy",
    "message",
    "best_for",
)


class LibraryError(ValueError):
    pass


def validate(videos):
    """The videos, or LibraryError naming the first one that breaks the schema."""
    seen = set()
    for n, v in enumerate(videos):
        where = f"video {n} ({v.get('id') if isinstance(v, dict) else v!r})"
        if not isinstance(v, dict):
            raise LibraryError(f"{where}: not an object")
        if set(v) != set(FIELDS):
            missing = sorted(set(FIELDS) - set(v))
            extra = sorted(set(v) - set(FIELDS))
            raise LibraryError(f"{where}: missing {missing}, unknown {extra}")
        for key in ("id", "title", "speaker", "channel", "message", "best_for"):
            if not isinstance(v[key], str) or not v[key].strip():
                raise LibraryError(f"{where}: {key} must be a non-empty string")
        if v["id"] in seen:
            raise LibraryError(f"{where}: duplicate id")
        seen.add(v["id"])
        if not isinstance(v["minutes"], (int, float)) or v["minutes"] <= 0:
            raise LibraryError(f"{where}: minutes must be a positive number")
        themes = v["themes"]
        if not isinstance(themes, list) or not 1 <= len(themes) <= 4:
            raise LibraryError(f"{where}: themes must be a list of 1 to 4")
        unknown = sorted(set(themes) - THEMES)
        if unknown:
            raise LibraryError(f"{where}: unknown themes {unknown}")
        if v["tone"] not in TONES:
            raise LibraryError(f"{where}: tone must be one of {TONES}")
        if (
            not isinstance(v["energy"], int)
            or isinstance(v["energy"], bool)
            or not 1 <= v["energy"] <= 5
        ):
            raise LibraryError(f"{where}: energy must be an integer from 1 to 5")
    return videos


def load(path=DATA_FILE):
    with open(path) as f:
        return validate(json.load(f))


VIDEOS = load()


def by_id(video_id):
    return next((v for v in VIDEOS if v["id"] == video_id), None)


def load_blocked(path=BLOCKED_FILE):
    try:
        with open(path) as f:
            return set(json.load(f).get("blocked") or ())
    except (OSError, ValueError, AttributeError):
        return set()


def paused_until(path, day):
    """The first day the wake jobs run again, when a pause covers day; else None."""
    try:
        with open(path) as f:
            until = date.fromisoformat(json.load(f)["until"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return until if day < until else None


def choose(exclude=(), rng=random, min_minutes=0, blocked=()):
    """A random unblocked video not in exclude, at least min_minutes long; the
    length rule wins over the exclusion when both cannot be met, and any
    unblocked video when nothing is long enough. None when all are blocked."""
    allowed = [v for v in VIDEOS if v["id"] not in blocked]
    long_enough = [v for v in allowed if v["minutes"] >= min_minutes] or allowed
    pool = [v for v in long_enough if v["id"] not in set(exclude)] or long_enough
    return rng.choice(pool) if pool else None
