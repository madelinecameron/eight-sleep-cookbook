import unittest

from wake import Morning


class WakeTests(unittest.TestCase):
    def test_delay_and_retry(self):
        morning = Morning()
        ready = dict(home=True, eligible=True, occupied=True)
        self.assertEqual(morning.tick(6, **ready), "wait")
        self.assertEqual(morning.tick(7, home=True, eligible=True), "wait")
        self.assertEqual(morning.tick(8, **ready), "request playback")
        self.assertEqual(morning.tick(9, **ready), "playback unconfirmed")
        self.assertEqual(morning.tick(10, **ready), "done")
        self.assertIsNone(morning.started_at)

    def test_missing_evidence_expires(self):
        morning = Morning()
        self.assertEqual(morning.tick(7), "wait")
        self.assertEqual(morning.tick(10), "expired")

    def test_veto(self):
        for field in ("home", "eligible", "occupied"):
            with self.subTest(field=field):
                morning = Morning()
                evidence = dict(home=True, eligible=True, occupied=True)
                evidence[field] = False
                morning.tick(7, **evidence)
                self.assertTrue(morning.ended)
                self.assertIsNone(morning.attempted_at)

    def test_clock_starts_at_confirmation(self):
        morning = Morning(attempted_at=7)
        live = dict(home=True, player="playing")
        self.assertEqual(morning.tick(8, **live), "playback confirmed")
        self.assertEqual(morning.tick(19, **live), "continue")
        self.assertEqual(morning.tick(20, **live), "ask about cooling")
        self.assertEqual(morning.tick(21, **live), "continue")
        self.assertEqual(morning.tick(38, **live), "end queue")

    def test_interruptions_preempt_cooling(self):
        for player in ("interrupted", None):
            morning = Morning(attempted_at=7, started_at=8)
            morning.tick(20, home=True, player=player)
            self.assertTrue(morning.ended)
            self.assertFalse(morning.offered)

    def test_late_confirmation(self):
        morning = Morning(attempted_at=7)
        self.assertEqual(
            morning.tick(12, home=True, player="playing"), "playback unconfirmed"
        )
