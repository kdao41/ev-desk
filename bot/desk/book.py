"""Strategy statuses (research -> survivor -> paper, or killed) and the approvals queue.
"Ask me first: any new market, rule change or anything that touches real money." Promotions,
demotions and restarting after the kill switch all wait for Kevin's "yes"."""
from __future__ import annotations

import os
import re

import yaml

from .core import log_event, now_utc, paths, read_json, write_json

STATUSES = ("research", "killed", "survivor", "approval_pending", "paper", "challenger", "paused", "demoted")


def strategies_state() -> dict:
    return read_json(paths().state / "strategies.json", {})


def save_strategies(st: dict) -> None:
    write_json(paths().state / "strategies.json", st)


def get(sid: str) -> dict:
    return strategies_state().get(sid, {"status": "research"})


def set_status(sid: str, status: str, **extra) -> None:
    assert status in STATUSES, status
    st = strategies_state()
    rec = st.get(sid, {})
    old = rec.get("status", "research")
    rec.update(extra)
    rec["status"] = status
    rec.setdefault("history", []).append({"time": now_utc().isoformat(timespec="seconds"),
                                          "from": old, "to": status, "note": extra.get("note", "")})
    st[sid] = rec
    save_strategies(st)
    log_event("status", f"{old} -> {status} {extra.get('note', '')}", strategy=sid)


def deployed() -> dict:
    return {k: v for k, v in strategies_state().items() if v.get("status") == "paper"}


def challengers() -> dict:
    return {k: v for k, v in strategies_state().items() if v.get("status") == "challenger"}


# ---------- approvals

def approvals() -> list[dict]:
    return read_json(paths().state / "approvals.json", [])


def save_approvals(a: list[dict]) -> None:
    write_json(paths().state / "approvals.json", a)


def request_approval(kind: str, subject: str, change: str, impact: str) -> dict | None:
    a = approvals()
    for x in a:
        if x["kind"] == kind and x["subject"] == subject and x["status"] == "pending":
            return None  # already asked
    n = 1 + max([int(x["id"].split("-")[1]) for x in a] or [0])
    item = {"id": f"A-{n:04d}", "kind": kind, "subject": subject, "change": change, "impact": impact,
            "status": "pending", "created": now_utc().isoformat(timespec="seconds")}
    a.append(item)
    save_approvals(a)
    log_event("approval_requested", f"{kind}: {change}", ref=item["id"])
    return item


def decide(aid: str, yes: bool, via: str) -> dict | None:
    a = approvals()
    for x in a:
        if x["id"] == aid and x["status"] == "pending":
            x["status"] = "approved" if yes else "rejected"
            x["decided"] = now_utc().isoformat(timespec="seconds")
            x["via"] = via
            save_approvals(a)
            log_event("approval_" + x["status"], x["change"], ref=aid)
            return x
    return None


REPLY = re.compile(r"^\s*(yes|no)\s+(A-\d{4})\s*$", re.I)


def parse_reply(text: str):
    m = REPLY.match(text or "")
    return (m.group(1).lower() == "yes", m.group(2).upper()) if m else None


def manual_decisions() -> list[tuple[bool, str]]:
    """Fallback to Telegram: edit bot/approvals.yaml on GitHub (approve: [A-0001], reject: [...])."""
    p = paths().bot / "approvals.yaml"
    if not p.exists():
        return []
    raw = yaml.safe_load(p.read_text()) or {}
    out = [(True, x) for x in raw.get("approve", []) or []] + [(False, x) for x in raw.get("reject", []) or []]
    return [(y, str(x).upper()) for y, x in out]
