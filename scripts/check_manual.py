#!/usr/bin/env python3
"""Sanity-check data/manual.json before a proposed update reaches a pull request.

Usage:  python scripts/check_manual.py

Fails (exit 1) if the file is not valid JSON, is missing a field the page builder
needs, has a figure outside a plausible range, or moves any period backwards
compared with the version on main. Standard library only.
"""
import datetime as dt
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "manual.json"

# Plausible ranges. Anything outside is treated as a typo or a misread source.
RANGES = {
    "ISM_PMI": (25.0, 80.0),     # diffusion index, 50 = no change
    "USMTO": (100.0, 3000.0),    # $ millions per month
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MAX_BEIGE = 8

errors = []


def err(msg):
    errors.append(msg)


def period(text, where):
    """'Nov 2026' -> (2026, 11)."""
    try:
        mon, year = text.split()
        return int(year), MONTHS.index(mon) + 1
    except (ValueError, AttributeError):
        err(f"{where}: period '{text}' is not like 'Nov 2026'")
        return None


def load_main():
    try:
        raw = subprocess.run(["git", "show", "HEAD:data/manual.json"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        return json.loads(raw)
    except Exception:
        return None


def main():
    try:
        data = json.loads(PATH.read_text())
    except Exception as e:
        print(f"ERROR: data/manual.json is not valid JSON ({e})", file=sys.stderr)
        sys.exit(1)
    old = load_main() or {}

    try:
        approved = dt.date.fromisoformat(data["approved"])
        if approved > dt.date.today():
            err("approved date is in the future")
    except Exception:
        err("'approved' must be a date like 2026-12-22")

    for key, (lo, hi) in RANGES.items():
        ind = data.get("indicators", {}).get(key)
        if not isinstance(ind, dict):
            err(f"{key}: missing")
            continue
        for f in ("latest", "prior"):
            v = ind.get(f)
            if not isinstance(v, (int, float)) or not lo <= v <= hi:
                err(f"{key}.{f} = {v!r} is outside the plausible range {lo}-{hi}")
        if not ind.get("source"):
            err(f"{key}: source is empty")
        lp = period(ind.get("latest_period"), f"{key}.latest_period")
        pp = period(ind.get("prior_period"), f"{key}.prior_period")
        if lp and pp and pp != (lp[0] - 1, lp[1]):
            err(f"{key}: prior period must be the same month one year before the latest")
        old_ind = old.get("indicators", {}).get(key, {})
        if lp and old_ind.get("latest_period"):
            olp = period(old_ind["latest_period"], f"{key} on main")
            if olp and lp < olp:
                err(f"{key}: latest period moved backwards ({old_ind['latest_period']} -> {ind['latest_period']})")

    beige = data.get("beige")
    if not isinstance(beige, list) or not beige:
        err("beige: missing or empty")
    else:
        if len(beige) > MAX_BEIGE:
            err(f"beige: {len(beige)} entries, keep at most {MAX_BEIGE}")
        isos = []
        for i, b in enumerate(beige):
            text = (b.get("text") or "").strip()
            if not text or len(text) > 400:
                err(f"beige[{i}]: text is empty or too long")
            try:
                d = dt.date.fromisoformat(b["iso"] + "-01")
                isos.append(d)
                if b.get("date") != f"{MONTHS[d.month - 1]} {d.year}":
                    err(f"beige[{i}]: date '{b.get('date')}' does not match iso '{b['iso']}'")
            except Exception:
                err(f"beige[{i}]: iso must be like 2026-12")
        if isos != sorted(isos) or len(set(isos)) != len(isos):
            err("beige: entries must be in date order with no repeats")
        old_beige = old.get("beige") or []
        if old_beige and isos and isos[-1] < dt.date.fromisoformat(old_beige[-1]["iso"] + "-01"):
            err("beige: newest entry is older than the newest on main")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    print("data/manual.json looks sound.")


if __name__ == "__main__":
    main()
