# Shared connections

The bedtime reminder only uses the local notification helper. Other jobs read from several services. Copy this folder next to the routine you want. The examples use the Python standard library. The services themselves are separate.

## Live inputs

Set only the environment variables required by your recipe. Use service URLs you control. The [MCP client](mcp.py) speaks Streamable HTTP and handles JSON or event streams. It expects an already accessible endpoint and has no OAuth client.

| Variable | Calls and results |
| --- | --- |
| `EIGHT_SLEEP_MCP_URL` | `get_sleep_history` returns [nights](../sleep/history.json). `list_alarms` returns an `alarms` array like the one inside [pod](../wake/wake.json). Optional `set_temperature` takes a side, Fahrenheit target and duration in minutes. |
| `DOCTOR_MCP_URL` | `sleep` takes an inclusive `since` date and returns [normalized nights](../sleep/daily.json) from the sleep records. |
| `ROKU_MCP_URL` | `roku_play_youtube` takes `device`, `video_id` and `volume`. `roku_status` takes `device` and returns power, active app and media player state. See [tv_state](../wake/wake.py). |
| `SIGNALS_URL` | Base URL for [presence reads](signals.py). The wake and meal routines use this service. |
| `TZ` | Local IANA timezone, for example `Europe/Paris`. Use the timezone of your alarm and scheduler. |

## Presence

`GET /signals/in_bed` and `GET /signals/away_from_home` return `{"value": true}`, false or null in the same field. My service uses the Pod's recent heart-rate readings, side state and other local evidence to judge occupancy. Turning off away mode alone cannot confirm that I'm home.

For the wake job, `GET /signals/in_bed/history` takes `start`, `end` and `step=2m`. Return an `intervals` array of objects with the same `value` field. Any true sample counts as occupied. An entirely false series counts as empty. Missing or inconclusive readings stay unknown.

If you have your own presence source, replace `value` and `ever` in [signals.py](signals.py). Preserve the unknown case.

## Notifications

[notify.py](notify.py) passes the message as one final argument to a local command. Exit successfully to mark the reminder sent. This replaces my private phone and chat integrations. Previewing a message leaves state unchanged.
