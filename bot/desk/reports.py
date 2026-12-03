"""Report templates (sections 4, 7, 16 and 17). Numbers first. Every number has a trade or backtest ID.
Never "profit" or "guaranteed" without "paper"."""
from __future__ import annotations

import math
from datetime import datetime

from .core import fmt_both, local_tz


def _f(x, fmt="{:+.2f}", na="-"):
    try:
        if x is None or (isinstance(x, float) and math.isnan(x)):
            return na
        return fmt.format(x)
    except (TypeError, ValueError):
        return na


def ticket(item: dict) -> str:
    c = item["card"]
    tgt = _f(item["target"], "{}")
    if item.get("lab"):
        return (f"[LAB, not validated] {item['side']} {item['symbol']} entry {item['entry']} ({item['kind']})\n"
                f"stop {item['stop']}, target {tgt}, size {item['size']}, risk ${item['risk_usd']:.0f}\n"
                f"strategy {item['strategy']}: {_f(c.get('ev'), '{:+.3f}')} R/trade out of sample after costs, "
                f"failed gate {item.get('failed_at') or '?'}\n"
                f"order {item.get('order_id', '-')}, backtest {item.get('backtest_id', '-')}\n"
                f"MODE: PAPER (experimental account)")
    return (f"{item['side']} {item['symbol']} entry {item['entry']} ({item['kind']})\n"
            f"stop {item['stop']}, target {tgt}, size {item['size']}\n"
            f"strategy {item['strategy']}, EV {_f(c.get('ev'))} R, P(win) {_f(c.get('p'), '{:.0%}')}, "
            f"score {item['score']['total']}/10\n"
            f"order {item.get('order_id', '-')}, backtest {item.get('backtest_id', '-')}\n"
            f"MODE: PAPER")


def candidate_card(asset: str, side: str, situation: str, c: dict, kill_if: str) -> str:
    return (f"CANDIDATE {asset} {side}\n"
            f"Situation: {situation}\n"
            f"Analogs: {c.get('n', 0)} similar past cases in real data\n"
            f"Win rate: {_f(c.get('p'), '{:.0%}')} (shrunk toward the base rate {_f(c.get('base_rate'), '{:.0%}')}; "
            f"raw {_f(c.get('p_raw'), '{:.0%}')})\n"
            f"Avg win: {_f(c.get('avg_win'), '{:.2f}')} R   Avg loss: {_f(c.get('avg_loss'), '{:.2f}')} R\n"
            f"Costs: {_f(c.get('costs'), '{:.2f}')} R     EV: {_f(c.get('ev'))} R\n"
            f"Confidence: {c.get('confidence', 'none')} (from sample size)\n"
            f"Kill if: {kill_if}")


def morning(cfg: dict, now: datetime, regimes: dict, night: dict, tickets: list, watch: list,
            positions: list, decision: str, acct_line: str, events_line: str) -> str:
    loc = now.astimezone(local_tz(cfg))
    if len(regimes) <= 4:
        reg = " · ".join(f"{s} {r}" for s, r in regimes.items())
    else:
        lead = [f"{s} {regimes[s]}" for s in ("BTC", "ETH") if s in regimes]
        rest = {}
        for s, r in regimes.items():
            if s not in ("BTC", "ETH"):
                rest[r] = rest.get(r, 0) + 1
        reg = " · ".join(lead + ["others: " + ", ".join(f"{n} {r}" for r, n in sorted(rest.items(), key=lambda x: -x[1]))])
    lines = [f"{loc:%a %b %d, %Y} | Regime: {reg}",
             f"Tested: {night.get('tested', 0)}  Survived: {night.get('survived', 0)}  Sent: {len(tickets)}"]
    if tickets:
        for k, t in enumerate(tickets, 1):
            lines.append(f"Setup {k}: {t['symbol']} {t['side']}, score {t['score']['total']}/10")
    else:
        lines.append("Setup: none. No trade now (nothing passed score 8+, EV and the gates).")
    lines.append(f"Skeptic killed: {night.get('killed', 0)}, top reason: {night.get('top_reason', '-')}")
    lines.append(f"Decision needed: {decision or 'none'}")
    lines.append(acct_line)
    if positions:
        lines.append("Open paper positions: " + "; ".join(
            f"{p['trade_id']} {p['symbol']} {'LONG' if p['side'] > 0 else 'SHORT'} stop {p['stop']}" for p in positions))
    if watch:
        lines.append("Watchlist (below 8 or blocked): " + "; ".join(
            f"{w['symbol']} {w['side']} {w['strategy']} {w['score']['total']}/10" for w in watch[:5]))
    if events_line:
        lines.append(events_line)
    lines.append("MODE: PAPER")
    out = "\n".join(lines)
    if tickets:
        out += "\n\n" + "\n\n".join(ticket(t) for t in tickets[: cfg["account"]["max_setups_per_brief"]])
    return out


def eod(cfg: dict, now: datetime, acct, trades_today: list, alerts: list, lesson: str, plan: str) -> str:
    s = acct.s
    day_pnl = s["equity"] - s["day_start_equity"]
    lines = [f"END OF DAY {now.astimezone(local_tz(cfg)):%a %b %d}  |  MODE: PAPER",
             f"Paper P&L today: {day_pnl:+,.2f}  equity {s['equity']:,.2f} (high {s['equity_high']:,.2f})",
             f"Trades closed today: {len(trades_today)}"]
    for t in trades_today:
        lines.append(f"  {t['trade_id']} {t['market']} {t['side']} {_f(t.get('r_multiple'))}R "
                     f"({t.get('exit_reason', '')}) vs backtest expected {_f(t.get('backtest_expected_r'))}R")
    lines.append("Alerts today: " + ("; ".join(alerts) if alerts else "none"))
    lines.append(f"Lesson: {lesson}")
    lines.append(f"Tonight's research plan: {plan}")
    return "\n".join(lines)


def weekly(cfg: dict, w: dict, scoreboard: list[str], actions: list[str], decision: str) -> str:
    b = {x["bucket"]: x for x in w["buckets"]}

    def cell(key):
        x = b.get(key)
        return "-" if not x or not x["n"] else f"{x['realized']:.0%}"

    def n(key):
        x = b.get(key)
        return x["n"] if x else 0

    best = f"{w['best'][0]}, {w['best'][1]:+.2f}R" if w.get("best") else "-"
    worst = f"{w['worst'][0]}, {w['worst'][1]:+.2f}R" if w.get("worst") else "-"
    by = ", ".join(f"{s} {r:+.2f}R ({int(c)} trades)" for s, r, c in w.get("by_strategy", [])) or "-"
    lines = [
        f"WEEK {w['start']:%b %d}-{w['end']:%b %d, %Y}  |  MODE: PAPER",
        f"Paper P&L: {w['paper_r']:+.2f} R   Predicted EV: {w['pred_ev_r']:+.2f} R   Gap: {w['gap_r']:+.2f} R",
        f"Paper P&L without the best trade: {w['paper_r_ex_best']:+.2f} R",
        f"Trades: {w['n']}   Brier score: {_f(w['brier'], '{:.3f}')}   (last week {_f(w['brier_prev'], '{:.3f}')})",
        "CALIBRATION   predicted -> realized (n)   [all closed paper trades]",
        f"  40-50%: {cell('0.4-0.5')} ({n('0.4-0.5')})    50-60%: {cell('0.5-0.6')} ({n('0.5-0.6')})",
        f"  60-70%: {cell('0.6-0.7')} ({n('0.6-0.7')})    70%+:   {cell('0.7-1.0')} ({n('0.7-1.0')})",
        f"Closing check: price moved our way {_f(w['closing_4h'], '{:.0%}')} of trades at 4h, "
        f"{_f(w['closing_24h'], '{:.0%}')} at 24h",
        f"Costs paid: {w['costs_r']:.2f} R (fees {w['fees_r']:.2f}, slippage {w['slip_r']:.2f}, funding {w['funding_r']:+.2f})",
        f"Best trade: [{best}]   Worst trade: [{worst}]   Max drawdown: {w['max_dd']:.1%}",
        f"Paper bankroll in R since start: {w.get('equity_r_total', 0):+.2f} R over {w['n_all']} trades. "
        f"Longest stretch below the previous high: {w['longest_below_high_h']}h",
        f"By strategy: {by}",
        (f"Real-money readiness (paper record): {w['readiness']['trades']}/{w['readiness']['need_trades']} trades, "
         f"{w['readiness']['days']}/{w['readiness']['need_days']} days. Real money stays your separate decision."
         if w.get("readiness") else ""),
        f"Verdict: {w['verdict']}",
        "Action: " + ("; ".join(actions) if actions else "keep"),
        f"Decision needed: {decision or 'none'}",
        "",
        "SCOREBOARD (paper vs backtest)",
    ] + (scoreboard or ["no strategies on paper yet"])
    return "\n".join(lines)


def research_memo(res: dict) -> str:
    g = res.get("gates", {})
    passed = sum(1 for v in g.values() if v["pass"])
    oos_r = res.get("oos_total_r")
    return (f"IDEA {res['strategy']} {res['name']}: {res.get('one_line', '')}\n"
            f"Who pays: {res.get('who_pays', '')}\n"
            f"Gates passed: {passed}/7  OOS trades: {res.get('oos_trades', 0)}\n"
            f"After costs: {_f(oos_r, '{:+.1f}')}R total, {_f(res.get('mc_dd95_pct'), '{:.1%}')} worst-5% drawdown, "
            f"{_f(res.get('oos_mean_r'), '{:+.3f}')}R avg\n"
            f"KILL IT IF: {res.get('kill_if', '')}")
