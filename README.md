# Eight Sleep Cookbook

Pick a folder and copy it. Each recipe has a Python script and a README with everything you need to run it. Six include fictional inputs you can use offline. Backup reads directly from an authenticated account.

| Folder | What it does | What you supply for daily use |
| --- | --- | --- |
| [wake](wake/) | Run a command seven minutes after an alarm | Scheduler, alarm feed and a command |
| [playlist](playlist/) | Build an M3U playlist based on recent sleep | Media library and sleep history |
| [alarm](alarm/) | Work backward from a meeting to create a calendar reminder | Meeting time and upcoming alarms |
| [bedtime](bedtime/) | Send one unfinished task as you settle in | Occupancy, awake status and a task list |
| [pod](pod/) | Check whether the bed is ready | Device and temperature settings |
| [week](week/) | Compare two weeks of sleep and optional task counts | Nightly sleep totals |
| [backup](backup/) | Save daily snapshots to disk | MCPorter and a private destination |

## Try one offline

With Python 3.10 or later, run this from the checkout. No Python packages are required.

```sh
cd week
./week.py < nights.json
```

## Use your own data

The scripts accept the same JSON you see in each folder. For live reads, follow [connector setup](connector/) and keep that folder beside your recipe. If you already have a data source, pipe its output directly into the script. Backup uses MCPorter directly.

Run `python3 -m unittest` from the repository root for the offline test suite.
