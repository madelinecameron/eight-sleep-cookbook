# Connect Eight Sleep

Start at [Eight Sleep for AI agents](https://public-api.8slp.net/connectors). Use its link for your hosted client, or choose one local setup below. The remote endpoint uses Streamable HTTP with OAuth. A local client needs a browser for consent.

## Local clients

Choose a name that is free in your client. These commands use `eight-official` to avoid replacing an existing integration. If setup already completed sign-in, skip the login command.

### Codex

```sh
codex mcp add eight-official --url https://public-api.8slp.net/mcp
codex mcp login eight-official
```

### Claude Code

```sh
claude mcp add --transport http eight-official https://public-api.8slp.net/mcp
claude mcp login eight-official
```

### Hermes

```sh
hermes mcp add eight-official https://public-api.8slp.net/mcp --auth oauth
hermes mcp login eight-official
```

Check the requested permissions before accepting. Eight Sleep offers one decision for the whole request. If the client asks for more than you want, deny it and narrow the request in your client if supported. Local tools share a Connected apps entry. Revoking it disconnects all of them.

After connecting, ask the client to list the tools exposed by eight-official. For a first read, ask for the account timezone from `get_device_status` with device access, or the number of days returned for last week by `get_sleep_days` with sleep access. Stop if a tool is missing. Use the client's discovered schema for arguments.

## What the official server exposes

| Scope | Tools | Use |
| --- | --- | --- |
| `read_sleep` | `get_sleep_days`, `get_sleep_sessions`, `get_sleep_session` | Daily summaries, naps, stage details and overnight measurements |
| `read_device` | `get_device_status`, `get_temperature_settings`, `list_alarms` | Account timezone, connectivity, away mode, levels and upcoming rings |
| `write_device` | `create_alarm`, `update_alarm`, `delete_alarm` | Manage alarms, including skipping the next occurrence |
| `write_device` | `set_pod_power`, `set_temperature`, `update_temperature_schedule` | Control your side or edit its recurring schedule |

Alarms and recurring schedule edits require membership. Away mode blocks writes. Alarm edits can queue while offline. Power and temperature require an online Pod and, on newer models, a connected cover. The side must already be on for a temperature change. Levels range from −10 to +10 and a manual adjustment lasts through the current schedule segment. Never pass Fahrenheit or a legacy device level directly.

Eight Sleep instructs clients to check before each change. Read back the setting after a write and retain its undo instructions. Ask again before undoing. If a request times out, check state before retrying. The documented limits include 10 attempted changes per five minutes and 50 per day.

## Porting a local routine

- Replace a history lookup with daily summaries or individual sessions. Check units, dates and naps before comparing results.
- Cache the next expected ring **before** it happens. Once it passes, the next ring can move to tomorrow. An expected time alone cannot establish that an alarm rang.
- The published tools provide no live occupancy or current sleep-state feed. A powered side, recent device contact or yesterday's sleep session cannot establish that someone is in bed.
- The connector cannot snooze or stop a ringing alarm or toggle away mode. It documents no automatic timed temperature reset. Keep those assumptions out of scheduled workflows.

## Verification

On 2026-12-30 the [resource metadata](https://public-api.8slp.net/.well-known/oauth-protected-resource/mcp) advertised the three scopes above. The [authorization server](https://auth-api.8slp.net/.well-known/oauth-authorization-server) advertised authorization code, refresh tokens and S256 PKCE. An unauthenticated MCP initialize returned HTTP 401 with a Bearer challenge pointing at that metadata.

The tool inventory and limits come from [Eight Sleep's developer section](https://public-api.8slp.net/connectors). Client command syntax was checked locally. Authenticated tool discovery, account responses and device writes remain untested.
