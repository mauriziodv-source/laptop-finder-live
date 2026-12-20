"""Check a schedule file and show when the next run would start.

The schedule file is plain JSON that you edit by hand. Example:

    {
      "frequency": "weekly",
      "start_time": "09:00",
      "weekday": "sunday"
    }

Fields:
  frequency   "nightly" (every day), "weekly" (once a week on weekday), or "off"
  start_time  24-hour local time, "HH:MM", for example "03:00" or "21:30"
  weekday     "monday" ... "sunday"; used only when frequency is "weekly"

Usage (from the project folder):
    python schedule_check.py control/schedule.json
    python schedule_check.py ..\\renewal-radar\\control\\schedule.json

It prints the next start time, or the first problem it finds. It does not change the file.
"""
import json
import re
import sys
from datetime import datetime, timedelta

FREQUENCIES = {"nightly", "weekly", "off"}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def problems(schedule):
    """Return a list of human-readable problems; an empty list means the file is valid."""
    found = []
    freq = schedule.get("frequency")
    if freq not in FREQUENCIES:
        found.append(f"frequency must be one of {sorted(FREQUENCIES)}, got {freq!r}")
    if freq != "off":
        start = schedule.get("start_time")
        if not isinstance(start, str) or not TIME_RE.match(start):
            found.append(f"start_time must be HH:MM in 24-hour time, got {start!r}")
    if freq == "weekly":
        day = schedule.get("weekday")
        if day not in WEEKDAYS:
            found.append(f"weekday must be one of {WEEKDAYS}, got {day!r}")
    return found


def next_run(schedule, now):
    """Return the next start as a datetime, or None if the schedule is off."""
    if schedule.get("frequency") == "off":
        return None
    hour, minute = map(int, schedule["start_time"].split(":"))
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if schedule["frequency"] == "nightly":
        if candidate <= now:
            candidate += timedelta(days=1)
        return candidate
    target = WEEKDAYS.index(schedule["weekday"])
    days_ahead = (target - candidate.weekday()) % 7
    candidate += timedelta(days=days_ahead)
    if candidate <= now:
        candidate += timedelta(days=7)
    return candidate


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    try:
        # utf-8-sig accepts files saved by Notepad with a byte-order mark.
        with open(path, encoding="utf-8-sig") as f:
            schedule = json.load(f)
    except (OSError, ValueError) as err:
        print(f"Cannot read {path}: {err}")
        return 1
    found = problems(schedule)
    if found:
        print(f"{path} has problems:")
        for item in found:
            print(f"  - {item}")
        return 1
    upcoming = next_run(schedule, datetime.now().astimezone())
    if upcoming is None:
        print(f"{path} is valid. Schedule is OFF: runs start by hand only.")
    else:
        print(f"{path} is valid. Next scheduled start: {upcoming.strftime('%A %Y-%m-%d %H:%M')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
