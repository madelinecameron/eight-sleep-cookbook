# Pick tomorrow's wake-up videos

At 10 pm I use the past week of sleep, recent playback and the next day's context to choose an ordered sequence of videos. The picker writes a dated JSON file that the [wake routine](../wake/) reads the next morning.

## Try the input locally

From the checkout root, run `python3 -m playlist.playlist`. It prints the model input using [fictional nights](nights.json) and [fictional videos](../wake/videos.json). No model is called.

The picker sorts nights by date and converts sleep duration to hours. With at least four scores it compares the means of the earlier and later halves. A five-point shift counts as improving or worse. The example returns `worse`.

## Use your own setup

Copy `playlist/`, `wake/` and [connector/](../connector/). Set `EIGHT_SLEEP_MCP_URL`, `WAKE_VIDEOS` and the same timezone and state paths as the wake job. Run `python3 -m playlist.playlist --live` to inspect the brief. It includes recent videos, interruptions and the unblocked catalog.

My private mood, task and calendar clients are omitted. Supply their results with `--context PATH`. The optional JSON keys are `happiness`, `tasks`, `calendar_yesterday`, `calendar_today` and `calendar_tomorrow`. Missing sources are left out.

To request a pick, set `LITELLM_URL` to your gateway base URL, configure `LITELLM_API_KEY` and `LITELLM_MODEL`, then run `python3 -m playlist.playlist --live --pick`. This sends the brief, including sleep and any supplied personal context, to that model and can incur charges.

The model chooses from your catalog. Unknown, blocked and duplicate IDs are discarded. The result goes to `~/.local/state/sleep-cookbook/wake-pick.json`. A paused morning suppresses the pick.
