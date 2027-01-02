"""Release schedule logic shared by the page builder, the proposal job and the checks.

data/schedule.json lists, for each source, its upcoming release dates and the data
period each release brings. Everything else the page says about timing is worked out
here from that list and from the data files, so nothing on the page is typed by hand:

- "Latest on this page" comes from data/fred.json or data/manual.json.
- "Next release" is the first listed date after today.
- A source is "behind" when a release for a newer period came out more than
  `grace_days` ago and the page still shows an older period.

Periods are "2026-11" for a month or "2026-Q3" for a quarter. Standard library only.
"""
import datetime as dt
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LOW_DATES = 3  # fewer future dates than this and the list needs topping up


def load(name):
    return json.loads((ROOT / "data" / name).read_text())


def parse_period(p):
    """'2026-11' -> (2026, 11); '2026-Q3' -> (2026, 3)."""
    y, rest = p.split("-")
    return int(y), int(rest.lstrip("Q"))


def period_text(p):
    y, n = parse_period(p)
    return f"Q{n} {y}" if "Q" in p else f"{MONTHS[n - 1]} {y}"


def pretty_date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def covered(row, fred, manual):
    """The period the page shows for this source, as '2026-11' or '2026-Q3'."""
    shows = row["shows"]
    if "fred" in shows:
        s = fred["series"][shows["fred"]]
        y, m, _ = (int(x) for x in s["latest_date"].split("-"))
        return f"{y}-Q{(m - 1) // 3 + 1}" if s["freq"] == "Q" else f"{y}-{m:02d}"
    if "manual" in shows:
        mon, year = manual["indicators"][shows["manual"]]["latest_period"].split()
        return f"{year}-{MONTHS.index(mon) + 1:02d}"
    return manual["beige"][-1]["iso"]


def release_text(row, r):
    """'Dec 2026 data on Jan 5, 2027', with the estimate name or an 'estimated' note."""
    when = pretty_date(r["date"])
    if "beige" in row["shows"]:
        what = "Next report"
    else:
        what = f"{period_text(r['period'])} {r['label'] if r.get('label') else 'data'}"
    if r.get("estimated"):
        note = row.get("estimate_note", "estimated")
        return f"{what} around {when} (estimated: {note})"
    return f"{what} on {when}"


def status(row, fred, manual, today=None):
    """Everything the page and the jobs need to know about one source today."""
    today = today or dt.date.today()
    cov = covered(row, fred, manual)
    rels = sorted(row["releases"], key=lambda r: r["date"])
    future = [r for r in rels if dt.date.fromisoformat(r["date"]) > today]
    grace = dt.timedelta(days=row.get("grace_days", 2))
    missed = [r for r in rels
              if dt.date.fromisoformat(r["date"]) + grace <= today
              and parse_period(r["period"]) > parse_period(cov)]
    return {
        "covered": cov,
        "covered_text": period_text(cov) + (" report" if "beige" in row["shows"] else ""),
        "next": future[0] if future else None,
        "next_text": release_text(row, future[0]) if future else "Dates not listed yet",
        "behind": missed[-1] if missed else None,
        "low_dates": len(future) < LOW_DATES,
    }


def all_status(today=None):
    fred, manual, sched = load("fred.json"), load("manual.json"), load("schedule.json")
    return sched, [(row, status(row, fred, manual, today)) for row in sched["rows"]]
