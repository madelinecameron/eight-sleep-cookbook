# Run a command after your alarm

[wake.py](wake.py) remembers the next alarm, waits seven minutes after its scheduled time and launches a command once that morning. It works even when the alarm list rolls forward to tomorrow.

## What you need

- Python 3.10+ and a writable directory to share state between runs.
- For daily use, a scheduler, fresh [alarm and away data](wake.json) and a command to launch. The [connector](../connector/) can supply both readings with alarm membership.
- For the playback example, install mpv and create a [playlist](../playlist/) or substitute your own command.

## Try it here

```sh
state=$(mktemp -d)
./wake.py --state "$state" --now 2026-04-13T06:59-04:00 < wake.json
./wake.py --state "$state" --now 2026-04-13T07:07-04:00 < wake.json
./wake.py --state "$state" --now 2026-04-13T07:08-04:00 < wake.json
```

Expect `arm`, `dry run` and `already attempted`. Dry runs consume the attempt in that state directory. Keep it separate from live state.

## Schedule it

Run once per minute during your morning window. Change the checkout path in this crontab entry. The scheduler needs access to the audio session and all executables on PATH.

```cron
* 5-10 * * * cd "$HOME/eight-sleep-cookbook/wake" && ../connector/eight wake | ./wake.py --state "$HOME/.local/state/wake" --run mpv --playlist="$HOME/morning.m3u"
```

Put `--delay 10` before `--run` for ten minutes. Everything after `--run` belongs to the command. A failed launch consumes the attempt. The player controls when playback stops.

An enabled, unskipped alarm must be seen within three minutes before the scheduled time. The launch window lasts three minutes. Away mode or unknown home status cancels the plan. If you supply `occupied_before` from your own sensor, it must be true. The schedule cannot confirm an actual ring, and a skip between polls can be missed.
