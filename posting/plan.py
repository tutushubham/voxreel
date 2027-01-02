"""The posting calendar: what goes out next, what is late, and posting it on its day.

    python3 posting/plan.py show <folder>/list.csv
    python3 posting/plan.py due <folder>/list.csv

See posting/README.md.
"""
from __future__ import annotations
import argparse
import csv
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import post as poster

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
SOON = 2  # posting days ahead that should already be approved


def history(row: dict) -> dict:
    """Real posts only, not private tests."""
    return {k: v for k, v in poster.history(row["folder"] / "final").items() if k in poster.PLATFORMS}


def load(listing: Path) -> tuple[list[dict], dict]:
    """Rows in posting order. Each reel's folder sits beside the folder that holds the list."""
    settings = json.loads((listing.parent / "settings.json").read_text(encoding="utf-8"))
    settings = {"days": [DAYS.index(d) for d in settings["days"]], "time": time.fromisoformat(settings["time"]),
                "zone": ZoneInfo(settings["zone"])}
    with listing.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["folder"] = listing.resolve().parent.parent / row["reel"]
        row["not_before"] = date.fromisoformat(row["not_before"]) if row.get("not_before") else date.min
    return rows, settings


def stage(row: dict) -> str:
    """Worked out from the reel's files, so nobody has to keep it up to date."""
    final = row["folder"] / "final"
    done, yes = history(row), final / "approval.json"
    if yes.exists():
        places = json.loads(yes.read_text(encoding="utf-8"))["on"]
        posted = [p for p in places if done.get(p, {}).get("state") == "posted"]
        if len(posted) == len(places):
            return "posted"
        return "partly posted" if done else "approved"
    if done:
        return "posted"
    if (final / "checks.json").exists():
        return "needs your yes"
    return "being made" if row["folder"].exists() else "not started"


def forecast(rows: list[dict], settings: dict, now: datetime) -> list[tuple[date, dict | None]]:
    """Give each reel still to post the next free posting day, never before its own date."""
    waiting = [r for r in rows if stage(r) != "posted"]
    day = now.date() if now.time() < settings["time"] else now.date() + timedelta(days=1)
    if any(now.date() in posted_on(r, settings) for r in rows):
        day = now.date() + timedelta(days=1)
    slots = []
    while waiting:
        if day.weekday() in settings["days"]:
            row = next((r for r in waiting if r["not_before"] <= day), None)
            if row:
                waiting.remove(row)
            slots.append((day, row))
        day += timedelta(days=1)
    return slots


def posted_on(row: dict, settings: dict) -> set[date]:
    return {datetime.fromisoformat(p["at"]).astimezone(settings["zone"]).date()
            for p in history(row).values() if p.get("at")}


def show(rows: list[dict], settings: dict, now: datetime) -> str:
    slots = forecast(rows, settings, now)
    done = sum(stage(r) == "posted" for r in rows)
    out = ["# Posting calendar", "", f"{done} of {len(rows)} posted. Reels go out at {settings['time']:%H:%M}, {settings['zone']} time.",
           "", "| Day | Reel | State |", "| --- | --- | --- |"]
    for i, (day, row) in enumerate(slots):
        state = stage(row) if row else ""
        late = i < SOON and row and state not in ("approved", "partly posted")
        out.append(f"| {day:%a} {day.day} {day:%b %Y} | {row['title'] if row else '(nothing to post)'} | {state}{' (late)' if late else ''} |")
    return "\n".join(out)


def due(rows: list[dict], settings: dict, now: datetime) -> tuple[bool, str]:
    """Post today's reel: the first approved one. At most one reel a day. Returns (all fine, what happened)."""
    if now.weekday() not in settings["days"]:
        return True, "Today isn't a posting day"
    if now.time() < settings["time"]:
        return True, f"Too early. Today's reel goes out at {settings['time']:%H:%M}"
    halfway = [r for r in rows if stage(r) == "partly posted"]
    if not halfway and any(now.date() in posted_on(r, settings) for r in rows):
        return True, "Today's reel is already out"
    ready = halfway or [r for r in rows if stage(r) == "approved" and r["not_before"] <= now.date()]
    if not ready:
        return False, "Nothing is approved, so nothing was posted today"
    final, fine, said = ready[0]["folder"] / "final", True, [ready[0]["title"]]
    for place in json.loads((final / "approval.json").read_text(encoding="utf-8"))["on"]:
        if poster.history(final).get(place, {}).get("state") == "posted":
            continue
        try:
            said.append(f"{place}: {poster.post(final, place)}")
        except poster.Stop as e:
            fine = False
            said.append(f"{place}: NOT posted. {e}")
    return fine, "\n".join(said)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=("show", "due"))
    p.add_argument("listing", type=Path)
    a = p.parse_args()
    rows, settings = load(a.listing)
    now = datetime.now(settings["zone"])
    if a.do == "show":
        print(show(rows, settings, now))
        return 0
    fine, said = due(rows, settings, now)
    print(said)
    return 0 if fine else 1


if __name__ == "__main__":
    sys.exit(main())
