#!/usr/bin/env python3
"""Decide whether the proposal job should look for new release figures today.

The job runs every day, but only calls Claude (which costs money) when it is useful:
- 1, 3 or 7 days after an ISM, AMT or Beige Book release whose figures are not on
  the page yet (the retries cover a late publisher or an estimated date), or
- on the 1st of the month when a source has fewer than 3 future dates listed in
  data/schedule.json, so the job can add the next ones.

Writes due=true or due=false to $GITHUB_OUTPUT and prints the reason.
Usage:  python scripts/release_due.py
"""
import datetime as dt
import os

import schedule_lib

RETRY_DAYS = (1, 3, 7)


def main():
    today = dt.date.today()
    sched, statuses = schedule_lib.all_status(today)
    reasons = []
    for row, st in statuses:
        low = st["low_dates"]
        if low and today.day == 1:
            reasons.append(f"{row['id']}: fewer than {schedule_lib.LOW_DATES} future release dates listed")
        if "fred" in row["shows"]:
            continue  # FRED series refresh on their own every weekday
        cov = schedule_lib.parse_period(st["covered"])
        for r in row["releases"]:
            days_since = (today - dt.date.fromisoformat(r["date"])).days
            if days_since in RETRY_DAYS and schedule_lib.parse_period(r["period"]) > cov:
                reasons.append(f"{row['id']}: {r['period']} released {r['date']}, not on the page yet")
    due = bool(reasons)
    print("Due: " + ("; ".join(reasons) if due else "nothing released that the page is missing"))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"due={'true' if due else 'false'}\n")


if __name__ == "__main__":
    main()
