# Read from the official MCP

The scripts take JSON on stdin. [eight](eight) is the optional Bash adapter for [Eight Sleep](https://public-api.8slp.net/connectors). It uses jq and [MCPorter](https://github.com/openclaw/mcporter) for OAuth and tool calls. The backup script only needs MCPorter.

## Connect once

With Node 24+, npm and jq installed, run the following on your own computer. Sign in through the browser.

```sh
npm install -g mcporter@0.20.1
mcporter config add eight-official https://public-api.8slp.net/mcp --scope home --auth oauth --oauth-requested-scope "read_sleep read_device"
mcporter auth eight-official
mcporter list eight-official --schema
```

If you already have a connection in MCPorter, set `EIGHT_SERVER` to its name instead. The scripts only read. Alarm access requires an Eight Sleep membership.

## Save a daily snapshot

```sh
./backup.py "$HOME/.local/share/sleep" --tool get_device_status
```

Run daily to keep one response per tool per local date. Files are created with owner-only permissions. The default tool is `get_sleep_days`. If your tool requires date arguments, pass its JSON object via `--args`. Put `@today` or `@yesterday` in date values for automatic local date substitution. Keep the destination outside source control.

## Wire up a pipeline

Inspect one response locally before scheduling. The adapter was exercised with a local MCP fixture. The official tool names are documented, but the account-specific response shapes have not been verified. The [examples](examples) show the scripts' input format. Adjust the jq selectors in [eight](eight) if your response differs.

```sh
mcporter call eight-official.get_device_status --output json
./eight pod | ./pod.py
./eight nights | ./week.py
./eight alarms | ./alarm.py 2027-04-12T09:00-04:00 --lead 80
```

| Command | Source | Fields consumed |
| --- | --- | --- |
| `./eight nights` | `get_sleep_days` | Wake date and minutes asleep from each day. Pass a JSON argument object as the next shell argument if needed. |
| `./eight alarms` | `list_alarms` | Next ring with timezone offset, enabled and skipped flags |
| `./eight wake` | Alarms and `get_device_status` | Alarm array and away mode |
| `./eight pod` | Device status and `get_temperature_settings` | Away, online, side power and integer level from −10 to +10 |
| `./eight bedtime` | Device status plus stdin | Adds away mode to your local task and sensor data |

For example, if your daily rows contain `seconds_asleep`, change the nights projection to `{date, minutes: (.seconds_asleep / 60)}`. Check units against the app. The official tools do not supply live occupancy.

## Schedule a command

A sample crontab entry for a morning cue on Linux follows. Replace the checkout path and ensure the cron user has MCPorter, Node, jq and the player on PATH. The command reads the alarm ahead of time and needs access to your audio session.

```cron
* 5-10 * * * cd "$HOME/eight-sleep-cookbook" && ./eight wake | ./wake.py --state "$HOME/.local/state/wake" --run mpv --playlist="$HOME/morning.m3u"
```

If login expires, run `mcporter auth eight-official` interactively again. Scheduled reads use cached authorization and cannot open a browser.
