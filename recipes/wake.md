# The seven-minute wake-up

Let the alarm do its job first. Seven minutes later, start a short video. The moment someone touches the remote, give them the morning back.

**Requires** device reads, alarm membership, a local scheduler and a player that reports playback. The [offline example](../wake.py) assumes a separate presence source. If you have no sensor, use a manual start instead.

## The evening before

> Read my device status and list my alarms. Find the next enabled, unskipped ring in my timezone. Return its local date, time, UTC offset and whether smart wake is enabled. If away mode is active or there is no eligible alarm, make no plan. Prepare a seven-minute follow-up using my chosen playlist. Do not start playback or change the Pod.

Save the expected occurrence locally. Use the [playlist recipe](playlist.md) if you want a different opener each morning. Decide in advance which player and volume you are comfortable automating.

## The morning

1. Refresh the alarm shortly before the scheduled ring. Cancel a skipped occurrence. Rebuild the plan if its time changes. Smart wake can shift the actual ring, so use a separate confirmed trigger if timing matters.
2. At seven minutes past the expected ring, recheck away mode. Look for fresh occupancy evidence from the hour **before** the alarm. A side can power down at the alarm, and occupancy can lag getting up. Treat missing evidence as unknown. Wait up to three more minutes, then abandon that morning.
3. Allow one start attempt per local morning. Persist the attempt before sending a player command. Record playback only when the player confirms the expected video. If confirmation fails, end the routine and report the failure.
4. Stop on pause, power off, an app switch, a different video or loss of player telemetry. After 12 uninterrupted minutes, optionally offer a [cooler setting](pod.md). Silence leaves the Pod unchanged. End the queue after 30 minutes.

## Replay it offline

Run `python3 wake.py` from the repository root. The example uses elapsed minutes from a 07:00 alarm. The decision function takes normalized local events, independent of any MCP response format. A real scheduler must persist state across restarts and supply fresh evidence and player events.

| Local time | Input | Decision |
| --- | --- | --- |
| 07:06 | Before the delay | Wait |
| 07:07 | Home and occupied before the ring | Request playback |
| 07:08 | Player confirms | Start the playback clock |
| 07:20 | Still playing | Offer cooling once |
| 07:21 | Remote used | End the routine |
