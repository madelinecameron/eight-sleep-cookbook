# Save daily Eight Sleep snapshots

[backup.py](backup.py) saves a tool's JSON response once per local date. It keeps the original response fields, so you can archive data before deciding how to analyze it.

## What you need

- Python 3.10+ and MCPorter on PATH. Follow [Connect once](../connector/#connect-once) to sign in. Backup skips the Bash adapter and jq.
- A private, writable directory on a filesystem that supports hard links. Use a different directory per account.
- Permission for the tool you choose. Alarm reads require a membership.

## Run it here

```sh
./backup.py --help
./backup.py "$HOME/.local/share/sleep" --tool get_device_status
```

The first command runs offline. The second reads your account and prints the saved path, such as `2026-04-13-get_device_status.json`. Files are owner-only. Repeating the same command that day returns the existing file, even if you change the arguments.

## Schedule a daily read

Use the same command in your scheduler with an absolute script path. Choose `get_sleep_days` (default), `get_sleep_sessions`, `get_device_status`, `get_temperature_settings` or `list_alarms`. Choose a different connection with `--server NAME`.

Check `mcporter list eight-official --schema` for required arguments. Supply a JSON object with `--args`. Inside the object, `@today` and `@yesterday` expand to local dates in YYYY-MM-DD format. If login expires, sign in interactively again. The scheduled command cannot open a browser.
