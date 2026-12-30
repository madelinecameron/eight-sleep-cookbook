# Eight Sleep Cookbook

I use my alarm to start a video on the bedroom TV. What plays depends on how I’ve been sleeping. You can use those two routines together or take just the part you want.

| If you want to… | Start here |
| --- | --- |
| Pick something gentler after a rough week | [Plan tomorrow’s playlist](playlist/) |
| Get a second nudge seven minutes after your alarm | [Start the TV](wake/) |
| See how much you slept and when you went to bed | [Review your week](week/) |
| Keep sleep scores and heart measurements in your own journal | [Get your sleep log](sleep/) |
| Catch an unfinished task before bed | [Send a reminder](bedtime/) |

## Try it without an account

From the repository root, run `python3 -m week.week` with Python 3.10 or later. It uses two fictional nights. Every recipe has an offline example.

For your own nights, [connect Eight Sleep](connector/) and add `--live`. The scripts only read your Pod. The bedtime reminder works on its own.

If you copy a recipe, keep `connector/` next to it. The playlist also uses `wake/` for your video list and playback history.
