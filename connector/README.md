# Connect your Eight Sleep account

This lets the scripts read your own sleep history, alarms and away mode through [Eight Sleep’s official MCP](https://public-api.8slp.net/connectors). You can skip this for the sample runs and the bedtime reminder.

## Sign in once

Install Node.js 24 or later with npm. These commands install [MCPorter](https://github.com/openclaw/mcporter), save the connection on your computer and open your browser to sign in.

```sh
npm install -g mcporter@0.20.1
mcporter config add eight-official https://public-api.8slp.net/mcp --scope home --auth oauth --oauth-requested-scope "read_sleep read_device"
mcporter auth eight-official
```

The requested permissions are read-only. If you already connected this account through MCPorter, set `EIGHT_SERVER` to the name you gave it.

## Check your first result

Run `python3 -m week.week --live` from the repository root. Compare the average with your Eight Sleep app. For the wake routine, you’ll also need an Eight Sleep membership to read alarms.

The scripts have been tested with sample responses. The exact fields returned after account sign-in still need confirmation. If a read fails, run `mcporter list eight-official --schema` to see the available tools. [eight_sleep.py](eight_sleep.py) handles dates, durations and alarm fields in one place. Keep personal results out of public issues.

## Was I in bed before the alarm?

I use my Eight Sleep Pod to keep the TV from starting in an empty room. A small service checks recent heart-rate readings from my side of the Pod to estimate whether I was in bed at any point in the hour before my alarm. The [wake routine](../wake/) gets a yes, a no or an unknown if there isn’t enough information.

The [official connector](https://public-api.8slp.net/connectors) gives you sleep summaries and sessions, but it doesn’t expose live bed occupancy. My setup uses a separate connection to the same Pod. You can skip this check and use the alarm schedule and away mode alone.
