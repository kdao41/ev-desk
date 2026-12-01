"""Event playbook (section 10): no new entries from 30 min before a release to 30 min after,
then wait 15 min, confirm price on two sources, and resume at half size. Never trade the headline."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import yaml

from .core import UTC, local_tz, paths

ET = ZoneInfo("America/New_York")


@dataclass
class Event:
    name: str
    when: datetime  # UTC
    source: str


def load_events() -> list[Event]:
    p = paths().bot / "events.yaml"
    if not p.exists():
        return []
    raw = yaml.safe_load(p.read_text()) or {}
    out = []
    for e in raw.get("events", []):
        d = date.fromisoformat(str(e["date"]))
        hh, mm = (int(x) for x in str(e["time_et"]).split(":"))
        when = datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET).astimezone(UTC)
        out.append(Event(e["name"], when, e.get("source", "")))
    return sorted(out, key=lambda x: x.when)


def status_at(t: datetime, cfg: dict, events: list[Event] | None = None) -> dict:
    """blackout: no new entries. confirm: waiting / need two-source check. half: half size until UTC day end."""
    ec = cfg["events"]
    events = load_events() if events is None else events
    for e in events:
        start = e.when - timedelta(minutes=ec["blackout_before_min"])
        end = e.when + timedelta(minutes=ec["blackout_after_min"])
        resume = end + timedelta(minutes=ec["resume_wait_min"])
        if start <= t < resume:
            return {"state": "blackout", "event": e.name, "event_time": e.when, "resume_at": resume}
        if resume <= t and t.astimezone(UTC).date() == e.when.astimezone(UTC).date():
            return {"state": "half_size", "event": e.name, "event_time": e.when, "resume_at": resume}
    return {"state": "clear"}


def bar_overlaps_blackout(bar_open: datetime, cfg: dict, events: list[Event]) -> bool:
    """With hourly bars, an order may not go live in any bar that touches a blackout window."""
    ec = cfg["events"]
    bar_end = bar_open + timedelta(hours=1)
    for e in events:
        start = e.when - timedelta(minutes=ec["blackout_before_min"])
        resume = e.when + timedelta(minutes=ec["blackout_after_min"] + ec["resume_wait_min"])
        if bar_open < resume and bar_end > start:
            return True
    return False


def upcoming(t: datetime, hours: float, events: list[Event] | None = None) -> list[Event]:
    events = load_events() if events is None else events
    return [e for e in events if t <= e.when <= t + timedelta(hours=hours)]


def write_calendar_md(cfg: dict, now: datetime) -> None:
    tz = local_tz(cfg)
    ev = load_events()
    lines = ["# Calendar", "",
             "Every event with its time in UTC and in Kevin's time zone. Source dates come only from the "
             "official BLS and Fed calendars (bot/events.yaml lists the pages). 2027 FOMC dates are "
             "tentative until the Fed confirms them at the meeting before.", "",
             f"Rules: no new entries from {cfg['events']['blackout_before_min']} min before to "
             f"{cfg['events']['blackout_after_min']} min after; wait {cfg['events']['resume_wait_min']} min, "
             "confirm price on two sources, resume at half size for the rest of the UTC day. "
             "Before each release, check a gap through every stop stays inside the daily loss limit.", "",
             "| event | UTC | local | days away |", "|---|---|---|---|"]
    for e in ev:
        if e.when < now - timedelta(days=7):
            continue
        loc = e.when.astimezone(tz)
        lines.append(f"| {e.name} | {e.when:%Y-%m-%d %H:%M} | {loc:%a %b %d %I:%M %p %Z} | "
                     f"{(e.when - now).days} |")
    (paths().root / "calendar.md").write_text("\n".join(lines) + "\n")
