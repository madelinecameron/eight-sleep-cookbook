import json
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from alarm import alarm
from backup import backup
from bedtime import bedtime
from playlist import playlist
from pod import pod
from wake import wake
from week import week

ROOT = Path(__file__).parent


def example(folder, name=None):
    return json.loads((ROOT / folder / f"{name or folder}.json").read_text())


class Scripts(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.data = example("wake")
        self.ring = wake.moment(self.data["alarms"][0]["next"])

    def tick(self, minute, command=None):
        return wake.poll(
            self.data, self.ring + timedelta(minutes=minute), self.folder, 7, command
        )

    def test_start_once_when_next_alarm_rolls_over(self):
        marker = self.folder / "cue"
        cmd = [
            sys.executable,
            "-c",
            "import sys; open(sys.argv[1],'a').write('x')",
            str(marker),
        ]
        self.assertEqual(self.tick(-1), "arm")
        self.data["alarms"][0]["next"] = (self.ring + timedelta(days=1)).isoformat()
        self.assertEqual(self.tick(6), "wait")
        self.assertEqual(self.tick(7, cmd), "start")
        self.assertEqual(self.tick(8, cmd), "already attempted")
        self.assertEqual(marker.read_text(), "x")

    def test_skip(self):
        self.tick(-2)
        self.data["alarms"][0]["skipped"] = True
        self.assertEqual(self.tick(-1), "idle")
        self.assertEqual(self.tick(7), "idle")

    def test_expired_or_stale(self):
        self.tick(-10)
        self.assertEqual(self.tick(7), "idle")
        self.tick(-1)
        self.assertEqual(self.tick(10), "idle")

    def test_away_or_unknown(self):
        for value in [True, None]:
            self.data["away"] = False
            self.tick(-1)
            self.data["away"] = value
            self.assertEqual(self.tick(7), "cancel")

    def test_no_retry_after_player_failure(self):
        self.tick(-1)
        with self.assertRaises(subprocess.CalledProcessError):
            self.tick(7, [sys.executable, "-c", "raise SystemExit(1)"])
        self.assertEqual(self.tick(8), "already attempted")

    def test_calendar(self):
        events = example("alarm", "alarms")
        meeting = alarm.instant("2026-04-13T09:00-04:00")
        self.assertIn(
            "DTSTART:20260413T114000Z\r\n", alarm.reminder(meeting, 80, events)
        )
        events[0]["skipped"] = False
        self.assertIsNone(alarm.reminder(meeting, 80, events))
        with self.assertRaises(ValueError):
            alarm.instant("2026-04-13T09:00")

    def test_playlist(self):
        items = list(
            playlist.select(
                example("playlist", "nights"),
                example("playlist", "library"),
                20,
                date(2026, 4, 13),
            )
        )
        self.assertEqual(items, ["morning/light.mp4", "morning/stretch.mp4"])

    def test_week(self):
        rows = example("week", "nights")
        report = week.report(rows, date(2026, 4, 12), 420)
        self.assertIn("Median change -25 min", report)
        self.assertIn("3.2 tasks/day (5 days)", report)
        with self.assertRaises(ValueError):
            week.report(rows + rows, date(2026, 4, 12), 420)

    def test_pod(self):
        self.assertEqual(pod.check(example("pod"))[0], 0)
        self.assertEqual(pod.check({"away": True})[0], 1)
        self.assertEqual(pod.check({"away": "false"})[0], 2)

    def test_stale_bedtime(self):
        self.assertIsNone(
            bedtime.pending(example("bedtime"), wake.moment("2026-04-12T22:19-04:00"))
        )

    def test_midnight(self):
        for stamp in ["2026-04-12T23:59-04:00", "2026-04-13T00:12-04:00"]:
            data = dict(example("bedtime"), observed=stamp)
            result = subprocess.check_output(
                [
                    sys.executable,
                    str(ROOT / "bedtime" / "bedtime.py"),
                    "--now",
                    stamp,
                    "--state",
                    self.folder,
                ],
                input=json.dumps(data),
                text=True,
            )
            self.assertEqual(
                result.strip(), "Charge your headphones" if "23:59" in stamp else ""
            )

    @patch.object(backup.subprocess, "check_output", return_value=b'{"days":[]}')
    def test_backup(self, call):
        args = (
            self.folder,
            "demo",
            "get_sleep_days",
            '{"date":"@yesterday"}',
            date(2026, 1, 1),
        )
        path = backup.archive(*args)
        self.assertEqual(backup.archive(*args), path)
        call.assert_called_once()
        self.assertIn('{"date":"2025-12-31"}', call.call_args.args[0])
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    @patch.object(backup.subprocess, "check_output", return_value=b'{"isError":true}')
    def test_backup_error(self, call):
        with self.assertRaises(ValueError):
            backup.archive(self.folder, "demo", "get_sleep_days", "{}", date.today())
        self.assertFalse(list(self.folder.iterdir()))
