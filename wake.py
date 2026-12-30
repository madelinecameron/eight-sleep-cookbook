"""Replay a fictional morning. No network, device or filesystem access."""

from dataclasses import dataclass


@dataclass
class Morning:
    attempted_at: int | None = None
    started_at: int | None = None
    offered: bool = False
    ended: bool = False

    def stop(self, reason):
        self.ended = True
        return reason

    def tick(self, minute, *, eligible=None, home=None, occupied=None, player=None):
        """Call once per minute from the expected ring, with a fresh state each day."""
        if self.ended:
            return "done"
        if eligible is False or home is False:
            return self.stop("cancel")
        if self.attempted_at is None:
            if minute >= 10:
                return self.stop("expired")
            if minute < 7:
                return "wait"
            if occupied is False:
                return self.stop("empty bed")
            if not (eligible is True and home is True and occupied is True):
                return "wait"
            self.attempted_at = minute
            return "request playback"
        if player == "interrupted":
            return self.stop("hand over")
        if home is not True:
            return self.stop("home status unknown")
        if self.started_at is None:
            if player != "playing" or minute > self.attempted_at + 1:
                return self.stop("playback unconfirmed")
            self.started_at = minute
            return "playback confirmed"
        if player != "playing":
            return self.stop("lost playback")
        elapsed = minute - self.started_at
        if elapsed >= 30:
            return self.stop("end queue")
        if elapsed >= 12 and not self.offered:
            self.offered = True
            return "ask about cooling"
        return "continue"


if __name__ == "__main__":
    morning = Morning()
    for minute in range(6, 22):
        player = None if minute < 8 else "playing"
        if minute == 21:
            player = "interrupted"
        action = morning.tick(
            minute, eligible=True, home=True, occupied=True, player=player
        )
        if action != "continue":
            print(f"07:{minute:02d}  {action}")
