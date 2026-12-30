# Refresh nightly sleep records

My collector rereads seven nights so a night still processing can be updated later. A second job pulls the fields I use in my daily log. Both scripts use the morning I woke up as the date.

## Try both stages

Copy `sleep/` and [connector/](../connector/). Run these commands from their common parent with Python 3.10+.

- `python3 -m sleep.sleep` converts [Pod history](history.json) into one JSON row per night. Stage minutes become seconds. The row includes scores, duration, heart and breathing metrics, temperatures, processing status and the raw night.
- `python3 -m sleep.sleep --daily` reads [normalized nights](daily.json) and extracts sleep score, HRV, resting heart rate, bedtime and wake time. The example gives a score of 82 and HRV of 46.

## Connect it

Add `--live` to the first command with `EIGHT_SLEEP_MCP_URL` configured. My database updates rows keyed by `night` and `source`. The portable script prints the rows so you can pass them to your existing storage.

For `--daily --live`, set `DOCTOR_MCP_URL` to the service reading those records. My 06:30 job collects yesterday and refreshes the six preceding dates. Missing nights leave existing values alone. The two commands use different response formats. The [weekly report](../week/) also reads the normalized format.
