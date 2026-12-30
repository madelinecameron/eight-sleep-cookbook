# Keep a sleep log

If you already track your days in a journal or spreadsheet, use this to bring in sleep scores, bedtimes, wake times, average heart rate and HRV. You get one line per day.

## Try it

Run `python3 -m sleep.sleep --daily` from the repository root. The [sample night](history.json) has a sleep score of 82. Without `--daily` you’ll also see the full record for that night.

## Use your own nights

[Connect Eight Sleep](../connector/) and run `python3 -m sleep.sleep --live --daily`. This asks for the seven days ending yesterday. For the full records through today, use `python3 -m sleep.sleep --live`.

The script prints the results. If you save them in your own journal, update matching dates when you run it again. That lets a night that was still processing fill in later.
