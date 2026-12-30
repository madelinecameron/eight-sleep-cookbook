# Eight Sleep Cookbook

Copy one script, feed it JSON, and use the output in your own routine. Python 3.10+ and the standard library are enough for the local examples. [Connect to Eight Sleep](connector.md) for live reads.

| Take this file | What it does |
| --- | --- |
| [wake.py](wake.py) | Launch a command seven minutes after a scheduled alarm, once per morning |
| [playlist.py](playlist.py) | Pick videos from your library using your last seven nights and write an M3U |
| [week.py](week.py) | Compare two weeks of sleep and optional task counts |
| [backup.py](backup.py) | Save a private daily JSON snapshot through MCPorter |
| [alarm.py](alarm.py) | Work backward from a meeting and create a calendar reminder unless an alarm covers it |
| [bedtime.py](bedtime.py) | Send one unfinished task to a notification command when you settle in |
| [pod.py](pod.py) | Check connectivity, away mode, power and temperature for a shell script |

## Play something after the alarm

Run these two ticks from the checkout. The first remembers the next alarm. The second prints `dry run`. Repeat it to see the duplicate guard.

```sh
state=$(mktemp -d)
./wake.py --state "$state" --now 2026-04-13T06:59-04:00 < examples/wake.json
./wake.py --state "$state" --now 2026-04-13T07:07-04:00 < examples/wake.json
```

After [setup](connector.md), run this every minute in your local morning window. Replace the player and file with your own command. Use a separate state directory for dry runs.

```sh
./eight wake | ./wake.py --state "$HOME/.local/state/wake" --run mpv --playlist="$HOME/morning.m3u"
```

The script needs an unskipped alarm observed within three minutes **before** its scheduled time. It remembers that time when the next ring rolls forward. Away mode, an unknown home state or an explicit `occupied_before: false` cancels the plan. Occupancy is optional and comes from your own sensor. A schedule cannot confirm that the alarm actually rang. A last-second skip between polls can be missed.

Use `--delay 10` for a ten-minute delay. The launch window lasts three minutes. A failed command returns an error and consumes the day's attempt. The script leaves playback and stopping to your player.

## Build the playlist

```sh
./playlist.py examples/library.json --day 2026-04-13 --minutes 20 < examples/nights.json
```

Copy [library.json](examples/library.json) and replace the fictional paths with absolute paths. Use `quiet` or `upbeat` for tone. Set `played` to the last play date to exclude a track for a week. Two shorter nights favor quiet tracks. A sparse history does too. Omit `--day` for today. With a live connection and your own library, run this before the alarm. A failed refresh leaves yesterday's playlist intact.

```sh
./eight nights | ./playlist.py "$HOME/library.json" --minutes 25 > "$HOME/morning.m3u.tmp" &&
  mv "$HOME/morning.m3u.tmp" "$HOME/morning.m3u"
```

## Try the other scripts

```sh
./week.py --target 420 < examples/nights.json
./pod.py < examples/pod.json
./alarm.py 2026-04-13T09:00-04:00 --lead 80 < examples/alarms.json
./bedtime.py --state "$(mktemp -d)" --now 2026-04-12T22:16-04:00 < examples/bedtime.json
```

- **Week** groups nights by wake date. Missing nights stay missing. Add `tasks` to compare daily counts above and below your own target in minutes.
- **Pod** exits with 0 for ready, 1 for attention or 2 for unknown settings.
- **Alarm** writes iCalendar to stdout. Redirect it to a new `.ics` file and import it if nonempty. An active alarm within 15 minutes before the target suppresses the reminder. This leaves Pod alarms alone.
- **Bedtime** needs a local [sensor and task snapshot](examples/bedtime.json) no older than three minutes. Between 8 pm and 3 am local time it picks the first open task of two minutes or less. Use `--run notify-send --` on Linux to pass the title as a single argument. Omit `--now` for real use.

Run `python3 -m unittest` from the checkout to test the scripts offline.
