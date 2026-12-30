import argparse
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta

from connector import mcp
from wake import videos as wake_videos
from wake import wake as wake_watch

DAYS = 7
TASK_COUNT = re.compile(
    r"\b\d+\s+(?:\w+\s+){0,2}?(?:tasks?|items?|issues?|to-?dos?|overdue|urgent)\b",
    re.IGNORECASE,
)
SYSTEM_PROMPT = """Choose tomorrow's wake-up videos. They start seven minutes after the alarm.
Write a short note for today without task counts. Choose an opener of at
least {opener_min} minutes and enough follow-ups for {chain_min} minutes.
Use only the supplied IDs. Avoid repeats from the past week when possible.
Match recent sleep, mood, workload and events. Prefer a steadier start
after short nights. Tie each choice to the week in one sentence.
Return JSON only in this shape
{{"need":"one sentence","playlist":[{{"video_id":"id","reason":"one sentence"}}]}}."""


def send(method, url, headers, body, timeout):
    req = urllib.request.Request(
        url,
        json.dumps(body).encode(),
        {**headers, "Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, json.load(response)


class ModelError(Exception):
    pass


def sleep_summary(nights):
    rows = [
        {
            "date": n.get("date"),
            "sleep_score": n.get("sleep_score"),
            "hours_slept": round((n.get("time_slept_s") or 0) / 3600, 1),
        }
        for n in sorted(nights, key=lambda n: n.get("date") or "")
    ]
    scores = [r["sleep_score"] for r in rows if r["sleep_score"] is not None]
    trend = None
    if len(scores) >= 4:
        half = len(scores) // 2
        early = sum(scores[:half]) / half
        late = sum(scores[half:]) / (len(scores) - half)
        trend = (
            "improving"
            if late - early >= 5
            else "worse"
            if early - late >= 5
            else "flat"
        )
    return {"nights": rows, "score_trend": trend}


def mornings(st, today, chain):
    """The wake-watch days of the last week, today's included: what played,
    and whether and how playback stopped."""
    cutoff = (today - timedelta(days=DAYS)).isoformat()
    days = [h for h in st.get("history") or [] if (h.get("date") or "") >= cutoff]
    if st.get("date"):
        days.append(
            {
                **{
                    k: st.get(k)
                    for k in (
                        "date",
                        "fired_at",
                        "skipped",
                        "stopped",
                        "stopped_at",
                    )
                },
                "plays": [p.get("id") for p in st.get("plays") or []],
            }
        )
    out = []
    for day in days:
        played = []
        for video_id in day.get("plays") or [day.get("video_id")]:
            video = wake_videos.by_id(video_id)
            if video:
                played.append(
                    {
                        "id": video["id"],
                        "title": video["title"],
                        "themes": video["themes"],
                        "tone": video["tone"],
                    }
                )
        entry = {"date": day.get("date"), "played": played}
        if day.get("skipped"):
            entry["skipped"] = day["skipped"]
        elif day.get("fired_at"):
            fired = wake_watch.parse_iso(day["fired_at"])
            stopped = wake_watch.parse_iso(day.get("stopped_at"))
            entry["stopped"] = day.get("stopped") or "not stopped"
            if fired and stopped:
                minutes = round((stopped - fired).total_seconds() / 60)
                entry["stopped_after_min"] = minutes
                entry["stopped_early"] = stopped - fired < chain
        out.append(entry)
    return out


def offered(st, blocked, today):
    """Every unblocked video, with the date it last played."""
    last = {}
    days = list(st.get("history") or [])
    if st.get("date"):
        days.append(
            {"date": st["date"], "plays": [p.get("id") for p in st.get("plays") or []]}
        )
    for day in days:
        for video_id in day.get("plays") or [day.get("video_id")]:
            if video_id:
                last[video_id] = max(last.get(video_id, ""), day.get("date") or "")
    recent = wake_watch.recent_ids(st, today)
    return [
        {
            **{k: v[k] for k in wake_videos.FIELDS},
            "last_played": last.get(v["id"]),
            "played_this_week": v["id"] in recent,
        }
        for v in wake_videos.VIDEOS
        if v["id"] not in blocked
    ]


def ask(url, key, model, system, payload, send=send):
    allowed = {v["id"] for v in payload["videos"]}
    try:
        _, data = send(
            "POST",
            url.rstrip("/") + "/v1/chat/completions",
            {"Authorization": f"Bearer {key}"},
            {
                "model": model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(payload)},
                ],
            },
            timeout=120,
        )
        choice = json.loads(data["choices"][0]["message"]["content"])
    except (
        OSError,
        KeyError,
        IndexError,
        ValueError,
        TypeError,
    ) as e:
        raise ModelError(f"pick failed: {e}") from None
    return parse_choice(choice, allowed)


def one_line(text, limit=200):
    return " ".join(str(text or "").split())[:limit]


def parse_choice(choice, allowed):
    """{"need", "playlist"} with the videos the model may pick, in its order,
    without repeats. A need that counts tasks is dropped: a count with no names
    gives the reader nothing to act on. ModelError when nothing usable is left."""
    if not isinstance(choice, dict):
        raise ModelError(f"model answered with no playlist: {choice}")
    playlist, seen = [], set()
    for entry in choice.get("playlist") or []:
        if not isinstance(entry, dict):
            continue
        video = wake_videos.by_id(entry.get("video_id"))
        if video is None or video["id"] not in allowed or video["id"] in seen:
            continue
        seen.add(video["id"])
        playlist.append({**video, "reason": one_line(entry.get("reason"))})
    if not playlist:
        raise ModelError(f"model picked no video from the list: {choice}")
    need = one_line(choice.get("need"), 300)
    if TASK_COUNT.search(need):
        need = ""
    return {"need": need, "playlist": playlist}


def save_pick(path, tomorrow, pick, now):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(
            {
                "for": tomorrow.isoformat(),
                "need": pick["need"],
                "playlist": [
                    {
                        "video_id": v["id"],
                        "title": v["title"],
                        "minutes": v["minutes"],
                        "reason": v["reason"],
                    }
                    for v in pick["playlist"]
                ],
                "picked_at": now.isoformat(),
            },
            f,
            indent=1,
        )
    os.replace(tmp, path)


def brief(cfg, now, st, nights, context):
    return {
        "tomorrow": (now.date() + timedelta(days=1)).strftime("%A %Y-%m-%d"),
        **{
            key: context[key]
            for key in (
                "happiness",
                "tasks",
                "calendar_yesterday",
                "calendar_today",
                "calendar_tomorrow",
            )
            if key in context
        },
        "recent_mornings": mornings(st, now.date(), cfg.chain),
        "videos": offered(st, wake_videos.load_blocked(cfg.blocked_file), now.date()),
        **({"sleep": sleep_summary(nights)} if nights is not None else {}),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--context", type=argparse.FileType("r"))
    p.add_argument(
        "--pick",
        action="store_true",
        help="Send the brief to your model and save its playlist",
    )
    args = p.parse_args()
    cfg = wake_watch.Config()
    if args.pick and not (args.live and os.getenv("WAKE_VIDEOS")):
        p.error("--pick requires --live and your own WAKE_VIDEOS catalog")
    if args.live:
        now = datetime.now(wake_watch.TZ)
        if wake_videos.paused_until(cfg.pause_file, now.date() + timedelta(days=1)):
            raise SystemExit(0)
        st = wake_watch.load_state(cfg.state_file)
        try:
            nights = (
                mcp.read(
                    os.environ["EIGHT_SLEEP_MCP_URL"],
                    "get_sleep_history",
                    {"days": DAYS, "side": cfg.side},
                ).get("nights")
                or []
            )
        except mcp.ToolError:
            nights = None
    else:
        now = datetime(2026, 4, 12, 22)
        st = {}
        with open(os.path.join(os.path.dirname(__file__), "nights.json")) as source:
            nights = json.load(source)
    payload = brief(
        cfg, now, st, nights, json.load(args.context) if args.context else {}
    )
    if args.pick:
        if not payload["videos"]:
            raise ModelError("No unblocked videos")
        system = SYSTEM_PROMPT.format(
            opener_min=cfg.opener_min, chain_min=round(cfg.chain.total_seconds() / 60)
        )
        pick = ask(
            os.environ["LITELLM_URL"],
            os.environ["LITELLM_API_KEY"],
            os.environ["LITELLM_MODEL"],
            system,
            payload,
        )
        save_pick(cfg.pick_file, now.date() + timedelta(days=1), pick, now)
    else:
        print(json.dumps(payload, indent=2))
