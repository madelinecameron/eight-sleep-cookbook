# Check the Pod before bed

Requires device reads. Start with a question that leaves every setting alone.

> Read get_device_status and get_temperature_settings. Tell me whether my side is online, away, powered on and following a schedule. Show the current level and the bedtime, night and dawn settings if available. Flag unknown values. Leave everything unchanged.

## Optional adjustment

> If my side is online, on and home, preview a one-level decrease for the current segment. Show the old and proposed values and explain when the schedule takes over. If the current level is unknown or already −10, stop. Ask for confirmation before calling set_temperature. After confirmation, recheck the old value, stop if it changed, make one change and verify the result. Show me how to undo it. Never edit the recurring schedule.

**Example** — “Your side is at −2. Change it to −3 until the next schedule segment?”

The connector offers no documented 15-minute override. If you need an exact duration, skip this step. If you later want to restore the previous level, check the current segment and approve the change separately.
