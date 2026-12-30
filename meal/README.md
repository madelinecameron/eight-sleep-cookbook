# Skip the meal card when away

This is an indirect use of the Pod. My weekday meal reminder asks the presence service whether I'm away. A true or unknown answer suppresses the card. Only a confirmed home reading allows it.

## Try it

Copy `meal/` and [connector/](../connector/). Run `python3 -m meal.meal` from their common parent. The simulated Monday picks the first entry in [meals.json](meals.json). Each weekday advances one position, wrapping at the end of the list.

## Use it

Set `SIGNALS_URL`, replace the sample meals with your own and run `python3 -m meal.meal --live < meal/meals.json`. I schedule this at 10:15 am on weekdays.

Append `--send` and your notification command to deliver the message. Successful delivery records the date in `~/.local/state/sleep-cookbook/meal.json`. This exports the initial suggestion and home check. Private chat reactions and ordering links from my own list are omitted.
