# Remind me when I get into bed

I use this for an evening medication reminder. It checks whether the recurring task is still open when I get into bed. After midnight, tomorrow evening's task can already appear, so the check uses the date the evening began.

## Try it

Copy `bedtime/` and [connector/](../connector/). Run `python3 -m bedtime.bedtime` from their common parent. The [example](bedtime.json) runs just after midnight. It skips the next evening's task and prints `Bedtime: Evening routine`.

## Use your own task

Set `SIGNALS_URL` and supply a JSON array of open tasks on stdin. My private task client filters to the evening routine first. Supply only those tasks, with `content` and a `due` date in YYYY-MM-DD format. The script selects the first task due that evening or earlier.

```sh
python3 -m bedtime.bedtime --live < open-evening-tasks.json
```

I poll every five minutes from 21:02 through 02:57. An empty bed or unknown occupancy produces no reminder. A night begins at 9 pm and retains its date until noon.

For actual delivery, append `--send` followed by your notification command. It receives the message as its last argument. A successful command records the night once in `~/.local/state/sleep-cookbook/bedtime.json`. The private phone button and task completion handler are omitted.
