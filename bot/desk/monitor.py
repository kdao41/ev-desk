"""Hourly health check and drift alarms (section 11). Anything wrong: stop new entries and say exactly what."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import book
from .core import now_utc, paths, read_json, write_json


def health(acct, frames: dict[str, pd.DataFrame], refresh: dict, cfg: dict) -> dict:
    s = acct.s
    now = pd.Timestamp(now_utc())
    problems, notes = [], []
    # heartbeat: data updated recently
    for sym, df in frames.items():
        if df.empty:
            problems.append(f"{sym}: no live data at all")
            continue
        age_h = (now - (df.index[-1] + pd.Timedelta(hours=1))) / pd.Timedelta(hours=1)
        if age_h > cfg["monitor"]["heartbeat_max_age_hours"]:
            problems.append(f"{sym}: newest closed bar is {age_h:.1f}h old (limit {cfg['monitor']['heartbeat_max_age_hours']}h)")
    for k, v in (refresh.get("failed") or {}).items():
        problems.append(f"data refresh failed for {k}: {v}")
    # reconcile: positions <-> ledger, equity <-> ledger
    open_ids = {p["trade_id"] for p in s["positions"]}
    ledger_open = {t["trade_id"] for t in s["trades"] if t.get("exit_time") in (None, "")}
    if open_ids != ledger_open:
        problems.append(f"reconcile: positions {sorted(open_ids)} != open trades in ledger {sorted(ledger_open)}")
    closed_pnl = sum(float(t["pnl"]) for t in s["trades"] if t.get("pnl") not in (None, ""))
    expect_cash = cfg["account"]["paper_capital"] + closed_pnl
    if abs(expect_cash - s["cash_equity"]) > 0.05:
        problems.append(f"reconcile: cash equity {s['cash_equity']:.2f} != capital + closed P&L {expect_cash:.2f}")
    # every open position has a stop on the right side
    for p in s["positions"]:
        st = p.get("stop")
        if st is None or not math.isfinite(st) or (p["side"] > 0 and st >= p["entry_px"]) or (p["side"] < 0 and st <= p["entry_px"]):
            problems.append(f"MISSING/INVALID STOP on {p['trade_id']}")
    # errors since the last check
    last = read_json(paths().state / "monitor.json", {}).get("last_check")
    ev = paths().logs / f"events-{now:%Y-%m}.csv"
    errs = 0
    if ev.exists():
        e = pd.read_csv(ev)
        if last:
            e = e[pd.to_datetime(e["time_utc"], utc=True) > pd.Timestamp(last)]
        errs = int((e["kind"] == "error").sum())
        rl = int(e["detail"].astype(str).str.contains("429").sum())
        if rl:
            notes.append(f"{rl} rate-limit warnings since last check")
    if errs:
        notes.append(f"{errs} errors since last check (see bot/logs)")
    sl = slippage_vs_assumed(acct, cfg)
    if sl.get("n") and sl["slippage_bps"] > 2 * sl["assumed_slip_bps_market"]:
        notes.append(f"paper slippage {sl['slippage_bps']:.1f}bps is over 2x the {sl['assumed_slip_bps_market']:.1f}bps assumed")
    write_json(paths().state / "monitor.json", {"last_check": now.isoformat(), "problems": problems, "notes": notes})
    return {"ok": not problems, "problems": problems, "notes": notes}


def drift_alarms(acct, cfg: dict) -> list[str]:
    """Pause a strategy whose last 20 paper trades fall below the worst 5% of its backtest runs."""
    w = cfg["monitor"]["drift_window"]
    out = []
    closed = [t for t in acct.s["trades"] if t.get("r_multiple") not in (None, "")]
    for sid, rec in book.deployed().items():
        rs = [float(t["r_multiple"]) for t in closed if t["strategy"] == sid]
        floor = (rec.get("ev_stats") or {}).get("drift_floor_r")
        if len(rs) >= w and floor is not None and sum(rs[-w:]) < floor:
            book.set_status(sid, "paused", note=f"drift alarm: last {w} paper trades {sum(rs[-w:]):+.1f}R < "
                                                f"backtest worst-5% {floor:+.1f}R")
            out.append(f"DRIFT ALARM: {sid} paused. Last {w} paper trades {sum(rs[-w:]):+.1f}R, below the backtest's "
                       f"worst 5% ({floor:+.1f}R).")
    return out


def slippage_vs_assumed(acct, cfg: dict) -> dict:
    closed = [t for t in acct.s["trades"] if t.get("pnl") not in (None, "")]
    if not closed:
        return {"n": 0}
    notional = sum(float(t["entry_price"]) * float(t["size"]) * 2 for t in closed)
    slip = sum(float(t["slippage"]) for t in closed)
    fees = sum(float(t["fees"]) for t in closed)
    return {"n": len(closed), "slippage_bps": 1e4 * slip / notional if notional else 0.0,
            "fees_bps": 1e4 * fees / notional if notional else 0.0,
            "assumed_fee_bps": 1e4 * cfg["costs"]["venues"][cfg["costs"]["venue"]]["taker"],
            "assumed_slip_bps_market": 1e4 * cfg["costs"]["slippage_market"]}
