# Work backward from a meeting

Requires device reads and alarm membership. Only the optional final step needs write access.

> Tomorrow my first meeting starts at 09:00 in my Pod's timezone. Allow 40 minutes to get ready, 25 minutes to travel and 15 minutes of buffer. Read get_device_status and list_alarms. Compute the latest wake time and check existing rings, repeat days, skips and smart wake. Show the exact local date, timezone, proposed time and any conflict. If an enabled alarm already covers the plan, suggest keeping it. If the date or timezone is ambiguous, ask me. Make no changes.

**Example** — 09:00 minus 80 minutes gives 07:40. An active 07:35 alarm already gives five minutes of slack. A skipped 07:35 occurrence does not.

## Optional follow-up

> If a new alarm is needed, preview a single occurrence with its exact time and wake settings. Ask for my approval. Only after I confirm, use create_alarm once if the discovered schema supports that occurrence. Leave recurring alarms untouched. Read the list again and report the next ring and whether the Pod is online.

If the Pod is offline, an accepted change may still be waiting to sync. Check the app before relying on it.
