"""Calibration, closing check and bankroll (section 12) and the weekly numbers (section 17)."""
from __future__ import annotations

import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from . import book, stats
from .core import UTC, now_utc, paths, read_json, write_json


def closed_trades(acct) -> pd.DataFrame:
    t = pd.DataFrame([x for x in acct.s["trades"] if x.get("r_multiple") not in (None, "")])
    if t.empty:
        return t
    for c in ("r_multiple", "pnl", "fees", "slippage", "funding", "predicted_p", "predicted_ev_r", "risk_usd"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    t["exit_time"] = pd.to_datetime(t["exit_time"], utc=True)
    t["win"] = (t["r_multiple"] > 0).astype(int)
    return t


def bucket_table(t: pd.DataFrame, cfg: dict) -> list[dict]:
    edges = cfg["calibration"]["buckets"]
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = t[(t["predicted_p"] >= lo) & (t["predicted_p"] < hi)] if not t.empty else t
        out.append({"bucket": f"{lo:.1f}-{min(hi, 1.0):.1f}", "lo": lo, "hi": hi, "n": int(len(sel)),
                    "predicted": float(sel["predicted_p"].mean()) if len(sel) else float("nan"),
                    "realized": float(sel["win"].mean()) if len(sel) else float("nan")})
    return out


def apply_overconfidence_rule(buckets: list[dict], cfg: dict) -> list[str]:
    """Bucket 8+ points below predicted with 30+ trades: shrink every estimate there toward the base rate."""
    c = cfg["calibration"]
    cal = read_json(paths().state / "calibration.json", {"bucket_shrink": {}})
    actions = []
    for b in buckets:
        if b["n"] >= c["min_bucket_trades"] and b["realized"] < b["predicted"] - c["overconfidence_points"] / 100:
            key = f"{b['lo']}-{b['hi']}"
            old = cal["bucket_shrink"].get(key, 1.0)
            cal["bucket_shrink"][key] = round(old * 0.5, 4)
            actions.append(f"shrink bucket {b['bucket']} (realized {b['realized']:.0%} vs predicted "
                           f"{b['predicted']:.0%} over {b['n']} trades): factor {old} -> {old * 0.5}")
    write_json(paths().state / "calibration.json", cal)
    return actions


def equity_stats(acct) -> dict:
    curve = acct.s.get("equity_curve", [])
    if not curve:
        return {"max_dd": 0.0, "longest_below_high_h": 0}
    eq = np.array([x[1] for x in curve], float)
    peak = np.maximum.accumulate(eq)
    dd = 1 - eq / peak
    longest, cur = 0, 0
    for below in eq < peak:
        cur = cur + 1 if below else 0
        longest = max(longest, cur)
    return {"max_dd": float(dd.max()), "longest_below_high_h": int(longest)}


def edge_decay(acct, cfg: dict, week_start: datetime) -> list[str]:
    """A strategy whose realized EV trails predicted EV for 4 weeks in a row is demoted."""
    t = closed_trades(acct)
    st = read_json(paths().state / "edge_decay.json", {})
    out = []
    for sid, rec in book.deployed().items():
        wk = t[(t["strategy"] == sid) & (t["exit_time"] >= pd.Timestamp(week_start))] if not t.empty else t
        if wk.empty:
            continue
        trailing = wk["r_multiple"].mean() < wk["predicted_ev_r"].mean()
        st[sid] = st.get(sid, 0) + 1 if trailing else 0
        if st[sid] >= cfg["calibration"]["edge_decay_weeks"]:
            book.set_status(sid, "demoted", note=f"edge decay: realized EV trailed predicted {st[sid]} weeks in a row")
            out.append(f"demote {sid}: realized EV trailed predicted EV {st[sid]} weeks in a row")
            st[sid] = 0
    write_json(paths().state / "edge_decay.json", st)
    return out


def weekly_numbers(acct, cfg: dict, end: datetime) -> dict:
    start = end - timedelta(days=7)
    t = closed_trades(acct)
    wk = t[(t["exit_time"] >= pd.Timestamp(start)) & (t["exit_time"] < pd.Timestamp(end))] if not t.empty else t
    prev = t[(t["exit_time"] >= pd.Timestamp(start - timedelta(days=7))) & (t["exit_time"] < pd.Timestamp(start))] if not t.empty else t
    allb = bucket_table(t, cfg)
    n_all = len(t)
    out = {"start": start, "end": end, "n": int(len(wk)), "n_prev": int(len(prev)), "n_all": n_all,
           "paper_r": float(wk["r_multiple"].sum()) if len(wk) else 0.0,
           "pred_ev_r": float(wk["predicted_ev_r"].sum()) if len(wk) else 0.0,
           "brier": stats.brier(wk["predicted_p"], wk["win"]) if len(wk) else float("nan"),
           "brier_prev": stats.brier(prev["predicted_p"], prev["win"]) if len(prev) else float("nan"),
           "buckets": allb}
    out["gap_r"] = out["paper_r"] - out["pred_ev_r"]
    ids = [x["trade_id"] for x in acct.s["trades"]]
    meta = pd.DataFrame([x for x in acct.s["trades"] if x["trade_id"] in set(wk["trade_id"])]) if len(wk) else pd.DataFrame()
    def share(col):
        if meta.empty or col not in meta:
            return float("nan")
        v = pd.to_numeric(meta[col], errors="coerce").dropna()
        return float(v.mean()) if len(v) else float("nan")
    out["closing_4h"], out["closing_24h"] = share("moved_our_way_4h"), share("moved_our_way_24h")
    if len(wk):
        rr = wk["risk_usd"].replace(0, np.nan)
        out["costs_r"] = float(((wk["fees"] + wk["slippage"] + wk["funding"].clip(lower=0)) / rr).sum())
        out["fees_r"] = float((wk["fees"] / rr).sum())
        out["slip_r"] = float((wk["slippage"] / rr).sum())
        out["funding_r"] = float((wk["funding"] / rr).sum())
        b = wk.loc[wk["r_multiple"].idxmax()]
        w = wk.loc[wk["r_multiple"].idxmin()]
        out["best"], out["worst"] = (b["trade_id"], float(b["r_multiple"])), (w["trade_id"], float(w["r_multiple"]))
        out["paper_r_ex_best"] = out["paper_r"] - float(b["r_multiple"])
        out["by_strategy"] = wk.groupby("strategy")["r_multiple"].agg(["sum", "count"]).reset_index().values.tolist()
    else:
        out.update(costs_r=0.0, fees_r=0.0, slip_r=0.0, funding_r=0.0, best=None, worst=None,
                   paper_r_ex_best=0.0, by_strategy=[])
    out.update(equity_stats(acct))
    out["equity_r_total"] = float(t["r_multiple"].sum()) if n_all else 0.0
    out["readiness"] = readiness(acct, cfg, end)
    if n_all < cfg["learning"]["min_trades_for_verdict"]:
        out["verdict"] = f"no verdict: {n_all} closed paper trades, need {cfg['learning']['min_trades_for_verdict']}"
    else:
        pred, real = float(t["predicted_p"].mean()), float(t["win"].mean())
        out["verdict"] = ("estimates too high" if real < pred - 0.05 else
                          "estimates too low" if real > pred + 0.05 else "about right") + \
                         f" (predicted {pred:.0%}, realized {real:.0%}, n={n_all})"
    return out


def readiness(acct, cfg: dict, now: datetime) -> dict:
    """How far the paper record is from the bar where talking about real money would even make sense.
    The decision is Kevin's and never happens inside this bot."""
    lc = cfg["learning"]
    closed = [t for t in acct.s["trades"] if t.get("r_multiple") not in (None, "")]
    first = min((pd.Timestamp(t["entry_time"]) for t in acct.s["trades"] if t.get("entry_time")), default=None)
    days = int((pd.Timestamp(now) - first).days) if first is not None else 0
    return {"trades": len(closed), "need_trades": lc["readiness_min_paper_trades"],
            "days": days, "need_days": lc["readiness_min_paper_days"],
            "met": len(closed) >= lc["readiness_min_paper_trades"] and days >= lc["readiness_min_paper_days"]}
