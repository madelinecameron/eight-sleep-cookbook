# Eight Sleep Cookbook

What should play seven minutes after your alarm? Should tomorrow's meeting change your wake-up time? These recipes use the [official Eight Sleep MCP](https://public-api.8slp.net/connectors) to answer questions like these and show where a second device or a local scheduler helps.

**Private review draft.** All examples are fictional. Nothing runs in the background.

| Recipe | What you get | Beyond Eight Sleep |
| --- | --- | --- |
| [The seven-minute wake-up](recipes/wake.md) | A morning cue that backs off when you take over | Scheduler, player and optional presence sensor |
| [Pick tomorrow's playlist](recipes/playlist.md) | A short queue chosen from your own library | A pasted shortlist and optional calendar context |
| [Review the week](recipes/week.md) | A sleep and workload comparison with one experiment | Optional daily notes |
| [Work backward from a meeting](recipes/alarm.md) | A proposed alarm with a conflict check | An event time or calendar access |
| [Catch an unfinished task at bedtime](recipes/bedtime.md) | One reminder when you settle in | Occupancy sensor or a manual check-in |
| [Check the Pod before bed](recipes/pod.md) | A settings check with an optional reversible change | None |

## Try one now

Connect using the [setup guide](connector.md), then paste this into your client.

> Use Eight Sleep in read-only mode. For my last seven completed nights, show sleep duration by wake date in my account timezone. Flag missing dates and keep naps separate where the data permits. How much did my shortest and longest nights differ? If the daily totals include naps, use sleep sessions to check. Don't change anything.

For a walkthrough without an account, run `python3 wake.py` with Python 3.10 or newer. It simulates a morning using fictional events. Run `python3 -m unittest -v` to check the decisions. Neither command contacts a device.

## Before you automate

Read access to sleep data can expose intimate details. Give each client only the access it needs. Use aggregates when combining sources, keep raw data out of logs and check what your client retains. Ask for approval before every Pod change. An evening plan never grants permission for a morning write.

The recipes describe intended behavior. The [connector notes](connector.md) distinguish verified discovery from calls that require an account.
