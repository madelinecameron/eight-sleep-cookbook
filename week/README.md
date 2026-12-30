# Weekly sleep and bedtime

This is the sleep section of my Sunday evening review. It averages hours slept and local bedtime across the available nights. Bedtimes after midnight count toward the preceding evening, so 23:50 and 00:10 average to midnight.

## Try it

Copy `week/` and [connector/](../connector/). From their common parent run `TZ=UTC python3 -m week.week`. The [sample](nights.json) produces `{"sleep_h": 7.5, "bedtime": "12:00am"}`.

## Use your data

Set `DOCTOR_MCP_URL` and `TZ`, then run `python3 -m week.week --live`. I run this on Sundays at 6 pm. It requests records since the date seven days ago and includes both boundary dates. Duration and bedtime are averaged independently when one is missing.

The service reads the [nightly records](../sleep/). The script omits unrelated sections of my weekly review.
