"""Builds docs/data.json for the public dashboard (docs/index.html) at the end of every run.
Everything here is paper. Secrets never go in it: no tokens, no chat IDs."""
from __future__ import annotations

import json
import math
from datetime import timedelta

import numpy as np
import pandas as pd

from . import book, calibration, events as ev_mod
from .core import fmt_both, local_tz, now_utc, paths, read_json, write_json
from .strategies.library import BY_ID, LIBRARY


def _num(x, nd=4):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if not math.isfinite(x) else round(x, nd)


def _downsample(curve: list, n: int = 1200) -> list:
    if len(curve) <= n:
        return curve
    step = len(curve) / n
    out = [curve[int(i * step)] for i in range(n)]
    out[-1] = curve[-1]
    return out


def _latest_report(kind: str) -> str:
    d = paths().reports / kind
    files = sorted(d.glob("*.md")) if d.exists() else []
    if not files:
        return ""
    txt = files[-1].read_text()
    blocks = txt.split("```")
    return blocks[-2].strip() if len(blocks) >= 3 else ""


def _gate_summary(bt_id: str | None) -> dict:
    if not bt_id:
        return {}
    p = paths().backtests / bt_id / "summary.json"
    if not p.exists():
        return {}
    try:
        s = json.loads(p.read_text())
    except json.JSONDecodeError:
        return {}
    return {"gates": {k: bool(v.get("pass")) for k, v in (s.get("gates") or {}).items()},
            "gate_detail": {k: str(v.get("detail", ""))[:240] for k, v in (s.get("gates") or {}).items()},
            "skeptic": {k: bool(v.get("pass")) for k, v in (s.get("skeptic") or {}).items()},
            "failed_at": s.get("failed_at"), "passed": bool(s.get("passed")),
            "oos_trades": s.get("oos_trades"), "oos_mean_r": _num(s.get("oos_mean_r")),
            "oos_total_r": _num(s.get("oos_total_r"), 2), "dd95": _num(s.get("mc_dd95_pct")),
            "dsr": _num((s.get("dsr") or {}).get("dsr"))}


def _macro_section(cfg: dict) -> dict | None:
    try:
        from .macro import dashboard_section
        return dashboard_section(cfg)
    except Exception:  # noqa: BLE001
        return None


def _lab_section(cfg: dict, marks: dict) -> dict | None:
    """The experimental account (strategies that broke even out of sample but failed a gate)."""
    lc = cfg.get("lab") or {}
    if not lc.get("enabled"):
        return None
    from .paper import PaperAccount
    s = PaperAccount(cfg, name="lab", quiet=True).s
    eq = s["equity"]
    pos = []
    for p in s["positions"]:
        m = marks.get(p["symbol"])
        unreal = (p["side"] * (m - p["entry_px"]) * p["size"] - p["fees"] - p["slippage"] - p["funding"]) if m else None
        pos.append({"id": p["trade_id"], "strategy": p["strategy"], "market": p["symbol"],
                    "side": "LONG" if p["side"] > 0 else "SHORT", "entry": p["entry_px"], "stop": p["stop"],
                    "target": p["target"], "mark": m, "unreal": _num(unreal, 2),
                    "r_now": _num(unreal / p["risk_usd"]) if unreal is not None and p["risk_usd"] else None})
    closed = [t for t in s["trades"] if t.get("r_multiple") not in (None, "")]
    trades = [{"id": t["trade_id"], "strategy": t["strategy"], "market": t["market"], "side": t["side"],
               "entry_time": t["entry_time"], "exit_time": t["exit_time"], "r": _num(t["r_multiple"], 3),
               "pnl": _num(t["pnl"], 2), "reason": t.get("exit_reason", "")} for t in closed[-100:]]
    rs = [float(t["r_multiple"]) for t in closed]
    strats = [{"id": sid, "name": getattr(BY_ID.get(sid), "name", sid), "oos_r": _num(r["oos_mean_r"], 3),
               "failed_at": r["failed_at"], "backtest_id": r["backtest_id"]}
              for sid, r in sorted(book.lab_strategies(cfg).items())]
    return {"capital": lc.get("capital"), "equity": _num(eq, 2), "day_pnl": _num(eq - s["day_start_equity"], 2),
            "drawdown": _num(1 - eq / s["equity_high"]) if s["equity_high"] else 0, "halted": s["halted"],
            "positions": pos, "orders": len(s["orders"]), "trades": trades, "strategies": strats,
            "n_closed": len(rs), "sum_r": _num(sum(rs), 2) if rs else None,
            "avg_r": _num(sum(rs) / len(rs), 3) if rs else None,
            "win_rate": _num(sum(r > 0 for r in rs) / len(rs)) if rs else None,
            "equity_curve": _downsample(s.get("equity_curve", []), 400)}


def build(cfg: dict, acct, frames: dict, ctx: dict, health: dict, run_info: dict) -> dict:
    now = now_utc()
    tz = local_tz(cfg)
    s = acct.s
    a = cfg["account"]
    # ---------------- account
    open_risk = sum(p["risk_usd"] for p in s["positions"])
    eq = s["equity"]
    acc = {"capital": a["paper_capital"], "equity": _num(eq, 2), "equity_high": _num(s["equity_high"], 2),
           "day_start": _num(s["day_start_equity"], 2), "day_pnl": _num(eq - s["day_start_equity"], 2),
           "drawdown": _num(1 - eq / s["equity_high"]) if s["equity_high"] else 0,
           "open_risk_pct": _num(open_risk / eq) if eq else 0, "entries_today": s["entries_today"],
           "halted": s["halted"], "halt_reason": s.get("halt_reason", ""), "day_blocked": s["day_blocked"],
           "limits": {"risk_per_trade": a["risk_per_trade"], "daily_loss": a["daily_loss_limit"],
                      "kill_switch": a["kill_switch_drawdown"], "max_open_risk": a["max_open_risk"],
                      "max_trades_per_day": a["max_trades_per_day"], "leverage": a["max_leverage"]}}
    curve = _downsample(s.get("equity_curve", []))
    hi, eq_curve = -1e18, []
    for t, v in curve:
        hi = max(hi, v)
        eq_curve.append([t, v, round(hi, 2)])
    # ---------------- positions, orders, trades
    marks = {sym: float(df["close"].dropna().iloc[-1]) for sym, df in frames.items() if len(df)}
    positions = []
    for p in s["positions"]:
        m = marks.get(p["symbol"])
        unreal = (p["side"] * (m - p["entry_px"]) * p["size"] - p["fees"] - p["slippage"] - p["funding"]) if m else None
        positions.append({"id": p["trade_id"], "strategy": p["strategy"], "market": p["symbol"],
                          "side": "LONG" if p["side"] > 0 else "SHORT", "entry": p["entry_px"], "stop": p["stop"],
                          "target": p["target"], "size": p["size"], "mark": m, "unreal": _num(unreal, 2),
                          "r_now": _num(unreal / p["risk_usd"]) if unreal is not None and p["risk_usd"] else None,
                          "since": p["entry_bar"]})
    orders = [{"id": o["order_id"], "strategy": o["strategy"], "market": o["symbol"],
               "side": "LONG" if o["side"] > 0 else "SHORT", "kind": o["kind"], "price": o["price"],
               "stop": o["stop"], "target": o["target"], "size": o["size"], "live_from": o["active_from"],
               "expires": o["expires"], "score": o["score"]} for o in s["orders"]]
    closed = [t for t in s["trades"] if t.get("r_multiple") not in (None, "")]
    trades = [{"id": t["trade_id"], "strategy": t["strategy"], "market": t["market"], "side": t["side"],
               "entry_time": t["entry_time"], "exit_time": t["exit_time"], "entry": t["entry_price"],
               "exit": t["exit_price"], "r": _num(t["r_multiple"], 3), "pnl": _num(t["pnl"], 2),
               "reason": t.get("exit_reason", ""), "score": t.get("setup_score"),
               "p": _num(t.get("predicted_p")), "expected_r": _num(t.get("backtest_expected_r"), 3)}
              for t in closed[-100:]]
    ct = calibration.closed_trades(acct)
    stats = {"n_closed": len(closed)}
    if len(ct):
        stats.update(win_rate=_num(ct["win"].mean()), sum_r=_num(ct["r_multiple"].sum(), 2),
                     avg_r=_num(ct["r_multiple"].mean(), 3),
                     pred_p=_num(ct["predicted_p"].mean()), pred_ev=_num(ct["predicted_ev_r"].mean(), 3),
                     brier=_num(((ct["predicted_p"] - ct["win"]) ** 2).mean()),
                     costs_r=_num(((ct["fees"] + ct["slippage"] + ct["funding"].clip(lower=0)) /
                                   ct["risk_usd"].replace(0, np.nan)).sum(), 2))
        for key in ("4h", "24h"):
            v = pd.to_numeric(pd.Series([t.get(f"moved_our_way_{key}") for t in closed]), errors="coerce").dropna()
            stats[f"closing_{key}"] = _num(v.mean()) if len(v) else None
    buckets = [{k: (_num(v) if isinstance(v, float) else v) for k, v in b.items()}
               for b in calibration.bucket_table(ct, cfg)]
    # ---------------- markets
    markets = []
    for sym, df in frames.items():
        if df.empty:
            continue
        r = df.iloc[-1]
        c = df["close"].dropna()
        bw = 4 * df["close"].rolling(20).std() / df["close"].rolling(20).mean()
        bw_pct = float((bw.iloc[-720:] < bw.iloc[-1]).mean()) if bw.notna().sum() > 100 else None
        markets.append({"symbol": sym, "price": _num(c.iloc[-1], 6), "bar": df.index[-1].isoformat(),
                        "chg24": _num(c.iloc[-1] / c.iloc[-25] - 1) if len(c) > 25 else None,
                        "chg7d": _num(c.iloc[-1] / c.iloc[-169] - 1) if len(c) > 169 else None,
                        "regime": str(r.get("regime", "unknown")), "dir": int(r.get("trend_dir", 0) or 0),
                        "regime_days": int(r.get("regime_days", 0) or 0), "funding_z": _num(r.get("funding_z"), 2),
                        "funding_1h": _num(r.get("funding_level"), 8), "oi_chg24": _num(r.get("oi_chg24")),
                        "vol_ratio": _num(r.get("vol_ratio"), 2), "range_ratio": _num(r.get("range_ratio_1h"), 2),
                        "bw_pct": _num(bw_pct), "spark": [_num(x, 6) for x in c.iloc[-168:].tolist()]})
    # ---------------- strategies and research
    st = book.strategies_state()
    strategies = []
    for strat in LIBRARY:
        rec = st.get(strat.id, {"status": "research"})
        g = _gate_summary(rec.get("backtest_id"))
        e = rec.get("ev_stats") or {}
        mine = [float(t["r_multiple"]) for t in closed if t["strategy"] == strat.id]
        hist = rec.get("history", [])
        strategies.append({"id": strat.id, "name": strat.name, "family": strat.family,
                           "status": rec.get("status", "research"), "regimes": list(strat.regimes),
                           "style": strat.style, "needs": list(strat.needs), "who_pays": strat.who_pays,
                           "backtest_id": rec.get("backtest_id"), **g,
                           "ev_mean_r": _num(e.get("mean_net_r"), 3), "trades_per_month": _num(e.get("trades_per_month"), 1),
                           "paper_n": len(mine), "paper_avg_r": _num(np.mean(mine), 3) if mine else None,
                           "last_change": hist[-1] if hist else None})
    night = read_json(paths().state / "night.json", {})
    reg_p = paths().backtests / "registry.csv"
    distinct = 0
    if reg_p.exists():
        try:
            distinct = int(pd.read_csv(reg_p)["variant"].nunique())
        except Exception:  # noqa: BLE001
            distinct = 0
    from .gates import variants_used_today
    research = {"night": {k: night.get(k) for k in ("date", "tested", "survived", "killed", "top_reason",
                                                      "deferred", "runs", "note")},
                "variants_today": variants_used_today(cfg), "budget": cfg["research"]["daily_variant_budget"],
                "distinct_variants": distinct}
    # ---------------- events, approvals, alerts, reports
    evs = ev_mod.load_events()
    upcoming = [{"name": e.name, "utc": e.when.isoformat(), "local": e.when.astimezone(tz).strftime("%a %b %d, %I:%M %p %Z"),
                 "hours": _num((e.when - now) / timedelta(hours=1), 1)} for e in evs if e.when >= now - timedelta(hours=1)][:6]
    estate = ev_mod.status_at(now, cfg, evs)
    estate = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in estate.items()}
    approvals = [{k: x.get(k) for k in ("id", "kind", "subject", "change", "impact", "created")}
                 for x in book.approvals() if x["status"] == "pending"]
    alerts = []
    for f in sorted(paths().logs.glob("events-*.csv"))[-2:]:
        try:
            e = pd.read_csv(f)
            e = e[e["kind"].isin(["alert", "error", "approval_requested", "approval_approved", "approval_rejected",
                                  "status", "telegram_paired"])]
            alerts += e[["time_utc", "kind", "strategy", "detail"]].fillna("").astype(str).to_dict("records")
        except Exception:  # noqa: BLE001
            pass
    bf = read_json(paths().state / "backfill.json", {})
    sched = read_json(paths().state / "scheduler.json", {})
    cc = cfg["costs"]
    vv = cc["venues"][cc["venue"]]
    costs_info = {"venue": cc["venue"], "taker": vv["taker"], "maker": vv["maker"], "source": vv.get("source", ""),
                  "limit_through": cc.get("limit_through", 0.0), "slippage_market": cc["slippage_market"],
                  "slippage_stop": cc["slippage_stop"]}
    ready = calibration.readiness(acct, cfg, now)
    pool = [c["symbol"] for c in list(cfg["universe"]) + list(cfg.get("research_coins", []))]
    from .notify import telegram_status
    tg = telegram_status()
    out = {
        "lab": cfg.get("lab_name", "EV Desk"), "mode": "PAPER", "tz": cfg["timezone"],
        "generated_utc": now.isoformat(timespec="seconds"), "generated_local": fmt_both(now, cfg),
        "run": {**run_info, "health_ok": health.get("ok", False), "problems": health.get("problems", []),
                "notes": health.get("notes", []), "first_run": sched.get("first_run"),
                "last_tasks": sched.get("last", {}),
                "schedule": cfg["schedule"]},
        "data": {"backfill_complete": bool(bf.get("complete")), "binance_ok": bf.get("binance_ok"),
                 "binance_probe": bf.get("binance_probe"),
                 "latest_bar": {m["symbol"]: m["bar"] for m in markets},
                 "telegram": "paired" if tg == "configured and paired" else
                 ("token set, waiting for pairing" if tg.startswith("token set") else "not configured")},
        "account": acc, "equity_curve": eq_curve, "positions": positions, "orders": orders, "trades": trades,
        "stats": stats, "calibration": buckets, "markets": markets, "strategies": strategies,
        "research": research, "events": upcoming, "event_state": estate, "approvals": approvals,
        "alerts": alerts[-30:][::-1], "brief": _latest_report("morning"), "eod": _latest_report("eod"),
        "tickets": _latest_report("tickets"),
        "costs": costs_info, "readiness": ready, "research_pool": pool,
        "lab_account": _lab_section(cfg, marks),
        "macro_account": _macro_section(cfg),
    }
    write_json(paths().root / "docs" / "data.json", out)
    return out
