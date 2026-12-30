# Build a morning playlist

[playlist.py](playlist.py) writes an M3U playlist that fits your time budget. It prefers quiet tracks if the median of the latest two nights falls below the seven-day median or if fewer than three nights are available. Otherwise it prefers upbeat tracks.

## What you need

Python 3.10+, a [library](library.json) and [sleep totals](nights.json) by wake date. To play the result, use an M3U player such as mpv. The sample paths are fictional.

## Try it here

```sh
./playlist.py library.json --day 2026-04-13 --minutes 20 < nights.json
```

The output starts with `#EXTM3U` and lists `light.mp4` and `stretch.mp4`. Together they use 14 minutes. Omit `--day` for today. The default budget is 30 minutes.

## Use your media

Copy `library.json` to your home directory. Give each item an absolute path, duration in minutes and a tone of `quiet` or `upbeat`. Set `played` to the last play date to exclude a track for seven days. The script leaves your library unchanged.

After [connector setup](../connector/), run this before your [wake command](../wake/). A failed refresh leaves the previous playlist in place.

```sh
../connector/eight nights | ./playlist.py "$HOME/library.json" --minutes 25 > "$HOME/morning.m3u.tmp" &&
  mv "$HOME/morning.m3u.tmp" "$HOME/morning.m3u"
```
