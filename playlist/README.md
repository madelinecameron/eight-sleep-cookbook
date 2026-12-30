# Let last week’s sleep shape tomorrow’s playlist

After a few short nights, I’d rather start the day with something calm. On a busy morning, I might want a push to get moving. This script picks from videos you already like and tries to avoid ones you just watched.

I run it at 10 pm. In the morning, the [wake script](../wake/) can play the picks on my TV.

## See what the picker looks at

From the repository root, run `python3 -m playlist.playlist`. You’ll see a few sample nights and [two fictional videos](../wake/videos.json). The sleep scores dip toward the end of the week. That’s the cue to favor a gentler start.

## Use your own videos

1. [Connect Eight Sleep](../connector/). Keep the `playlist/`, `wake/` and `connector/` folders together.
2. Copy [videos.json](../wake/videos.json). Replace the examples with videos you like. For a YouTube link, use the part after `v=` as the ID.
3. Point the script at your list and preview what it would share.

```sh
export WAKE_VIDEOS="$HOME/videos.json"
python3 -m playlist.playlist --live
```

## Make the picks

The preview stops before calling a model. To choose the videos, set `LITELLM_URL`, `LITELLM_API_KEY` and `LITELLM_MODEL` for your own model service. Then run `python3 -m playlist.playlist --live --pick`.

This sends your sleep summary, recent plays and video list to that service. It may cost money. The result is a short note and a playlist for tomorrow, saved in `~/.local/state/sleep-cookbook/wake-pick.json`. Nothing plays tonight.

Want the picker to know about a big day ahead? Add `--context tomorrow.json` to both commands. A file containing `{"calendar_tomorrow":["Early presentation"]}` is enough. Only include details you’re comfortable sharing.
