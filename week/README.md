# Compare two weeks of sleep

[week.py](week.py) compares consecutive seven-day windows. It shows how many nights are available, median minutes asleep and how many minutes fell short of your target. Longer nights do not offset shorter ones.

## What you need

Python 3.10+ and a JSON array like [nights.json](nights.json). Each row needs a unique wake date and minutes asleep. Add `tasks` if you also track completed tasks by day. The script counts zero tasks and skips missing counts.

## Try it here

```sh
./week.py --target 420 < nights.json
```

The sample has one night in the first week and seven in the second. The second week's median is 435 minutes, down 25 minutes. The report also compares average task counts on days below and at or above the target.

## Use your own dates

The window ends on the latest wake date by default. Use `--end YYYY-MM-DD` to select another day. Missing nights stay missing. The default target is 420 minutes.

```sh
../connector/eight nights | ./week.py --target 450
```

For that command, complete [connector setup](../connector/) and request enough days to cover both weeks. The connector supplies sleep only. To include task counts, join your own records by wake date before passing them to the script.
