"""Entry point. GitHub Actions calls `python -m desk run` every hour; the 24-hour rhythm
(section 9) is decided here from Kevin's local clock, so a late or skipped run catches up."""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from . import book, calibration, monitor, notify, reports, research, scan
from . import events as ev_mod
from .core import (ensure_dirs, load_config, local_tz, log_event, log_exception, log_line, now_utc, paths, read_json,
                   write_json)
from .data import coinbase as cb
from .data.pipeline import backfill, live_refresh
from .data.store import live_dir, read_partitioned
from .features import add_features
from .data.store import live_frame
from .paper import PaperAccount
from .strategies.library import BY_ID, LIBRARY

TASK_ORDER = ["rank", "morning_brief", "scan", "afternoon_drift", "eod", "weekly", "monthly", "research"]


# ---------------------------------------------------------------- helpers

def coinbase_px_fn(cfg):
    prod = {c["symbol"]: c.get("coinbase") for c in cfg["universe"]}
    return lambda sym: cb.ticker(prod[sym])


def latest_ctx(cfg) -> dict:
    out = {}
    for c in cfg["universe"]:
        d = read_partitioned(live_dir(c["symbol"], "ctx"))
        if not d.empty:
            out[c["symbol"]] = d.iloc[-1].to_dict()
    return out


def live_frames(cfg) -> dict:
    fr = {}
    for c in cfg["universe"]:
        df = live_frame(c["symbol"])
        if not df.empty:
            fr[c["symbol"]] = add_features(df, cfg)
    return fr


RUN_NOW_BUDGET: dict = {}


def run_now_tasks() -> list[str]:
    """A push to .github/run-now that says e.g. "task: research" forces that task once."""
    import hashlib
    import re
    f = paths().root / ".github" / "run-now"
    txt = f.read_text() if f.exists() else ""
    asked = [t for t in re.findall(r"task[:=]\s*([a-z_]+)", txt) if t in TASK_ORDER]
    if not asked:
        return []
    b = re.search(r"budget[:=]\s*(\d+)", txt)
    if b:  # one-off: every variant still counts toward the deflated-Sharpe trial total
        RUN_NOW_BUDGET["value"] = min(int(b.group(1)), 150)
    key = hashlib.sha1(txt.encode()).hexdigest()[:12]
    p = paths().state / "run_now.json"
    if read_json(p, {}).get("done") == key:
        return []
    write_json(p, {"done": key, "tasks": asked, "at": now_utc().isoformat(timespec="seconds")})
    return asked


def due_tasks(cfg: dict, sched: dict, now: datetime) -> list[str]:
    tz = local_tz(cfg)
    loc = now.astimezone(tz)
    sc = cfg["schedule"]

    def at(hhmm: str, day=None) -> datetime:
        h, m = (int(x) for x in hhmm.split(":"))
        d = day or loc.date()
        return datetime(d.year, d.month, d.day, h, m, tzinfo=tz)

    times = {"rank": [at(sc["rank"])], "morning_brief": [at(sc["morning_brief"])],
             "scan": [at(x) for x in sc["scans"]], "afternoon_drift": [at(sc["afternoon_drift"])],
             "eod": [at(sc["eod"])], "research": [at(sc["research"])]}
    if loc.weekday() == sc["weekly"]["weekday"]:
        times["weekly"] = [at(sc["weekly"]["time"])]
    if loc.day == sc["monthly"]["day"]:
        times["monthly"] = [at(sc["monthly"]["time"])]
    due = []
    for task in TASK_ORDER:
        last = sched["last"].get(task)
        last = pd.Timestamp(last).to_pydatetime() if last else None
        for t in times.get(task, []):
            if t <= loc and (last is None or last < t):
                due.append(task)
                break
    return due


def lesson_for(closed_today: list[dict]) -> str:
    if not closed_today:
        return "No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)"
    fast = [t for t in closed_today if t.get("exit_reason", "").startswith("stop")
            and pd.Timestamp(t["exit_time"]) - pd.Timestamp(t["entry_time"]) <= pd.Timedelta(hours=1)]
    if fast:
        return (f"Rule check: {len(fast)} stop(s) hit inside the first bar ({', '.join(t['trade_id'] for t in fast)}). "
                "Compare stop distance with the backtest's median before changing anything. (auto)")
    below = [t for t in closed_today if float(t["r_multiple"]) < float(t.get("backtest_expected_r") or 0)]
    if len(below) == len(closed_today):
        return "Every trade today finished below its backtest expectation. One day is noise; verdicts wait for 30 trades. (auto)"
    return "Results inside the backtest's range. No rule change; one change at a time, named in the log. (auto)"


def append_learning(section: str, text: str) -> None:
    p = paths().root / "learning.md"
    with open(p, "a") as f:
        f.write(f"\n### {section}\n\n{text}\n")


def apply_decisions(cfg, acct: PaperAccount) -> list[str]:
    msgs = []
    pairs = []
    for txt in notify.poll_replies():
        r = book.parse_reply(txt)
        if r:
            pairs.append((r[0], r[1], "telegram"))
        elif txt.strip().lower() in ("status", "/status"):
            s = acct.s
            notify.send("alerts", f"STATUS {now_utc():%Y-%m-%d %H:%M} UTC\nequity {s['equity']:,.2f} high {s['equity_high']:,.2f}\n"
                                  f"positions {len(s['positions'])} orders {len(s['orders'])} halted {s['halted']}\n"
                                  f"deployed {', '.join(book.deployed()) or 'none'}")
    pairs += [(y, a, "approvals.yaml") for y, a in book.manual_decisions()]
    for sid in book.manual_pauses():
        if book.get(sid).get("status") in ("paper", "challenger", "survivor", "approval_pending"):
            book.set_status(sid, "paused", note="paused via approvals.yaml")
            msgs.append(f"{sid} paused (approvals.yaml)")
    for yes, aid, via in pairs:
        item = book.decide(aid, yes, via)
        if not item:
            continue
        k, sid = item["kind"], item["subject"]
        if k == "promote":
            if yes:
                book.set_status(sid, "paper", approved_on=now_utc().isoformat(), note=f"approved {aid} via {via}")
            else:
                book.set_status(sid, "paused", note=f"rejected {aid} via {via}")
        elif k == "reset_halt" and yes:
            acct.s.update(halted=False, halt_reason="", equity_high=acct.s["equity"])
            log_event("halt_reset", f"approved {aid} via {via}")
        elif k == "swap" and yes:
            fam = BY_ID[sid].family
            for cid, rec in book.deployed().items():
                if BY_ID.get(cid) and BY_ID[cid].family == fam:
                    book.set_status(cid, "paused", note=f"replaced by challenger {sid} ({aid})")
            book.set_status(sid, "paper", approved_on=now_utc().isoformat(), note=f"swap approved {aid}")
        msgs.append(f"{aid} {'approved' if yes else 'rejected'}: {item['change']}")
    return msgs


# ---------------------------------------------------------------- tasks

def task_morning(cfg, acct, frames, now):
    night = read_json(paths().state / "night.json", {})
    sched = read_json(paths().state / "scheduler.json", {"last": {}})
    since = sched["last"].get("morning_brief")
    tk = read_json(paths().state / "tickets.json", [])
    recent = [t for t in tk if since is None or pd.Timestamp(t["placed"]) > pd.Timestamp(since)]
    regimes = {s: f"{df['regime'].iloc[-1]}" + ({1: "↑", -1: "↓"}.get(int(df['trend_dir'].iloc[-1] or 0), ""))
               for s, df in frames.items()}
    pend = [a for a in book.approvals() if a["status"] == "pending"]
    decision = f"{pend[0]['id']}: {pend[0]['change']}? Reply 'yes {pend[0]['id']}'" if pend else ""
    s = acct.s
    open_risk = sum(p["risk_usd"] for p in s["positions"])
    acct_line = (f"Paper equity {s['equity']:,.2f} (high {s['equity_high']:,.2f}), open risk {open_risk / s['equity']:.1%}"
                 + (f", HALTED: {s['halt_reason']}" if s["halted"] else ""))
    up = ev_mod.upcoming(now, 48)
    ev_line = ("Events next 48h: " + "; ".join(f"{e.name} {e.when.astimezone(local_tz(cfg)):%a %I:%M %p}" for e in up)) if up else ""
    text = reports.morning(cfg, now, regimes, night, recent[: cfg["account"]["max_setups_per_brief"]],
                           acct.watchlist, s["positions"], decision, acct_line, ev_line)
    notify.send("morning", text)


def task_eod(cfg, acct, now):
    loc_day = now.astimezone(local_tz(cfg)).date()
    closed = [t for t in acct.s["trades"] if t.get("exit_time") and
              pd.Timestamp(t["exit_time"]).tz_convert(local_tz(cfg)).date() == loc_day]
    ev = paths().logs / f"events-{now:%Y-%m}.csv"
    alerts = []
    if ev.exists():
        e = pd.read_csv(ev)
        e = e[(e["kind"] == "alert") & (pd.to_datetime(e["time_utc"], utc=True).dt.tz_convert(local_tz(cfg)).dt.date == loc_day)]
        alerts = e["detail"].astype(str).tolist()
    lesson = lesson_for(closed)
    btc = "unknown"
    q = research.queue(cfg, btc)
    plan = (", ".join(f"{s.id} {s.name}" for s in q[:4]) + f" (budget {cfg['research']['daily_variant_budget']} variants)") if q \
        else "no queued ideas: add new ideas to ideas.md and code them"
    text = reports.eod(cfg, now, acct, closed, alerts, lesson, plan)
    notify.send("eod", text)
    if closed:
        best = max(closed, key=lambda t: float(t["r_multiple"]))
        worst = min(closed, key=lambda t: float(t["r_multiple"]))
        exp = sum(float(t.get("backtest_expected_r") or 0) for t in closed)
        got = sum(float(t["r_multiple"]) for t in closed)
        review = (f"- Best: {best['trade_id']} {float(best['r_multiple']):+.2f}R; worst: {worst['trade_id']} "
                  f"{float(worst['r_multiple']):+.2f}R\n- Paper {got:+.2f}R vs expected {exp:+.2f}R\n- Lesson: {lesson}")
    else:
        review = f"- No closed paper trades.\n- Lesson: {lesson}"
    append_learning(f"Daily review {loc_day}", review)


def task_afternoon(cfg, acct, now):
    s = monitor.slippage_vs_assumed(acct, cfg)
    flags = []
    if s.get("n"):
        if s["slippage_bps"] > 2 * s["assumed_slip_bps_market"]:
            flags.append(f"paper slippage {s['slippage_bps']:.1f}bps vs assumed {s['assumed_slip_bps_market']:.1f}bps")
        closed = calibration.closed_trades(acct)
        for sid, g in closed.groupby("strategy"):
            exp = pd.to_numeric(g["backtest_expected_r"], errors="coerce").mean()
            if len(g) >= 10 and g["r_multiple"].mean() < exp - 2 * g["r_multiple"].std() / np.sqrt(len(g)):
                flags.append(f"{sid}: paper {g['r_multiple'].mean():+.2f}R/trade vs backtest {exp:+.2f}R ({len(g)} trades)")
    text = (f"AFTERNOON DRIFT CHECK {now.astimezone(local_tz(cfg)):%a %b %d}\n"
            f"Paper fills: {s.get('n', 0)} trades, slippage {s.get('slippage_bps', 0):.1f}bps, fees {s.get('fees_bps', 0):.1f}bps "
            f"(assumed {cfg['costs']['venue']}: taker {1e4 * cfg['costs']['venues'][cfg['costs']['venue']]['taker']:.1f}bps, "
            f"maker {1e4 * cfg['costs']['venues'][cfg['costs']['venue']]['maker']:.1f}bps)\n"
            + ("Flags: " + "; ".join(flags) if flags else "No drift flagged."))
    notify.save_report("afternoon", text)
    if flags:
        notify.send("alerts", text)


def task_weekly(cfg, acct, now):
    w = calibration.weekly_numbers(acct, cfg, now)
    actions = calibration.apply_overconfidence_rule(w["buckets"], cfg)
    actions += calibration.edge_decay(acct, cfg, now - timedelta(days=7))
    shadow = {sid: PaperAccount(cfg, name=f"shadow_{sid}", quiet=True).s["trades"] for sid in book.challengers()}
    actions += research.review_challengers(cfg, acct.s["trades"], shadow)
    st = book.strategies_state()
    board = []
    closed = calibration.closed_trades(acct)
    for sid, rec in sorted(st.items()):
        g = closed[closed["strategy"] == sid] if not closed.empty else closed
        bt = (rec.get("ev_stats") or {}).get("mean_net_r")
        moved = [h for h in rec.get("history", []) if pd.Timestamp(h["time"]) >= pd.Timestamp(now - timedelta(days=7))]
        paper_txt = f"{g['r_multiple'].mean():+.2f}R/trade" if len(g) else "no trades"
        bt_txt = f"{bt:+.2f}R/trade" if bt is not None else "-"
        board.append(f"{sid} {rec.get('status')}: paper {paper_txt} ({len(g)} trades) vs backtest {bt_txt}"
                     + (f" | this week: {'; '.join(h['from'] + '→' + h['to'] for h in moved)}" if moved else ""))
    pend = [a for a in book.approvals() if a["status"] == "pending"]
    decision = f"{pend[0]['id']}: {pend[0]['change']}? Reply 'yes {pend[0]['id']}'" if pend else ""
    text = reports.weekly(cfg, w, board, actions, decision)
    notify.send("weekly", text)
    append_learning(f"Weekly review {now:%Y-%m-%d}", "```\n" + text + "\n```")


def selftest(cfg) -> str:
    from .data import binance_archive as bn, hyperliquid as hl
    lines = [f"SELF-TEST {now_utc():%Y-%m-%d %H:%M} UTC"]
    for name, fn in [("Hyperliquid meta", lambda: f"{len(hl.meta_and_ctx()[0])} perps listed"),
                     ("Hyperliquid candles", lambda: f"{len(hl.candles('BTC', now_utc() - timedelta(hours=30)))} BTC bars"),
                     ("Hyperliquid funding", lambda: f"{len(hl.funding_history('BTC', now_utc() - timedelta(hours=30)))} rows"),
                     ("Coinbase ticker", lambda: f"BTC-USD {cb.ticker('BTC-USD')}"),
                     ("Binance archive", lambda: str(bn.probe()))]:
        try:
            lines.append(f"ok   {name}: {fn()}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"FAIL {name}: {e!r}")
    import os
    lines.append("Telegram: " + notify.telegram_status())
    return "\n".join(lines)


# ---------------------------------------------------------------- the hourly run

def run(cfg: dict, force: list[str] | None = None) -> None:
    t0 = time.time()
    ensure_dirs()
    now = now_utc()
    log_line(f"run start (MODE: PAPER) force={force}")
    sched_path = paths().state / "scheduler.json"
    sched = read_json(sched_path, None)
    first_run = sched is None
    if first_run:
        sched = {"last": {k: now.isoformat() for k in TASK_ORDER if k not in ("research", "scan")},
                 "first_run": now.isoformat()}
        notify.send("alerts", "EV Desk is live in PAPER mode. First run: downloading history, then the first scan "
                              "and research night. No paper trades until a strategy passes all 7 gates"
                              + (" (it then starts paper trading on its own, per your standing yes).\n"
                                 if (cfg.get("approvals") or {}).get("auto_promote_to_paper") else " and you approve it.\n")
                              + selftest(cfg))
    acct = PaperAccount(cfg)
    alerts: list[str] = []
    # 0. Telegram pairing (once): the first message to the newly paired chat says so
    try:
        if notify.pair_if_needed():
            notify.send("alerts", "Paired: this chat now gets the EV Desk brief, tickets, reports and alerts. "
                                  "Reply 'yes A-0001' to approve requests, or 'status' any time.\n" + selftest(cfg))
    except Exception as e:  # noqa: BLE001
        alerts.append("telegram pairing: " + log_exception("pairing", e))
    # 1. Kevin's decisions
    try:
        for m in apply_decisions(cfg, acct):
            alerts.append(m)
    except Exception as e:  # noqa: BLE001
        alerts.append("approvals: " + log_exception("approvals", e))
    # 2. history backfill (Night 2) until complete
    bf = read_json(paths().state / "backfill.json", {})
    from .data.pipeline import needs_backfill
    if needs_backfill(cfg) or "backfill" in (force or []):
        try:
            res = backfill(cfg, budget_s=1200)
            if res["complete"] and not bf.get("complete"):
                rep = "\n".join(f"{r['symbol']} {r['source']}: {r.get('range', '')} rows {r['rows_out']}, gaps {r.get('missing_bars', 0)}, "
                                f"bad prints {r.get('bad_prints_dropped', 0)}" for r in res["reports"])
                notify.send("alerts", f"History download complete (Binance archive reachable: {res['binance_ok']}).\n{rep}\n"
                                      "Sources: data/sources.md. Integrity: data/integrity.md.")
        except Exception as e:  # noqa: BLE001
            alerts.append("backfill: " + log_exception("backfill", e))
    else:
        try:  # open-interest history keeps filling in a few minutes an hour (for S06)
            from .data.pipeline import oi_progress
            oi_progress(cfg, budget_s=600)
        except Exception as e:  # noqa: BLE001
            log_exception("oi_progress", e)
    # 3. live data
    fails = read_json(paths().state / "data_failures.json", {})
    try:
        refresh = live_refresh(cfg)
    except Exception as e:  # noqa: BLE001
        refresh = {"ok": [], "failed": {"all": log_exception("live_refresh", e)}}
    for c in cfg["universe"]:
        s = c["symbol"]
        fails[s] = 0 if s in refresh.get("ok", []) else fails.get(s, 0) + 1
    write_json(paths().state / "data_failures.json", fails)
    frames = live_frames(cfg)
    ctx = latest_ctx(cfg)
    meta = read_json(paths().state / "meta.json", {})
    events = ev_mod.load_events()
    cbpx = coinbase_px_fn(cfg)
    # 4. paper account: resting orders, stops, targets, funding, limits
    acct.process(frames, events)
    acct.closing_check(frames)
    acct.event_gap_guard(frames, events, now)
    lab = None
    if (cfg.get("lab") or {}).get("enabled"):
        try:  # experimental account: positions, stops and limits managed every hour like the main one
            lab = PaperAccount(cfg, name="lab")
            lab.process(frames, events)
            lab.closing_check(frames)
            lab.event_gap_guard(frames, events, now)
        except Exception as e:  # noqa: BLE001
            alerts.append("lab: " + log_exception("lab", e))
            lab = None
    for sym, n in fails.items():
        if n >= 2:  # second failure: close that paper position and alert. Never loop.
            for p in [p for p in acct.s["positions"] if p["symbol"] == sym]:
                df = frames.get(sym)
                px = float(df["close"].dropna().iloc[-1]) if df is not None and len(df) else p["entry_px"]
                acct._close(p, pd.Timestamp(now).floor("1h"), px, px * acct._costs(p["symbol"]).slip_stop, "data_failure")
                tr = acct._trade(p["trade_id"])
                tr["notes"] = (tr.get("notes") or "") + " exit price = last known close (ESTIMATE: data feed failed twice)"
                acct._alert(f"Data problem: {sym} feed failed twice. Closed paper {p['trade_id']} at the last known "
                            f"close {px} (labelled estimate).")
    # 5. health and drift
    h = monitor.health(acct, frames, refresh, cfg)
    alerts += monitor.drift_alarms(acct, cfg)
    if not h["ok"]:
        alerts.append("Health check failed, no new entries this hour: " + " | ".join(h["problems"]))
    else:
        try:
            acct.consider(frames, book.deployed(), BY_ID, meta, ctx, events, cbpx)
        except Exception as e:  # noqa: BLE001
            alerts.append("signals: " + log_exception("consider", e))
        if lab is not None:
            try:
                lab.consider(frames, book.lab_strategies(cfg), BY_ID, meta, ctx, events, cbpx)
            except Exception as e:  # noqa: BLE001
                alerts.append("lab signals: " + log_exception("lab_consider", e))
        for sid, rec in book.challengers().items():  # shadow paper for challengers
            sh = PaperAccount(cfg, name=f"shadow_{sid}", quiet=True)
            sh.process(frames, events)
            sh.consider(frames, {sid: rec}, BY_ID, meta, ctx, events, cbpx)
            sh.save()
    acct.save()
    if lab is not None:
        lab.save()
        alerts += ["[LAB] " + x for x in lab.alerts]
    # tickets go out the moment an order is placed
    tk = read_json(paths().state / "tickets.json", [])
    for item in acct.tickets + (lab.tickets if lab is not None else []):
        notify.send("tickets", reports.ticket(item))
        tk.append({**json.loads(json.dumps(item, default=str)), "placed": now.isoformat()})
    write_json(paths().state / "tickets.json", tk[-50:])
    # 6. the 24-hour rhythm
    force = list(force or []) + run_now_tasks()
    if RUN_NOW_BUDGET.get("value"):
        cfg = {**cfg, "research": {**cfg["research"], "daily_variant_budget": RUN_NOW_BUDGET.pop("value")}}
        log_line(f"variant budget for this run: {cfg['research']['daily_variant_budget']} (run-now request)")
    due = due_tasks(cfg, sched, now) + [t for t in force if t in TASK_ORDER]
    big = [s for s, df in frames.items() if len(df) and float(df["range_ratio_1h"].iloc[-1] or 0) >= cfg["schedule"]["big_move_multiple"]]
    last_scan = sched["last"].get("scan")
    if big and "scan" not in due and (not last_scan or now - pd.Timestamp(last_scan).to_pydatetime() > timedelta(hours=3)):
        due.append("scan")
    for task in [t for t in TASK_ORDER if t in due]:
        try:
            if task == "rank":
                regimes = {s: str(df["regime"].iloc[-1]) for s, df in frames.items()}
                research.rank(cfg, regimes)
                for x in book.unsent_auto_promotions():
                    notify.send("alerts", f"NOW PAPER TRADING {x['strategy']}\n{x['text']}")
                for a in book.approvals():
                    if a["status"] == "pending" and not a.get("sent"):
                        notify.send("alerts", f"APPROVAL {a['id']}\n{a['change']}\nImpact: {a['impact']}\n"
                                              f"Reply 'yes {a['id']}' or 'no {a['id']}'.")
                        a["sent"] = True
                        book.save_approvals([x if x["id"] != a["id"] else a for x in book.approvals()])
            elif task == "morning_brief":
                task_morning(cfg, acct, frames, now)
            elif task == "scan":
                res_frames = research.load_research_frames(cfg)[0] if read_json(paths().state / "backfill.json", {}).get("complete") else {}
                txt = scan.run(cfg, frames, res_frames, ctx, cbpx, "big move" if big else "scheduled")
                notify.save_report("scan", txt)
            elif task == "afternoon_drift":
                task_afternoon(cfg, acct, now)
            elif task == "eod":
                task_eod(cfg, acct, now)
            elif task == "weekly":
                task_weekly(cfg, acct, now)
            elif task == "monthly":
                msgs = research.monthly(cfg)
                notify.send("alerts", "MONTHLY: " + "; ".join(msgs or ["no champions on paper yet"]) +
                            "\nReminder: re-check bot/events.yaml against the BLS CPI and Fed FOMC pages.")
            elif task == "research":
                tally = research.night(cfg)
                log_line(f"research night: {tally}")
                if str(tally.get("note", "")).startswith("research data not ready"):
                    continue  # try again next hour instead of skipping a whole night
            sched["last"][task] = now.isoformat()
        except Exception as e:  # noqa: BLE001
            alerts.append(f"{task}: " + log_exception(task, e))
    # 6b. multi-market trend (ETFs): own paper account, daily closes, weekly rebalance
    try:
        from . import macro
        alerts += macro.hourly(cfg)
    except Exception as e:  # noqa: BLE001
        alerts.append("multi-market trend: " + log_exception("macro", e))
    # 7. instant alerts
    alerts = acct.alerts + alerts
    if alerts:
        notify.send("alerts", "ALERT (paper)\n" + "\n".join(f"- {a}" for a in alerts))
    acct.save()
    ev_mod.write_calendar_md(cfg, now)
    sched["last_run"] = now.isoformat()
    write_json(sched_path, sched)
    try:  # the public dashboard's data (docs/data.json); never holds secrets
        from . import dashboard
        dashboard.build(cfg, acct, frames, ctx, h, {"started_utc": now.isoformat(timespec="seconds"),
                                                    "duration_s": round(time.time() - t0), "tasks": due,
                                                    "alerts": len(alerts)})
    except Exception as e:  # noqa: BLE001
        log_exception("dashboard", e)
    log_line(f"run end in {time.time() - t0:.0f}s; tasks {due}; alerts {len(alerts)}")


def listen(cfg) -> None:
    """Between hourly runs (every minute): pair Telegram, answer 'status', apply yes/no replies and pauses.
    No market data, no orders: trading only happens in the hourly run."""
    try:
        if notify.pair_if_needed():
            notify.send("alerts", "Paired: this chat now gets the EV Desk brief, tickets, reports and alerts. "
                                  "Reply 'yes A-0001' to approve requests, or 'status' any time.\n" + selftest(cfg))
    except Exception as e:  # noqa: BLE001
        log_exception("pairing", e)
    if not notify._tg()[1]:
        return
    acct = PaperAccount(cfg)
    try:
        msgs = apply_decisions(cfg, acct)
    except Exception as e:  # noqa: BLE001
        msgs = ["approvals: " + log_exception("approvals", e)]
    if msgs:
        acct.save()
        notify.send("alerts", "\n".join(msgs))


def main(argv: list[str]) -> int:
    cfg = load_config()
    ensure_dirs()
    cmd = argv[1] if len(argv) > 1 else "run"
    if cmd == "run":
        force = [x for x in argv[2:] if x]
        run(cfg, force)
    elif cmd == "selftest":
        print(selftest(cfg))
    elif cmd == "listen":
        listen(cfg)
    elif cmd == "deep":  # permutation-test work between hourly runs; exit 3 = more work remains
        from .permutation import pending, step
        if not pending():
            return 0
        budget = float(argv[2]) if len(argv) > 2 else float(cfg["research"]["permutation"]["chunk_seconds"])
        return 3 if step(cfg, budget) else 0
    elif cmd == "backfill":
        print(json.dumps({k: v for k, v in backfill(cfg).items() if k != "reports"}, indent=2))
    elif cmd == "research":
        print(json.dumps(research.night(cfg), indent=2, default=str))
    else:
        print("usage: python -m desk [run [task...]|listen|selftest|backfill|research]")
        return 2
    return 0
