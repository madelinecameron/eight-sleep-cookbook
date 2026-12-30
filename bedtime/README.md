# Send one bedtime reminder

[bedtime.py](bedtime.py) chooses the first unfinished task that takes two minutes or less. It runs between 8 pm and 3 am local time and treats both sides of midnight as one evening.

## What you need

Python 3.10+, a writable state directory and a [JSON snapshot](bedtime.json). For live use you need a task list and your own source of occupancy and awake status. The [connector](../connector/) can add away mode. Eight Sleep does not provide live occupancy through the official MCP.

## Try it here

```sh
state=$(mktemp -d)
./bedtime.py --state "$state" --now 2026-04-12T22:16-04:00 < bedtime.json
./bedtime.py --state "$state" --now 2026-04-12T22:17-04:00 < bedtime.json
```

The first run prints `Charge your headphones`. The second stays silent. Use separate state directories for testing and daily use.

## Send a desktop notification

Have your sensor integration refresh `$HOME/bedtime.json` using the sample fields. Include the UTC offset in `observed`. Run this on updates from a Linux desktop session with `notify-send` installed.

```sh
../connector/eight bedtime < "$HOME/bedtime.json" |
  ./bedtime.py --state "$HOME/.local/state/bedtime" --run notify-send --
```

The script requires `away` to be false, `occupied` and `awake` to be true, and a reading no older than three minutes. It appends the task title as one argument to your command. A failed notification still consumes the evening's attempt. Without `--run` it prints the task instead.
