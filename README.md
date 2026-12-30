# Eight Sleep Cookbook

These are the Eight Sleep parts of my daily routines. The wake-up scripts talk to my custom Pod server. The reporting and meal scripts use derived sleep records or presence decisions. The bedtime reminder works with any task list.

Run any example from the repository root with Python 3.10+. The default commands use fictional data and make no network calls.

| When I run it | What I use it for | Try it |
| --- | --- | --- |
| 10 pm | [Choose tomorrow's videos](playlist/) using the past week of sleep and recent mornings | `python3 -m playlist.playlist` |
| Every minute from 5 to 10 am | [Start the bedroom TV](wake/) after my alarm and stop intervening when I take over | `python3 -m wake.wake` |
| Nightly and daily | [Refresh sleep records](sleep/) and extract daily metrics | `python3 -m sleep.sleep` |
| Sunday at 6 pm | [Calculate average sleep and bedtime](week/) for my weekly review | `python3 -m week.week` |
| At bedtime | [Send a reminder](bedtime/) if a chosen task is still open | `python3 -m bedtime.bedtime` |
| Weekdays at 10:15 am | [Show a meal suggestion](meal/) only when I’m home | `python3 -m meal.meal` |

## Take a routine

Copy the recipe folder and [connector](connector/) together. The playlist also uses [wake](wake/) for the video catalog and playback history. Run the commands from their common parent. Each README describes the inputs you need to replace and the parts that stay in my private setup.

**The MCP integrations use my own contracts.** The [official Eight Sleep connector](https://public-api.8slp.net/connectors) has different tools and authentication. Connecting it alone will not supply live occupancy, my sleep database or timed cooling.

Run `python3 -m unittest` for the offline tests.
