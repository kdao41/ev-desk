"""Strategy statuses (research -> survivor -> paper, or killed) and the approvals queue.
"Ask me first: any new market, rule change or anything that touches real money." Restarting after
the kill switch and challenger swaps wait for Kevin's "yes". Promotions to PAPER wait too unless
config approvals.auto_promote_to_paper is on (Kevin's standing yes, 2026-12-01)."""
from __future__ import annotations

import os
import re

import yaml

from .core import log_event, now_utc, paths, read_json, write_json

STATUSES = ("research", "killed", "permutation", "survivor", "approval_pending", "paper", "challenger", "paused", "demoted")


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


def lab_strategies(cfg: dict) -> dict:
    """Killed strategies (tested on the current engine) whose out-of-sample mean R per trade after
    costs was at least lab.min_oos_net_r. They trade the experimental account with their tested params."""
    import json as _json
    lc = cfg.get("lab") or {}
    if not lc.get("enabled"):
        return {}
    from .research import ENGINE_VERSION
    out = {}
    for sid, rec in strategies_state().items():
        if sid in (lc.get("exclude") or []) or rec.get("status") != "killed":
            continue
        if (rec.get("engine_version") or 0) < ENGINE_VERSION or not rec.get("backtest_id"):
            continue
        f = paths().backtests / rec["backtest_id"] / "summary.json"
        if not f.exists():
            continue
        sm = _json.loads(f.read_text())
        if sm.get("modal_params") and (sm.get("oos_mean_r") if sm.get("oos_mean_r") is not None else -9) >= lc.get("min_oos_net_r", 0.0):
            out[sid] = {"params": sm["modal_params"], "backtest_id": rec["backtest_id"], "lab": True,
                        "oos_mean_r": float(sm["oos_mean_r"]), "oos_trades": int(sm.get("oos_trades") or 0),
                        "base_rate": float(sm.get("base_rate") or 0), "failed_at": sm.get("failed_at") or "",
                        "ev_stats": {"mean_net_r": float(sm["oos_mean_r"])}}
    return out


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


def auto_promoted(sid: str, text: str) -> None:
    """Record an automatic promotion; the hourly run sends each one to Telegram once."""
    p = paths().state / "auto_promotions.json"
    a = read_json(p, [])
    a.append({"strategy": sid, "text": text, "time": now_utc().isoformat(timespec="seconds"), "sent": False})
    write_json(p, a)
    log_event("approval_approved", f"auto-promoted {sid} to paper (standing yes)", strategy=sid)


def unsent_auto_promotions() -> list[dict]:
    p = paths().state / "auto_promotions.json"
    a = read_json(p, [])
    out = [dict(x) for x in a if not x.get("sent")]
    if out:
        for x in a:
            x["sent"] = True
        write_json(p, a)
    return out


def manual_pauses() -> list[str]:
    """bot/approvals.yaml can also hold `pause: [S05]` to stop a paper strategy without a Claude session."""
    p = paths().bot / "approvals.yaml"
    if not p.exists():
        return []
    raw = yaml.safe_load(p.read_text()) or {}
    return [str(x).upper() for x in raw.get("pause", []) or []]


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
