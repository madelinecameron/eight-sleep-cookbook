import json
import os
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bedtime import bedtime
from connector import eight_sleep, notify
from playlist import playlist
from sleep import sleep
from wake import wake
from week import week


def sample(path):
    return json.loads(Path(path).read_text())


class WakeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cfg = wake.Config(lambda _, default=None: default)
        self.cfg.state_file = temp.name + "/state.json"
        self.cfg.pick_file = temp.name + "/plan.json"
        self.cfg.blocked_file = temp.name + "/blocked.json"
        self.cfg.pause_file = temp.name + "/pause.json"
        self.now = wake.parse_iso("2026-04-13T07:07:00")
        self.pod = sample("wake/wake.json")["pod"]
        self.st = wake.new_day({}, self.now.date())

    @patch.object(eight_sleep, "call")
    def test_live_boundary(self, call):
        alarm = {
            "alarms": [
                {
                    "time": "07:00",
                    "repeatDays": ["Monday"],
                    "enabled": True,
                    "nextRingSkipped": False,
                }
            ]
        }
        responses = [alarm, {"awayMode": False}]
        call.side_effect = responses + responses + [{"results": [{}]}]
        self.assertEqual(wake.run_live(self.cfg, self.now, False), [("fire", "alarm")])
        self.assertEqual(call.call_count, 2)
        self.assertFalse(Path(self.cfg.state_file).exists())
        wake.run_live(self.cfg, self.now, True)
        self.assertEqual(call.call_args.args[0], "roku_play_youtube")
        self.assertEqual(len(wake.load_state(self.cfg.state_file)["plays"]), 1)

    @patch.object(eight_sleep, "call")
    def test_rollover(self, call):
        call.side_effect = [
            {
                "alarms": [
                    {
                        "nextRingAt": "2026-04-14T07:00:00",
                        "enabled": True,
                        "skipped": False,
                    }
                ]
            },
            {"away": False},
        ]
        self.st["alarm_at"] = "2026-04-13T07:00:00"
        self.cfg.occupied = "unknown"
        pod = wake.read_pod(self.cfg, self.st, self.now)
        self.assertEqual(wake.plan(self.cfg, self.st, self.now, pod)[0][0], "wait")
        pod["in_bed_before_alarm"] = True
        self.assertEqual(
            wake.plan(self.cfg, self.st, self.now, pod), [("fire", "alarm")]
        )

    def test_first_alarm(self):
        self.assertEqual(
            wake.plan(self.cfg, self.st, self.now - timedelta(seconds=1), self.pod), []
        )
        self.assertEqual(
            wake.plan(self.cfg, self.st, self.now, self.pod), [("fire", "alarm")]
        )

    def test_skip_and_unknown(self):
        for field, value, expected in [
            ("away", True, "skip"),
            ("in_bed_before_alarm", False, "skip"),
            ("away", None, "wait"),
            ("in_bed_before_alarm", None, "wait"),
        ]:
            result = wake.plan(self.cfg, {}, self.now, {**self.pod, field: value})
            self.assertEqual(result[0][0], expected)
        self.pod["away"] = None
        self.assertEqual(
            wake.plan(self.cfg, {}, self.now + timedelta(minutes=30), self.pod)[0][0],
            "skip",
        )

    def test_dismissed_before_ring(self):
        alarm = self.pod["alarms"][0]
        alarm["skipped"] = True
        self.assertEqual(
            wake.plan(self.cfg, self.st, self.now - timedelta(minutes=8), self.pod)[0][
                0
            ],
            "skip",
        )
        self.assertEqual(wake.plan(self.cfg, self.st, self.now, self.pod), [])

    @patch.object(eight_sleep, "call", return_value={"results": [{}]})
    def test_player(self, call):
        wake.act(self.cfg, self.st, self.now, [("fire", "alarm")])
        tv = {
            "power_mode": "PowerOn",
            "active_app": {"active-app": {"app": {"id": "837"}}},
            "media_player": {"player": {"state": "play"}},
        }
        later = self.now + timedelta(minutes=12)
        actions = wake.plan(self.cfg, self.st, later, tv=tv)
        self.assertEqual(actions, [])
        call.assert_called_once()

        tv["media_player"]["player"]["state"] = "idle"
        self.assertEqual(wake.plan(self.cfg, self.st, later, tv=tv), [("next", None)])
        tv["media_player"]["player"]["state"] = "pause"
        self.assertEqual(wake.plan(self.cfg, self.st, later, tv=tv)[0][0], "stop")

    @patch.object(eight_sleep, "call", side_effect=eight_sleep.ToolError("unavailable"))
    def test_failed_launch_is_not_a_play(self, call):
        for n in range(3):
            errors = wake.act(self.cfg, self.st, self.now, [("fire", "alarm")])
            self.assertEqual(bool(errors), n == 2)
        self.assertEqual(self.st["plays"], [])
        self.assertEqual(wake.plan(self.cfg, self.st, self.now, tv={}), [])

    def test_nightly_pick_reaches_player(self):
        choice = {
            "need": "One thing",
            "playlist": [
                {"video_id": v} for v in ("missing", "example-two", "example-two")
            ],
        }
        result = playlist.parse_choice(choice, {"example-two"})
        self.assertEqual(len(result["playlist"]), 1)
        playlist.save_pick(self.cfg.pick_file, self.now.date(), result, self.now)
        self.assertEqual(
            wake.pick_video(self.cfg, self.st, self.now.date())["id"], "example-two"
        )

    def test_trend(self):
        nights = sample("playlist/nights.json")
        self.assertEqual(playlist.sleep_summary(nights)["score_trend"], "worse")
        self.assertIsNone(playlist.sleep_summary(nights[:3])["score_trend"])


class OtherTests(unittest.TestCase):
    @patch.dict(os.environ, {"EIGHT_SERVER": "eight-official"})
    @patch.object(eight_sleep, "run")
    def test_sleep(self, run):
        schema = {"properties": {"startDate": {}, "endDate": {}}}
        run.side_effect = [
            {"tools": [{"name": "get_sleep_days", "inputSchema": schema}]},
            sample("sleep/history.json"),
        ]
        nights = eight_sleep.nights(date(2026, 4, 12))
        self.assertEqual(run.call_args.args[1], "eight-official.get_sleep_days")
        self.assertEqual(
            json.loads(run.call_args.args[3]),
            {"startDate": "2026-04-06", "endDate": "2026-04-12"},
        )
        self.assertEqual(nights[0]["time_slept_s"], 25200)
        self.assertEqual(list(sleep.daily(nights, date(2026, 4, 12)))[0]["hrv"], 46)

    def test_unrecognized_responses(self):
        with self.assertRaises(eight_sleep.ToolError):
            eight_sleep.night({"date": "2026-04-12", "duration": 450})
        with patch.object(
            eight_sleep, "call", return_value={"alarms": [{"enabled": True}]}
        ):
            with self.assertRaises(eight_sleep.ToolError):
                eight_sleep.alarm_rows()
            with self.assertRaises(eight_sleep.ToolError):
                eight_sleep.away_mode()
        with self.assertRaises(eight_sleep.ToolError):
            eight_sleep.call("set_temperature")

    def test_week(self):
        with patch.object(week, "TZ", timezone.utc):
            summary = week.summarize_sleep(
                sample("week/nights.json")["nights"],
                *week.week_bounds(datetime(2026, 4, 12, 18)),
            )
        self.assertEqual(summary, {"sleep_h": 7.5, "bedtime_min": 1440})

    def test_bedtime(self):
        tasks = sample("bedtime/bedtime.json")
        night = bedtime.night_of(datetime(2026, 4, 13, 0, 12))
        self.assertEqual(night, date(2026, 4, 12))
        self.assertEqual(
            bedtime.reminder(tasks, night), "Still to do: Pack tomorrow's lunch"
        )
        for title in ("Lock the door", "Unknown"):
            self.assertIsNone(bedtime.reminder(tasks, night, title))
        self.assertIsNone(bedtime.reminder([], night))
        self.assertEqual(bedtime.night_of(datetime(2026, 4, 13, 12)), date(2026, 4, 13))

    def test_specific_task(self):
        tasks = [{"content": "Other"}, {"content": "Pack", "due": "2026-04-13"}]
        self.assertIsNone(bedtime.reminder(tasks, date(2026, 4, 12), "Pack"))
        self.assertEqual(
            bedtime.reminder(tasks, date(2026, 4, 13), "Pack"), "Still to do: Pack"
        )

    def test_bedtime_delivery(self):
        with TemporaryDirectory() as tmp:
            cmd = [
                sys.executable,
                "-m",
                "bedtime.bedtime",
                "--live",
                "--task",
                "Pack",
                "--state",
                str(Path(tmp) / "state.json"),
                "--send",
                sys.executable,
                "-c",
                "import sys; print(sys.argv[1])",
            ]
            for done, expected in [
                (True, ""),
                (False, "Still to do: Pack"),
                (False, ""),
            ]:
                result = subprocess.check_output(
                    cmd,
                    text=True,
                    input=json.dumps([{"content": "Pack", "done": done}]),
                )
                self.assertEqual(result.strip(), expected)

    def test_record_only_success(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "sent"
            day = date.today()
            with self.assertRaises(subprocess.CalledProcessError):
                notify.deliver(
                    [sys.executable, "-c", "raise SystemExit(1)"], "test", path, day
                )
            self.assertFalse(notify.sent(path, day))
            notify.deliver([sys.executable, "-c", "pass"], "test", path, day)
            self.assertTrue(notify.sent(path, day))

    def test_examples(self):
        for name in ["sleep", "wake", "playlist", "bedtime", "week"]:
            with self.subTest(name=name):
                output = subprocess.check_output(
                    [sys.executable, "-m", f"{name}.{name}"],
                    env={**os.environ, "TZ": "UTC"},
                )
                self.assertTrue(output.strip())
