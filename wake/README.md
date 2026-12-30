# The seven-minute wake-up

I use the scheduled alarm as the clock. My Pod can switch off at the alarm and presence can lag after I get up, so I check the hour **before** the alarm. After playback starts, the TV tells the routine when to leave me alone.

## Try the decision locally

From the checkout root, run `python3 -m wake.wake`. The [example](wake.json) has a 7 am alarm, a positive pre-alarm occupancy reading and a known home state. At 7:07 it returns `[["fire", "alarm"]]`. Set `in_bed_before_alarm` to `null` to see it wait.

## What you need

Copy `wake/` and [connector/](../connector/). Configure `EIGHT_SLEEP_MCP_URL`, `ROKU_MCP_URL`, `SIGNALS_URL` and your timezone. Set `WAKE_VIDEOS` to an absolute path to your own [catalog](videos.json) with real YouTube IDs. The included IDs are fictional. Set `WAKE_DEVICE` to your Roku name, `WAKE_SIDE` to your Pod side and `WAKE_VOLUME` to a suitable volume.

- `python3 -m wake.wake --live` previews the current decision without saving state or controlling anything.
- `python3 -m wake.wake --live --apply` can replace what's playing on the TV and saves state. I run the job every minute from 05:00 through 09:59 local time.
- Adding `--cool` also enables a real Pod write. After 12 uninterrupted minutes the routine requests 55°F for 20 minutes by default. Check `WAKE_COLD_F` and `WAKE_COLD_MIN` before enabling it. This requires a custom server that supports timed writes.

## What happens each morning

1. Use the earliest enabled alarm for the local day. A dismissal observed before the ring skips that morning. Away mode, a paused routine or an empty bed can also cancel it.
2. Wait until at least 05:30 and seven minutes after the alarm. Allow up to 30 minutes past the intended start for missing signals. Stop trying by 10 am.
3. Start the first eligible video from [last night's pick](../playlist/). Fall back to a random unblocked video, preferring an opener of at least three minutes and avoiding the previous seven days when possible.
4. When a video ends, play another during the 30-minute window. A pause, app change, different video or power-off stops follow-ups. Three consecutive missing TV responses also stop them.

State lives in `~/.local/state/sleep-cookbook/`. The watcher reads `wake-pick.json` and writes `wake-watch.json`. Optional `wake-blocked.json` takes `{"blocked":["video-id"]}` and `wake-pause.json` takes `{"until":"YYYY-MM-DD"}` for the first active day.

A recorded attempt alone does not prove playback. Check `plays` and the Roku result. The private morning card and alert routing are omitted.
