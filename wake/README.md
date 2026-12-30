# Start the TV after your alarm

My alarm wakes me up. A video seven minutes later helps me get out of bed. If I pause it, switch apps or turn off the TV, the script leaves me alone.

## Try it without a TV

Run `python3 -m wake.wake` from the repository root. The [example](wake.json) checks a 7 am alarm at 7:07. The result `[["fire", "alarm"]]` means it’s time to start the first video. Nothing actually plays.

## Use your alarm

[Connect Eight Sleep](../connector/) and run `python3 -m wake.wake --live` during the morning. This previews the decision. An empty list means there’s nothing to do right now.

The script checks the alarm schedule and away mode. A scheduled time can’t tell you whether the alarm actually rang. Run the job before the alarm so it can notice a skipped morning and remember the time if the next ring rolls over to tomorrow.

By default the script uses the alarm and away mode. I also [check my Pod](../connector/#was-i-in-bed-before-the-alarm) to see whether I was in bed during the hour before the alarm. If you have that information, pass `--occupied yes` to proceed, `--occupied no` to skip the morning or `--occupied unknown` to wait for a reading.

## Play videos on a Roku

You’ll need your own Roku connection in MCPorter with `roku_status` and `roku_play_youtube`. Set `ROKU_SERVER` to its name (default `roku`), `WAKE_DEVICE` to your TV name and `WAKE_VIDEOS` to your [video list](videos.json) with real YouTube IDs. Set `WAKE_VOLUME` to a comfortable volume. The default is 25.

Schedule `python3 -m wake.wake --live --apply` every minute from 5 am through 9:59 am local time. This can replace what’s playing on your TV. The script remembers the morning in `~/.local/state/sleep-cookbook/wake-watch.json`.

It follows [last night’s playlist](../playlist/) or picks from your library. For up to 30 minutes it can start another video when one ends. The official connector doesn’t offer my timed cooling setting, so this version leaves the bed temperature alone.
