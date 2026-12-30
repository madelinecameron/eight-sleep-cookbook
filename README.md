# Eight Sleep Cookbook

I use my alarm to start a video on the bedroom TV. What plays depends on how I’ve been sleeping. You can use those two routines together or take just the part you want.

| If you want to… | Start here |
| --- | --- |
| Pick something gentler after a rough week | [Plan tomorrow’s playlist](playlist/) |
| Get a second nudge seven minutes after your alarm | [Start the TV](wake/) |
| See how much you slept and when you went to bed | [Review your week](week/) |
| Keep sleep scores and heart measurements in your own journal | [Get your sleep log](sleep/) |

## Use your Eight Sleep data

[Connect your Eight Sleep account](connector/), then run `python3 -m week.week --live` from the repository root with Python 3.10 or later. You’ll see your average sleep duration and bedtime for the week.

Omit `--live` to preview the report with sample nights. All four recipes use read-only access to your Pod.

If you copy a recipe, keep `connector/` next to it. The playlist also uses `wake/` for your video list and playback history.
