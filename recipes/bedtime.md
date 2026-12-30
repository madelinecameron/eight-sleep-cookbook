# Catch an unfinished task at bedtime

The official connector can report away mode. A local sensor or a manual check-in supplies the bedtime event. For a version without sensors, send the prompt yourself when you settle in.

> I'm settling in for the night. Check away mode with get_device_status. If I'm home, look only at the evening checklist below. Choose one unfinished item that takes under two minutes. Give me a single quiet reminder, or say nothing when everything is done. Don't mark anything complete or change the Pod.
>
> Checklist — lock the door (done), put headphones on charge (open), plan the weekend (open, 20 minutes).

**Example** — “Put your headphones on charge for tomorrow.”

## Automate the check-in

Use a transition from empty to occupied on your side inside your chosen bedtime window. Require fresh samples and a known home state. Suppress the reminder if you may already be asleep or if the task list is unavailable. Typing on a laptop in bed can mean you're awake. A quiet laptop alone tells you very little.

Deduplicate by the evening the window started, even if you get back into bed after midnight. Store only that date and the task identifier locally. Retry on the next evening after a dismissal.
