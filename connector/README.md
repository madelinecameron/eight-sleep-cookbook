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

## Optional home signals

You might want the TV to stay off if you never went to bed. A service you trust can read sources you allow, such as a bed sensor, and answer a single yes/no question. The [wake routine](../wake/) can use that answer without seeing the underlying sensor data. No particular service is required.
