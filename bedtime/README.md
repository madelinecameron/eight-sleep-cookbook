# Remind someone about an unfinished task

Run this when your bedtime routine starts. You choose the trigger, the tasks and where to send the reminder. The script only needs Python 3.10+ and [notify.py](../connector/notify.py). It works without a Pod or an account.

## Try it

Copy `bedtime/` and `connector/` together. Run these from their common parent.

```sh
python3 -m bedtime.bedtime
python3 -m bedtime.bedtime --task "Lock the door"
```

The first command prints `Still to do: Pack tomorrow's lunch`. The second stays silent because the door is already marked done in the [example](bedtime.json).

## Plug in your tasks

Have your task app or script produce a JSON array like this one.

```json
[
  {"content": "Lock the door", "done": false},
  {"content": "Charge the headphones", "done": true}
]
```

Save it as `tasks.json` or pipe the array directly into the command.

```sh
python3 -m bedtime.bedtime --live --task "Lock the door" < tasks.json
```

- `--task` matches the exact title. A completed, missing or future task produces no message. Omit the flag to pick the first unfinished task in list order.
- If your source only returns open tasks, omit `done`. Otherwise use JSON `true` or `false`.
- Add an optional `due` date in YYYY-MM-DD format for recurring tasks. After midnight, the script still checks the previous evening until local noon.

## Send the alert

Run the check from your own schedule or bedtime event. Supply a fresh task list each time. For example, on a Linux desktop with `notify-send` installed, run the following to display a notification.

```sh
python3 -m bedtime.bedtime --live --task "Lock the door" --send notify-send -- < tasks.json
```

Put `--send` last. The command receives the reminder as one final argument. Without it the script only prints a preview.

After a successful send, the script stays quiet until noon. The default state file is `~/.local/state/sleep-cookbook/bedtime.json`. Use a separate `--state PATH` for each independent reminder or recipient.
