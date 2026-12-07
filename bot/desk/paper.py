"""The paper account (sections 8 and 14). Simulated only: no exchange keys, no wallets, no real orders.
State is saved atomically after every run, and trades.csv is rebuilt from that state, so a crash
and restart replays the same bars to the same result."""
from __future__ import annotations

import csv
import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from . import book, events as ev_mod
from .core import (UTC, log_event, log_line, now_utc, paths, read_json, utc_day, write_json)
from .engine import Costs, Signal, check_exit, try_fill
from .risk import open_risk_check, risk_fraction, round_price, size_order

TRADES_FIELDS = ["trade_id", "strategy", "mode", "market", "side", "entry_time", "entry_price", "size",
                 "stop", "target", "exit_time", "exit_price", "fees", "funding", "slippage", "pnl",
                 "r_multiple", "setup_score", "regime", "backtest_id", "backtest_expected_r", "notes"]
META_FIELDS = ["trade_id", "signal_time", "predicted_p", "predicted_ev_r", "risk_usd", "exit_reason",
               "entry_ref_price", "price_4h", "price_24h", "moved_our_way_4h", "moved_our_way_24h"]


def _iso(t) -> str:
    return pd.Timestamp(t).tz_convert(UTC).isoformat() if t is not None else ""


class PaperAccount:
    def __init__(self, cfg: dict, name: str = "main", quiet: bool = False):
        if name == "lab" and (cfg.get("lab") or {}).get("account"):
            cfg = {**cfg, "account": {**cfg["account"], **cfg["lab"]["account"]}}  # the lab's own limits
        self.cfg = cfg
        self.name = name
        self.quiet = quiet
        self.base_costs = Costs.from_cfg(cfg)
        self.slip_mult = {c["symbol"]: float(c.get("slip_mult", 1.0)) for c in cfg["universe"]}
        self.costs = self.base_costs  # kept for callers that don't know the coin
        self.lab = name == "lab"
        fname = "paper.json" if name == "main" else f"paper_{name}.json"
        self.path = paths().state / fname
        cap = (cfg.get("lab") or {}).get("capital", cfg["account"]["paper_capital"]) if self.lab else cfg["account"]["paper_capital"]
        self.s = read_json(self.path, {
            "mode": "PAPER", "cash_equity": cap, "equity": cap, "equity_high": cap,
            "day": None, "day_start_equity": cap, "entries_today": 0, "day_blocked": False,
            "halted": False, "halt_reason": "", "flatten_pending": "", "positions": [], "orders": [],
            "trades": [], "last_bar": {}, "seq": 0, "oseq": 0, "event_checks": {},
            "equity_curve": [], "created": now_utc().isoformat(timespec="seconds")})
        self.alerts: list[str] = []
        self.tickets: list[dict] = []
        self.watchlist: list[dict] = []

    # ---------------- persistence
    def save(self) -> None:
        write_json(self.path, self.s)
        if self.name == "main":
            self._write_csvs(paths().trades_csv, paths().state / "trade_meta.csv")
        else:
            self._write_csvs(paths().state / f"trades_{self.name}.csv", paths().state / f"trade_meta_{self.name}.csv")

    def _write_csvs(self, tpath, mpath) -> None:
        for path, fields in ((tpath, TRADES_FIELDS), (mpath, META_FIELDS)):
            tmp = path.with_suffix(".tmp")
            with open(tmp, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                w.writeheader()
                for t in self.s["trades"]:
                    w.writerow({k: ("" if t.get(k) is None else t.get(k)) for k in fields})
            tmp.replace(path)

    # ---------------- helpers
    def _alert(self, msg: str) -> None:
        self.alerts.append(msg)
        log_event("alert", msg)
        log_line(f"ALERT [{self.name}] {msg}")

    def _trade(self, tid: str) -> dict:
        return next(t for t in self.s["trades"] if t["trade_id"] == tid)

    def book(self) -> list[dict]:
        live = [{"symbol": p["symbol"], "side": p["side"], "risk_usd": p["risk_usd"]} for p in self.s["positions"]]
        live += [{"symbol": o["symbol"], "side": o["side"], "risk_usd": o["risk_usd"]} for o in self.s["orders"]]
        return live

    def _new_day(self, t: pd.Timestamp) -> None:
        d = utc_day(t.to_pydatetime())
        if self.s["day"] != d:
            self.s["day"] = d
            self.s["day_start_equity"] = self.s["equity"]
            self.s["entries_today"] = 0
            if self.s["day_blocked"]:
                log_event("day_unblocked", f"new UTC day {d}")
            self.s["day_blocked"] = False

    # ---------------- bar processing (resting stops/targets/limits execute even if the bot is late)
    def process(self, frames: dict[str, pd.DataFrame], events: list | None = None) -> None:
        events = ev_mod.load_events() if events is None else events
        times = set()
        for sym, df in frames.items():
            last = self.s["last_bar"].get(sym)
            new = df.index if last is None else df.index[df.index > pd.Timestamp(last)]
            if last is None:  # first run: start from the latest closed bar, no back-trading
                new = df.index[-1:]
            times.update(new)
        for t in sorted(times):
            self._new_day(t)
            for sym, df in frames.items():
                if t not in df.index:
                    continue
                row = df.loc[t]
                if any(not math.isfinite(float(row[k])) for k in ("open", "high", "low", "close")):
                    continue  # missing bar: wait for real data
                if self.s["flatten_pending"]:
                    self._flatten(sym, t, row)
                self._positions(sym, t, row)
                self._orders(sym, t, row, events)
                self.s["last_bar"][sym] = _iso(t)
            self._mark(frames, t)
        if self.s["flatten_pending"] and not self.s["positions"]:
            self.s["flatten_pending"] = ""

    def _flatten(self, sym, t, row) -> None:
        for p in [p for p in self.s["positions"] if p["symbol"] == sym]:
            px = float(row["open"])
            self._close(p, t, px, px * self._costs(p["symbol"]).slip_stop, self.s["flatten_pending"])

    def _positions(self, sym, t, row) -> None:
        o, h, l, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        fund = float(row.get("funding", 0.0) or 0.0) if self.base_costs.include_funding else 0.0
        for p in [p for p in self.s["positions"] if p["symbol"] == sym]:
            if pd.Timestamp(p["entry_bar"]) >= t:
                continue  # the fill bar was already checked when the order filled
            p["funding"] += p["side"] * fund * o * p["size"]
            p["bars_held"] += 1
            if not math.isfinite(p.get("stop", float("nan"))):
                self._alert(f"MISSING STOP on {p['trade_id']} {sym}: closing at the open")
                self._close(p, t, o, o * self._costs(p["symbol"]).slip_stop, "missing_stop")
                continue
            ex = check_exit(p["side"], p["stop"], p["target"], o, h, l, c, False, p["bars_held"],
                            p["max_hold"], self._costs(p["symbol"]))
            if ex:
                self._close(p, t, ex[0], ex[1], ex[2])

    def _orders(self, sym, t, row, events) -> None:
        o, h, l, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        for od in [x for x in self.s["orders"] if x["symbol"] == sym]:
            if t < pd.Timestamp(od["active_from"]):
                continue
            if self.s["halted"] or self.s["day_blocked"]:
                self._cancel(od, "risk block (kill switch or daily loss limit)")
                continue
            if ev_mod.bar_overlaps_blackout(t.to_pydatetime(), self.cfg, events):
                if t >= pd.Timestamp(od["expires"]):
                    self._cancel(od, "expired during event blackout")
                continue
            r = try_fill(od["side"], od["kind"], od["price"], od["stop"], o, h, l, self._costs(od["symbol"]))
            if r == "invalid":
                self._cancel(od, "invalid: bar opened beyond the stop")
            elif r is not None:
                self._open(od, t, r[0], r[1], row, maker=r[2])
            elif t >= pd.Timestamp(od["expires"]):
                self._cancel(od, "limit not filled before expiry")

    def _cancel(self, od: dict, why: str) -> None:
        self.s["orders"].remove(od)
        log_event("cancel", why, od["symbol"], od["strategy"], od["order_id"])

    def _costs(self, sym: str) -> Costs:
        """Same fees everywhere; thinner coins get the wider slippage their backtests used."""
        return self.base_costs.for_symbol(self.slip_mult.get(sym, 1.0))

    def _open(self, od: dict, t, px: float, slip_amt: float, row, maker: bool = False) -> None:
        self.s["orders"].remove(od)
        self.s["seq"] += 1
        tid = f"{'P' if self.name == 'main' else ('L' if self.lab else 'X')}-{t:%Y%m%d}-{self.s['seq']:04d}"
        size = od["size"]
        risk_usd = size * abs(px - od["stop"])
        p = {"trade_id": tid, "strategy": od["strategy"], "symbol": od["symbol"], "side": od["side"],
             "entry_bar": _iso(t), "entry_px": px, "size": size, "stop": od["stop"], "target": od["target"],
             "max_hold": od["max_hold"], "bars_held": 0,
             "fees": (self.base_costs.fee_maker if maker else self.base_costs.fee_taker) * px * size,
             "slippage": slip_amt * size, "funding": 0.0, "risk_usd": risk_usd}
        self.s["positions"].append(p)
        self.s["trades"].append({
            "trade_id": tid, "strategy": od["strategy"], "mode": "PAPER", "market": od["symbol"],
            "side": "LONG" if od["side"] > 0 else "SHORT", "entry_time": _iso(t), "entry_price": px,
            "size": size, "stop": od["stop"], "target": od["target"], "exit_time": None, "exit_price": None,
            "fees": None, "funding": None, "slippage": None, "pnl": None, "r_multiple": None,
            "setup_score": od["score"], "regime": od["regime"], "backtest_id": od["backtest_id"],
            "backtest_expected_r": od["expected_r"], "notes": od.get("notes", ""),
            "signal_time": od["signal_time"], "predicted_p": od["p"], "predicted_ev_r": od["ev"],
            "risk_usd": round(risk_usd, 2), "entry_ref_price": od.get("ref_price")})
        log_event("fill", f"{p['trade_id']} {'LONG' if p['side'] > 0 else 'SHORT'} {size} @ {px} stop {od['stop']}",
                  od["symbol"], od["strategy"], od["order_id"])
        o, h, l, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        ex = check_exit(p["side"], p["stop"], p["target"], o, h, l, c, True, 0, p["max_hold"], self._costs(p["symbol"]))
        if ex:
            self._close(p, t, ex[0], ex[1], ex[2])

    def _close(self, p: dict, t, px: float, slip_amt: float, reason: str) -> None:
        if p not in self.s["positions"]:
            return
        self.s["positions"].remove(p)
        fees = p["fees"] + (self.base_costs.fee_maker if reason == "target" else self.base_costs.fee_taker) * px * p["size"]
        slippage = p["slippage"] + slip_amt * p["size"]
        gross = p["side"] * (px - p["entry_px"]) * p["size"]
        pnl = gross - fees - slippage - p["funding"]
        r = pnl / p["risk_usd"] if p["risk_usd"] > 0 else 0.0
        self.s["cash_equity"] += pnl
        tr = self._trade(p["trade_id"])
        tr.update({"exit_time": _iso(t), "exit_price": px, "fees": round(fees, 4), "funding": round(p["funding"], 4),
                   "slippage": round(slippage, 4), "pnl": round(pnl, 2), "r_multiple": round(r, 3),
                   "exit_reason": reason})
        log_event("exit", f"{p['trade_id']} {reason} @ {px} pnl {pnl:+.2f} ({r:+.2f}R)", p["symbol"], p["strategy"], p["trade_id"])

    def _mark(self, frames, t) -> None:
        unreal = 0.0
        for p in self.s["positions"]:
            df = frames.get(p["symbol"])
            if df is None or t not in df.index:
                continue
            c = float(df.loc[t, "close"])
            if not math.isfinite(c):
                continue
            unreal += p["side"] * (c - p["entry_px"]) * p["size"] - p["fees"] - p["slippage"] - p["funding"]
        eq = self.s["cash_equity"] + unreal
        self.s["equity"] = eq
        self.s["equity_high"] = max(self.s["equity_high"], eq)
        self.s["equity_curve"].append([_iso(t), round(eq, 2)])
        self.s["equity_curve"] = self.s["equity_curve"][-24 * 400:]
        a = self.cfg["account"]
        if not self.s["halted"] and eq <= self.s["equity_high"] * (1 - a["kill_switch_drawdown"]):
            self.s["halted"] = True
            self.s["halt_reason"] = (f"kill switch: equity {eq:,.0f} is {1 - eq / self.s['equity_high']:.1%} "
                                     f"below the high {self.s['equity_high']:,.0f}")
            self.s["flatten_pending"] = "kill_switch"
            for od in list(self.s["orders"]):
                self._cancel(od, "kill switch")
            self._alert(f"KILL SWITCH (paper): {self.s['halt_reason']}. Everything stopped; waiting for you.")
            if self.name == "main":
                book.request_approval("reset_halt", "account", "Restart the paper bot after the kill switch",
                                      f"Equity {eq:,.0f}; high {self.s['equity_high']:,.0f}. The high water mark "
                                      "resets to current equity on restart.")
        if not self.s["day_blocked"] and eq - self.s["day_start_equity"] <= -a["daily_loss_limit"] * self.s["day_start_equity"]:
            self.s["day_blocked"] = True
            for od in list(self.s["orders"]):
                self._cancel(od, "daily loss limit")
            self._alert(f"Daily loss limit hit (paper): {eq - self.s['day_start_equity']:+,.0f} today. "
                        "No new entries until the next UTC day.")

    # ---------------- new entries
    def consider(self, frames: dict[str, pd.DataFrame], deployed: dict, strategies: dict, meta: dict,
                 ctx: dict, events: list | None = None, coinbase_px=None) -> None:
        """Turn signals on the latest closed bar into paper orders (score 8+ only)."""
        from .setup_eval import ev_card, score  # local import keeps module load light

        events = ev_mod.load_events() if events is None else events
        cfg, a = self.cfg, self.cfg["account"]
        corr = None
        for sid, rec in deployed.items():
            strat = strategies.get(sid)
            if strat is None or not rec.get("params"):
                continue
            for sym, df in frames.items():
                if df.empty:
                    continue
                i = len(df) - 1
                t = df.index[i]
                sigs = [s for s in strat.signals(df, rec["params"]) if s.i == i]
                for s in sigs:
                    row = df.iloc[i]
                    regime = str(row.get("regime", "unknown"))
                    if self.lab:  # forward test of the strategy exactly as backtested
                        card = {"p": rec.get("base_rate", 0.0), "ev": rec.get("oos_mean_r", 0.0),
                                "n": rec.get("oos_trades", 0), "avg_win": 0.0, "avg_loss": 1.0}
                    else:
                        card = ev_card(rec, cfg)
                    m = meta.get(sym, {})
                    szd = int(m.get("szDecimals", 4))
                    cx = ctx.get(sym, {})
                    mid = cx.get("mid", float(row["close"]))
                    spread = ((cx.get("impact_ask", float("nan")) - cx.get("impact_bid", float("nan"))) / mid) if mid else float("nan")
                    atr_now = float(row["atr_d"] if strat.style == "slow_swing" else row["atr"])
                    side = s.side
                    entry = round_price(s.entry, szd, "nearest")
                    stop = round_price(s.stop, szd, "down" if side > 0 else "up")
                    target = round_price(s.target, szd, "down" if side > 0 else "up") if s.target else None
                    sig = Signal(s.i, side, s.kind, entry, stop, target, s.max_hold, s.tag)
                    evs = ev_mod.status_at((t + pd.Timedelta(hours=1)).to_pydatetime(), cfg, events)
                    if self.lab:
                        frac = cfg["lab"]["risk_per_trade"] * (0.5 if evs["state"] == "half_size" else 1.0)
                        why = "lab: fixed risk" + (", half size after an event" if evs["state"] == "half_size" else "")
                    else:
                        frac, why = risk_fraction(cfg, card.get("p", 0), card.get("avg_win", 0), card.get("avg_loss", 1),
                                                  regime == "volatile", evs["state"] == "half_size")
                    size, risk_usd, note = size_order(cfg, self.s["equity"], entry, stop, frac, szd)
                    if self.lab:
                        sc = {"total": None, "regime_match": True}
                    else:
                        sc = score(rec, strat, regime, int(row.get("regime_days", 0) or 0), s.tag.get("value", float("nan")),
                                   sig, atr_now, size * entry, float(cx.get("day_ntl_volume", 0) or 0), spread, cfg)
                    item = {"strategy": sid, "symbol": sym, "side": "LONG" if side > 0 else "SHORT",
                            "signal_time": _iso(t), "entry": entry, "stop": stop, "target": target,
                            "kind": s.kind, "size": size, "risk_usd": risk_usd, "score": sc, "card": card,
                            "regime": regime, "backtest_id": rec.get("backtest_id"), "sizing": why, "note": note,
                            "lab": self.lab, "failed_at": rec.get("failed_at", "")}
                    reasons = []
                    if not self.lab:  # the lab takes every signal, like the backtest did
                        if not sc["regime_match"]:
                            reasons.append(f"regime '{regime}' not one it was built for")
                        if sc["total"] < cfg["ev"]["min_score"]:
                            reasons.append(f"score {sc['total']}/10 below {cfg['ev']['min_score']}")
                        if not (card.get("ev", -1) > cfg["ev"]["threshold_r"]):
                            reasons.append(f"EV {card.get('ev', float('nan')):+.2f}R below {cfg['ev']['threshold_r']}R")
                        if card.get("n", 0) < cfg["ev"]["min_analogs"]:
                            reasons.append(f"{card.get('n', 0)} analogs < {cfg['ev']['min_analogs']}")
                    if side < 0 and not a["allow_short"]:
                        reasons.append("shorts not allowed")
                    if self.s["halted"]:
                        reasons.append("halted by kill switch")
                    if self.s["day_blocked"]:
                        reasons.append("daily loss limit")
                    if self.s["entries_today"] >= a["max_trades_per_day"]:
                        reasons.append("max trades today")
                    if evs["state"] == "blackout" or ev_mod.bar_overlaps_blackout((t + pd.Timedelta(hours=1)).to_pydatetime(), cfg, events):
                        reasons.append(f"event blackout ({evs.get('event', 'release')})")
                    if any(x["symbol"] == sym and x["strategy"] == sid for x in self.s["positions"] + self.s["orders"]):
                        reasons.append("already positioned")
                    if size <= 0:
                        reasons.append(f"size zero ({note or 'Kelly says no bet'})")
                    if evs["state"] == "half_size" and coinbase_px is not None:
                        ok, msg = self._two_source_ok(sym, mid, coinbase_px, evs)
                        if not ok:
                            reasons.append(msg)
                    if not reasons:
                        if corr is None:
                            from .risk import correlations
                            corr = correlations(frames, a["correlation_lookback_hours"])
                        allowed, rwhy = open_risk_check(cfg, self.s["equity"], sym, side, risk_usd, self.book(), corr)
                        if allowed < risk_usd:
                            from .risk import round_size_down
                            size = round_size_down(allowed / abs(entry - stop), szd)
                            risk_usd = size * abs(entry - stop)
                            item.update(size=size, risk_usd=risk_usd, note=rwhy)
                            if size * entry < a["min_order_value_usd"]:
                                reasons.append(f"correlated or total open risk full ({rwhy})")
                    item["blocked_by"] = reasons
                    if reasons:
                        if not self.lab and sc["regime_match"] and card.get("ev", -1) > 0:
                            self.watchlist.append(item)
                        log_event("skip", ("[lab] " if self.lab else "") + "; ".join(reasons), sym, sid)
                        continue
                    self._place(item, s, rec, t)

    def _two_source_ok(self, sym, hl_mid, coinbase_px, evs) -> tuple[bool, str]:
        key = f"{evs['event']}|{evs['event_time']:%Y-%m-%d}|{sym}"
        if self.s["event_checks"].get(key):
            return True, ""
        try:
            cb = coinbase_px(sym)
        except Exception as e:  # noqa: BLE001
            self._alert(f"Data problem: second price source unavailable after {evs['event']} ({e})")
            return False, "second price source unavailable"
        gap = abs(cb / hl_mid - 1)
        if gap > self.cfg["events"]["two_source_tolerance"]:
            self._alert(f"Data problem: {sym} Hyperliquid {hl_mid} vs Coinbase {cb} differ {gap:.2%} after {evs['event']}")
            return False, "two price sources disagree"
        self.s["event_checks"][key] = True
        return True, ""

    def _place(self, item: dict, s: Signal, rec: dict, t) -> None:
        self.s["oseq"] += 1
        oid = f"{'LO' if self.lab else 'O'}-{t:%Y%m%d}-{self.s['oseq']:04d}"
        active = t + pd.Timedelta(hours=self.cfg["execution"]["signal_delay_bars"])
        expiry = self.cfg["execution"]["limit_expiry_bars"] if s.kind == "limit" else 1
        side = 1 if item["side"] == "LONG" else -1
        od = {"order_id": oid, "strategy": item["strategy"], "symbol": item["symbol"], "side": side,
              "kind": s.kind, "price": item["entry"], "stop": item["stop"], "target": item["target"],
              "max_hold": s.max_hold, "size": item["size"], "risk_usd": item["risk_usd"],
              "active_from": _iso(active), "expires": _iso(active + pd.Timedelta(hours=expiry - 1)),
              "signal_time": item["signal_time"], "score": item["score"]["total"], "regime": item["regime"],
              "backtest_id": item["backtest_id"], "expected_r": round((rec.get("ev_stats") or {}).get("mean_net_r", 0), 3),
              "p": round(item["card"]["p"], 4), "ev": round(item["card"]["ev"], 4), "ref_price": item["entry"],
              "notes": item.get("note", "")}
        self.s["orders"].append(od)
        self.s["entries_today"] += 1
        item["order_id"] = oid
        self.tickets.append(item)
        log_event("order", ("[lab] " if self.lab else "") + f"{item['side']} {item['kind']} {item['size']} @ {item['entry']} "
                  f"stop {item['stop']} target {item['target']} score {item['score']['total']}",
                  item["symbol"], item["strategy"], oid)

    # ---------------- closing check and event gap risk
    def closing_check(self, frames: dict[str, pd.DataFrame]) -> None:
        h1, h2 = self.cfg["calibration"]["closing_hours"]
        for tr in self.s["trades"]:
            df = frames.get(tr["market"])
            if df is None or not tr.get("entry_time"):
                continue
            t0 = pd.Timestamp(tr["entry_time"])
            side = 1 if tr["side"] == "LONG" else -1
            for hrs, key in ((h1, "4h"), (h2, "24h")):
                if tr.get(f"price_{key}") is not None:
                    continue
                t1 = t0 + pd.Timedelta(hours=hrs)
                if t1 in df.index and math.isfinite(float(df.loc[t1, "open"])):
                    px = float(df.loc[t1, "open"])
                    tr[f"price_{key}"] = px
                    tr[f"moved_our_way_{key}"] = int(side * (px - tr["entry_price"]) > 0)

    def event_gap_guard(self, frames, events, now: datetime) -> None:
        """Before a release, a gap through every stop must still fit inside the daily loss limit."""
        if not self.s["positions"]:
            return
        soon = ev_mod.upcoming(now, 2.0, events)
        if not soon:
            return
        a, gm = self.cfg["account"], self.cfg["events"]["gap_multiple"]
        room = a["daily_loss_limit"] * self.s["day_start_equity"] + (self.s["equity"] - self.s["day_start_equity"])
        worst = sum(p["risk_usd"] * gm for p in self.s["positions"])
        if worst > room:
            self.s["flatten_pending"] = "event_gap_risk"
            self._alert(f"{soon[0].name} at {soon[0].when:%H:%M} UTC: a {gm}x gap through the stops could lose "
                        f"{worst:,.0f} vs {room:,.0f} left today. Closing paper positions at the next open.")
