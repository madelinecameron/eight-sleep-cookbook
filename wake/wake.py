import argparse
import json
import os
import random
import sys
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from connector import mcp
from connector import signals as signals_client

from . import videos as wake_videos

TZ = (
    ZoneInfo(os.environ["TZ"])
    if os.environ.get("TZ")
    else datetime.now().astimezone().tzinfo
)
STATE_FILE = str(wake_videos.STATE / "wake-watch.json")
PICK_FILE = str(wake_videos.STATE / "wake-pick.json")
HISTORY_DAYS = 30
RECENT_DAYS = 7
MAX_FIRE_ATTEMPTS = 3
TV_ERRORS_BEFORE_STOP = 3
YOUTUBE_APP = "837"
# A video reporting more playback than the time since we launched it is not
# the one we launched; this much slack covers polling and startup.
POSITION_SLACK_S = 90
# YouTube reports a finished video as paused at its last second for a while
# before closing the player; that is an ended video, not a hand on the remote.
END_SLACK_S = 15


class Config:
    def __init__(self, get=os.getenv):
        self.cool = False
        self.eight_url = get("EIGHT_SLEEP_MCP_URL")
        self.roku_url = get("ROKU_MCP_URL")
        self.device = get("WAKE_DEVICE", "bedroom")
        self.side = get("WAKE_SIDE", "me")
        self.volume = int(get("WAKE_VOLUME", "25"))
        self.floor = time.fromisoformat(get("WAKE_FLOOR", "05:30"))
        self.end = time.fromisoformat(get("WAKE_END", "10:00"))
        self.delay = timedelta(minutes=int(get("WAKE_DELAY_MIN", "7")))
        self.late = timedelta(minutes=int(get("WAKE_LATE_MIN", "30")))
        self.chill_min = int(get("WAKE_CHILL_MIN", "12"))
        self.chain = timedelta(minutes=int(get("WAKE_CHAIN_MIN", "30")))
        self.opener_min = float(get("WAKE_OPENER_MIN", "3"))
        self.empty_bed_s = int(get("WAKE_EMPTY_BED_S", "3600"))
        self.cold_f = int(get("WAKE_COLD_F", "55"))
        self.cold_min = int(get("WAKE_COLD_MIN", "20"))
        self.state_file = get("WAKE_STATE_FILE", STATE_FILE)
        self.pick_file = get("WAKE_PICK_FILE", PICK_FILE)
        self.blocked_file = get("WAKE_BLOCKED_FILE", wake_videos.BLOCKED_FILE)
        self.pause_file = get("WAKE_PAUSE_FILE", wake_videos.PAUSE_FILE)


def parse_iso(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=TZ)


def alarm_today(alarms, today):
    """(when, alarm) for the earliest enabled alarm that rings today, or None."""
    found = []
    for alarm in alarms:
        if not alarm.get("enabled") or not alarm.get("time"):
            continue
        days = alarm.get("repeat_days") or []
        if days:
            if today.strftime("%A").lower() not in days:
                continue
        else:
            nxt = parse_iso(alarm.get("next"))
            if nxt is None or nxt.astimezone(TZ).date() != today:
                continue
        hour, minute = (int(x) for x in alarm["time"].split(":")[:2])
        found.append((datetime.combine(today, time(hour, minute), TZ), alarm))
    return min(found, key=lambda pair: pair[0]) if found else None


def skipped_in_advance(alarm, alarm_at, now):
    """Skipping the next alarm in the app sets dismissed_until to its time.
    Seen before it rings, that is a skip; seen after, it rang and was stopped."""
    until = parse_iso(alarm.get("dismissed_until"))
    return until is not None and until >= alarm_at and now < alarm_at


def play_counts(st):
    """How often each video has played, ever. Kept apart from the history,
    which holds only HISTORY_DAYS; built from the history the first time.
    Shown by `wake_videos.py list`."""
    if "play_counts" not in st:
        counts = {}
        days = list(st.get("history") or [])
        days.append({"plays": [p.get("id") for p in st.get("plays") or []]})
        for day in days:
            ids = day.get("plays") or [day.get("video_id")]
            for video_id in ids:
                if video_id:
                    counts[video_id] = counts.get(video_id, 0) + 1
        st["play_counts"] = counts
    return st["play_counts"]


def new_day(st, today):
    """Today's state, with yesterday folded into the history."""
    if st.get("date") == today.isoformat():
        play_counts(st)
        return st
    counts = play_counts(st)
    history = list(st.get("history") or [])
    if st.get("date"):
        entry = {
            k: st.get(k)
            for k in (
                "date",
                "alarm_at",
                "fired_at",
                "reason",
                "skipped",
                "stopped",
                "stopped_at",
            )
        }
        entry["video_id"] = (st.get("video") or {}).get("id")
        entry["plays"] = [p.get("id") for p in st.get("plays") or []]
        entry["checks"] = st.get("checks") or {}
        history.append(entry)
    return {
        "date": today.isoformat(),
        "history": history[-HISTORY_DAYS:],
        "checks": {},
        "plays": [],
        "play_counts": counts,
        "fire_attempts": 0,
        "errors": 0,
        "tv_errors": 0,
    }


def position_s(player):
    raw = str(player.get("position") or "").split()
    try:
        return int(raw[0]) / 1000
    except (IndexError, ValueError):
        return None


def tv_state(status, last, now):
    """What the TV is doing relative to the last video we put on: "ours",
    "idle", or a phrase for the hand that changed it."""
    mode = status.get("power_mode")
    if mode != "PowerOn":
        return "the TV was turned off" if mode else "the TV stopped answering"
    app = ((status.get("active_app") or {}).get("active-app") or {}).get("app") or {}
    if str(app.get("id") or "") != YOUTUBE_APP:
        return f"the TV switched to {app.get('value') or 'the home screen'}"
    player = (status.get("media_player") or {}).get("player") or {}
    state = player.get("state")
    if state not in ("play", "pause", "buffer"):
        return "idle"
    pos = position_s(player)
    if state == "pause":
        length = (last.get("minutes") or 0) * 60
        if length and pos is not None and pos >= length - END_SLACK_S:
            return "idle"
        return "the video was paused"
    since = (now - parse_iso(last["at"])).total_seconds()
    if pos is not None and pos > since + POSITION_SLACK_S:
        return "a different YouTube video went on"
    return "ours"


def follow_up(cfg, st, now, tv):
    """After the fire: keep the TV talking until something changes on it."""
    if st.get("stopped") or not st.get("plays"):
        return []
    elapsed = now - parse_iso(st["fired_at"])
    if elapsed > cfg.chain:
        return []
    if tv is None:
        st["tv_errors"] = st.get("tv_errors", 0) + 1
        if st["tv_errors"] >= TV_ERRORS_BEFORE_STOP:
            return stop(st, now, "the TV stopped answering")
        return []
    st["tv_errors"] = 0
    state = tv_state(tv, st["plays"][-1], now)
    if state not in ("ours", "idle"):
        return stop(st, now, state)
    actions = []
    key = str(cfg.chill_min)
    if elapsed >= timedelta(minutes=cfg.chill_min) and key not in st["checks"]:
        st["checks"][key] = {"tv": state}
        actions.append(("chill", cfg.chill_min))
    if state == "idle":
        actions.append(("next", None))
    return actions


def stop(st, now, why):
    st["stopped"] = why
    st["stopped_at"] = now.isoformat()
    return [("stop", why)]


def plan(cfg, st, now, pod=None, tv=None, paused=False):
    """Decide this minute's actions and update st. Before the fire the alarm
    and the signals service decide: ("fire", "alarm") at the alarm plus the
    delay, ("skip", why), or ("wait", why) while the service does not know.
    Before cfg.floor only a skip in the app counts. After the fire the TV
    decides: ("next", None), ("chill", minutes) or ("stop", why)."""
    if st.get("fired_at"):
        return follow_up(cfg, st, now, tv)

    if st.get("skipped") or now.time() >= cfg.end:
        return []
    found = alarm_today(pod["alarms"], now.date())
    if not found:
        return []
    alarm_at, alarm = found
    fire_at = alarm_at + cfg.delay
    st["alarm_at"] = alarm_at.isoformat()

    def skip(why):
        st["skipped"] = why
        return [("skip", why)]

    if skipped_in_advance(alarm, alarm_at, now):
        return skip("alarm skipped in the app")
    if now.time() < cfg.floor:
        return []
    if pod["away"]:
        return skip("away mode")
    if paused:
        return skip("paused")
    unknown = pod["away"] is None or pod["in_bed_before_alarm"] is None
    if now >= fire_at + cfg.late:
        return skip(NO_ANSWER if unknown else "missed the alarm window")
    if now >= fire_at:
        if unknown:
            st["waiting"] = NO_ANSWER
            return [("wait", NO_ANSWER)]
        if not pod["in_bed_before_alarm"]:
            return skip("nobody in bed in the hour before the alarm")
        return [("fire", "alarm")]
    return []


NO_ANSWER = "signals did not know"


class WakeFailure(Exception):
    pass


def say(line):
    print(line, file=sys.stderr)


def in_bed_before_alarm(cfg, pod, now):
    """Whether somebody was in bed in the cfg.empty_bed_s before the alarm,
    by the signals service's in_bed history, asked once the fire is due;
    None before then or when it does not know."""
    found = alarm_today(pod["alarms"], now.date())
    if not found or now < found[0] + cfg.delay:
        return None
    alarm_at = found[0]
    return signals_client.ever(
        "in_bed", alarm_at - timedelta(seconds=cfg.empty_bed_s), alarm_at
    )


def recent_ids(st, today, days=RECENT_DAYS):
    cutoff = (today - timedelta(days=days)).isoformat()
    ids = set()
    for h in st.get("history") or []:
        if (h.get("date") or "") >= cutoff:
            ids.add(h.get("video_id"))
            ids.update(h.get("plays") or [])
    ids.update(p.get("id") for p in st.get("plays") or [])
    return {i for i in ids if i}


def load_playlist(path, today):
    """Today's playlist from the playlist picker, as videos with their reasons, or []."""
    try:
        with open(path) as f:
            pick = json.load(f)
    except (OSError, ValueError):
        return []
    if not isinstance(pick, dict) or pick.get("for") != today.isoformat():
        return []
    entries = pick.get("playlist")
    if entries is None and pick.get("video_id"):
        entries = [{"video_id": pick["video_id"], "reason": pick.get("reason")}]
    videos = []
    for entry in entries or []:
        video = wake_videos.by_id((entry or {}).get("video_id"))
        if video:
            videos.append({**video, "reason": (entry.get("reason") or "").strip()})
    return videos


def pick_video(cfg, st, today, rng=random):
    """The next video of the night's playlist not yet played today; the opener
    is the first one long enough to open. Past the playlist's end, or with
    none, a random video not played this week, long enough when it opens.
    Blocked videos are skipped. None when every video is blocked."""
    blocked = wake_videos.load_blocked(cfg.blocked_file)
    played = {p.get("id") for p in st.get("plays") or []}
    opener = not st.get("plays")
    min_minutes = cfg.opener_min if opener else 0
    for video in load_playlist(cfg.pick_file, today):
        if video["id"] in blocked or video["id"] in played:
            continue
        if video["minutes"] >= min_minutes:
            return video
    video = wake_videos.choose(recent_ids(st, today), rng, min_minutes, blocked)
    return dict(video) if video else None


def clock(at):
    hour = at.hour % 12 or 12
    return f"{hour}:{at.minute:02d}"


def fire_line(video, alarm_at, delay):
    when = clock(alarm_at) if alarm_at else "?"
    minutes = round(delay.total_seconds() / 60)
    line = (
        f"Wake video on the TV: **{video['title']}**. "
        f"{minutes} min after the {when} alarm."
    )
    if video.get("reason"):
        line += f" {video['reason']}"
    return line


def read_pod(es, side):
    return {"alarms": es.call("list_alarms", {"side": side}).get("alarms") or []}


def read_tv(rk, cfg):
    try:
        return rk.call("roku_status", {"device": cfg.device}, timeout=60)
    except mcp.ToolError:
        return None


def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, st):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, path)


def play(rk, cfg, st, now, video):
    """Put the video on and remember it, with roku-mcp's account of what it
    did, which is the only trace of a video that played to nobody."""
    out = rk.call(
        "roku_play_youtube",
        {"device": cfg.device, "video_id": video["id"], "volume": cfg.volume},
        timeout=150,
    )
    results = (out or {}).get("results") or [{}]
    st.setdefault("plays", []).append(
        {
            "id": video["id"],
            "title": video["title"],
            "minutes": video["minutes"],
            "at": now.isoformat(),
            "volume": cfg.volume,
            "detail": results[0].get("detail"),
        }
    )
    counts = play_counts(st)
    counts[video["id"]] = counts.get(video["id"], 0) + 1


def chill(es, cfg):
    """Cold bed for a while. The tool exists only when the server allows
    writes."""
    try:
        es.call(
            "set_temperature",
            {"temp_f": cfg.cold_f, "duration_min": cfg.cold_min, "side": cfg.side},
            timeout=60,
        )
    except mcp.ToolError as e:
        return str(e)
    return None


def minutes_in(st, now):
    return round((now - parse_iso(st["fired_at"])).total_seconds() / 60)


def act(cfg, st, now, actions, es, rk, dry_run=False):
    """Carries out the actions and returns the lines that fail the run."""
    failed = []

    def fail(line):
        say(line)
        failed.append(line)

    for action, detail in actions:
        if action == "skip":
            continue
        if action == "wait":
            say(f"Wake video waits: {detail}.")
            continue
        if action == "fire":
            video = pick_video(cfg, st, now.date())
            if video is None:
                st.update(fired_at=now.isoformat(), reason=detail, video=None)
                fail("No wake video: every video is blocked.")
                return failed
            if not dry_run:
                try:
                    play(rk, cfg, st, now, video)
                except mcp.ToolError as e:
                    st["fire_attempts"] = st.get("fire_attempts", 0) + 1
                    if st["fire_attempts"] < MAX_FIRE_ATTEMPTS:
                        return failed
                    st.update(fired_at=now.isoformat(), reason=detail, video=None)
                    fail(f"Wake video could not start on the {cfg.device} TV: {e}")
                    return failed
            st.update(fired_at=now.isoformat(), reason=detail, video=video)
            say(fire_line(video, parse_iso(st.get("alarm_at")), cfg.delay))
        elif action == "next":
            video = pick_video(cfg, st, now.date())
            if video is None:
                return failed
            if not dry_run:
                try:
                    play(rk, cfg, st, now, video)
                except mcp.ToolError as e:
                    fail(f"The TV did not take the next video: {e}")
                    return failed
            line = f"Next up: **{video['title']}**."
            if video.get("reason"):
                line += f" {video['reason']}"
            say(line)
        elif action == "chill":
            if not cfg.cool:
                say("Cooling disabled")
                continue
            refused = None if dry_run else chill(es, cfg)
            line = f"Nothing has changed on the TV {detail} min in"
            if refused is None:
                line += (
                    f", so the bed is going to {cfg.cold_f}°F for {cfg.cold_min} min."
                )
            else:
                line += f", and the bed did not take the chill: {refused}"
            (say if refused is None else fail)(line)
        elif action == "stop":
            say(f"Up: {detail} {minutes_in(st, now)} min after the wake video.")
    return failed


def run_live(cfg, now, apply):
    st = new_day(load_state(cfg.state_file), now.date())
    fired_at = parse_iso(st.get("fired_at"))
    if (
        st.get("skipped")
        or st.get("stopped")
        or (fired_at and now > fired_at + cfg.chain)
        or (not fired_at and now.time() >= cfg.end)
    ):
        return []
    es = mcp.Client(cfg.eight_url)
    rk = mcp.Client(cfg.roku_url)
    try:
        pod = tv = None
        if fired_at:
            tv = read_tv(rk, cfg)
        else:
            pod = read_pod(es, cfg.side)
            pod["away"] = signals_client.value("away_from_home")
            pod["in_bed_before_alarm"] = in_bed_before_alarm(cfg, pod, now)
        actions = plan(
            cfg,
            st,
            now,
            pod,
            tv,
            bool(wake_videos.paused_until(cfg.pause_file, now.date())),
        )
        if apply:
            failed = act(cfg, st, now, actions, es, rk)
            save_state(cfg.state_file, st)
            if failed:
                raise WakeFailure("; ".join(failed))
        return actions
    finally:
        es.close()
        rk.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Read configured services")
    parser.add_argument(
        "--apply", action="store_true", help="Control the TV and save state"
    )
    parser.add_argument(
        "--cool", action="store_true", help="Also allow timed Pod cooling"
    )
    args = parser.parse_args()
    cfg = Config()
    cfg.cool = args.cool
    if args.cool and not args.apply or args.apply and not args.live:
        parser.error("--cool requires --apply and --apply requires --live")
    if args.live:
        if (
            not cfg.roku_url
            or not os.getenv("SIGNALS_URL")
            or not os.getenv("EIGHT_SLEEP_MCP_URL")
        ):
            parser.error("Set ROKU_MCP_URL, SIGNALS_URL and EIGHT_SLEEP_MCP_URL")
        if args.apply and not os.getenv("WAKE_VIDEOS"):
            parser.error("Set WAKE_VIDEOS to your own catalog")
        print(json.dumps(run_live(cfg, datetime.now(TZ), args.apply)))
    else:
        with open(os.path.join(os.path.dirname(__file__), "wake.json")) as source:
            sample = json.load(source)
        now = parse_iso(sample["now"]).astimezone(TZ)
        print(json.dumps(plan(cfg, new_day({}, now.date()), now, sample["pod"])))
