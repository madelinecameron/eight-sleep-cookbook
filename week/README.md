# How much sleep did you get this week?

I check two numbers on Sunday evening. How long did I sleep on average, and what time did I usually go to bed?

## Try it

Run `TZ=UTC python3 -m week.week` from the repository root. The [sample](nights.json) has one bedtime at 11:50 pm and another at 12:10 am. The average is midnight, with 7½ hours of sleep.

## See your week

[Connect Eight Sleep](../connector/) and run `python3 -m week.week --live`. Use your local timezone. The report includes the available nights from this time last week through today, including both dates. Missing nights don’t count as zero.

For individual days, use the [sleep log](../sleep/).
