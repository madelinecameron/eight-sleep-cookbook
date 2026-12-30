# Work backward from a meeting

[alarm.py](alarm.py) subtracts preparation and travel time from a meeting and writes an iCalendar reminder. It leaves your Pod alarms unchanged.

## What you need

Python 3.10+, a meeting timestamp with a UTC offset, and a JSON array of [upcoming alarms](alarms.json). Use `[]` if you have none. A calendar app that imports `.ics` files can display the reminder. Live alarm reads require [connector setup](../connector/) and Eight Sleep membership.

## Try it here

```sh
./alarm.py 2026-04-13T09:00-04:00 --lead 80 < alarms.json
```

The example allows 80 minutes for a 9 am meeting. The skipped alarm does not count, so you get a 7:40 am reminder, encoded as `DTSTART:20260413T114000Z` in UTC. Change `skipped` to `false` to try the conflict check.

## Save a reminder

Choose your own meeting date and offset. The lead time defaults to 80 minutes.

```sh
../connector/eight alarms | ./alarm.py 2027-04-12T09:00-04:00 --lead 80 > meeting.ics
```

An enabled, unskipped alarm in the 15 minutes leading up to the target, including the target itself, suppresses the reminder. In that case the script explains why on stderr and the redirected file is empty. Only import a nonempty file.
