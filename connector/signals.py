import json
import os
import urllib.parse
import urllib.request


def _get(path, params=None):
    base = os.environ.get("SIGNALS_URL")
    if not base:
        return None
    url = base.rstrip("/") + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            body = json.load(response)
        return body if isinstance(body, dict) else None
    except (OSError, ValueError):
        return None


def value(name):
    """The signal's value now, or None when unknown."""
    body = _get(f"/signals/{name}")
    return body.get("value") if body else None


def ever(name, start, end, step="2m"):
    """True when the boolean signal name was true at some step between start
    and end, False when it was false at every step, else None."""
    body = _get(
        f"/signals/{name}/history",
        {"start": start.isoformat(), "end": end.isoformat(), "step": step},
    )
    values = [i.get("value") for i in (body or {}).get("intervals") or []]
    if True in values:
        return True
    if values and all(v is False for v in values):
        return False
    return None
