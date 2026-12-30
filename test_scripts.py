import json
import os
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from bedtime import bedtime
from connector import mcp, notify, signals
from meal import meal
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
        self.cfg.cool = False
        self.cfg.state_file = temp.name + "/state.json"
        self.cfg.pick_file = temp.name + "/plan.json"
        self.cfg.blocked_file = temp.name + "/blocked.json"
        self.cfg.pause_file = temp.name + "/pause.json"
        self.now = wake.parse_iso("2026-04-13T07:07:00")
        self.pod = sample("wake/wake.json")["pod"]
        self.st = wake.new_day({}, self.now.date())

    @patch.object(signals, "value", return_value=False)
    @patch.object(signals, "ever", return_value=True)
    @patch.object(mcp, "Client")
    def test_live_boundary(self, client, ever, value):
        es, tv = Mock(), Mock()
        client.side_effect = [es, tv, es, tv]
        es.call.return_value = self.pod
        tv.call.return_value = {"results": [{}]}
        self.assertEqual(wake.run_live(self.cfg, self.now, False), [("fire", "alarm")])
        tv.call.assert_not_called()
        self.assertFalse(Path(self.cfg.state_file).exists())
        wake.run_live(self.cfg, self.now, True)
        self.assertEqual(tv.call.call_args.args[0], "roku_play_youtube")
        self.assertEqual(len(wake.load_state(self.cfg.state_file)["plays"]), 1)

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
        alarm["dismissed_until"] = "2026-04-13T07:00:00"
        self.assertEqual(
            wake.plan(self.cfg, self.st, self.now - timedelta(minutes=8), self.pod)[0][
                0
            ],
            "skip",
        )
        self.assertEqual(wake.plan(self.cfg, self.st, self.now, self.pod), [])

    def test_lost_signal(self):
        with patch.object(
            signals,
            "_get",
            return_value={"intervals": [{"value": False}, {"value": None}]},
        ) as get:
            self.assertIsNone(wake.in_bed_before_alarm(self.cfg, self.pod, self.now))
            self.assertIn("06:00", get.call_args.args[1]["start"])

    def test_player_and_cooling(self):
        es = Mock()
        rk = Mock()
        rk.call.return_value = {"results": [{}]}
        self.cfg.cool = True
        wake.act(self.cfg, self.st, self.now, [("fire", "alarm")], es, rk)
        tv = {
            "power_mode": "PowerOn",
            "active_app": {"active-app": {"app": {"id": "837"}}},
            "media_player": {"player": {"state": "play"}},
        }
        later = self.now + timedelta(minutes=12)
        actions = wake.plan(self.cfg, self.st, later, tv=tv)
        self.assertEqual(actions, [("chill", 12)])
        wake.act(self.cfg, self.st, later, actions, es, rk)
        es.call.assert_called_once_with(
            "set_temperature",
            {"temp_f": 55, "duration_min": 20, "side": "me"},
            timeout=60,
        )
        self.assertEqual(wake.plan(self.cfg, self.st, later, tv=tv), [])
        tv["media_player"]["player"]["state"] = "idle"
        self.assertEqual(wake.plan(self.cfg, self.st, later, tv=tv), [("next", None)])
        tv["media_player"]["player"]["state"] = "pause"
        self.assertEqual(wake.plan(self.cfg, self.st, later, tv=tv)[0][0], "stop")

    def test_no_cooling_without_opt_in(self):
        es = Mock()
        wake.act(self.cfg, self.st, self.now, [("chill", 12)], es, None)
        es.call.assert_not_called()

    def test_failed_launch_is_not_a_play(self):
        rk = Mock()
        rk.call.side_effect = mcp.ToolError("unavailable")
        for n in range(3):
            errors = wake.act(
                self.cfg, self.st, self.now, [("fire", "alarm")], None, rk
            )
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
    def test_sleep(self):
        raw = sample("sleep/history.json")["nights"][0]
        row = sleep.to_row(raw)
        self.assertEqual(row["raw"], raw)
        self.assertEqual(row["time_in_bed_s"], 26400)
        self.assertEqual(row["deep_s"], 4500)
        self.assertEqual(
            list(sleep.daily(sample("sleep/daily.json")["nights"], date(2026, 4, 12)))[
                0
            ]["hrv"],
            46,
        )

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

    def test_meal(self):
        meals = sample("meal/meals.json")
        monday = date(2026, 4, 13)
        self.assertIsNone(meal.card(monday, None, meals))
        self.assertIsNone(meal.card(monday, True, meals))
        self.assertIsNone(meal.card(monday - timedelta(days=1), False, meals))
        self.assertIn("rice bowl", meal.card(monday, False, meals))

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
        for name in ["sleep", "wake", "playlist", "bedtime", "meal", "week"]:
            with self.subTest(name=name):
                output = subprocess.check_output(
                    [sys.executable, "-m", f"{name}.{name}"],
                    env={**os.environ, "TZ": "UTC"},
                )
                self.assertTrue(output.strip())
