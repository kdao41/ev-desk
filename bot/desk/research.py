"""The overnight pipeline (section 3): Quant -> Skeptic -> Rank, with the daily variant budget,
the graveyard rule, backtest folders, killed.md, shortlist.md and one card per strategy."""
from __future__ import annotations

import json
import time
from datetime import timedelta

import numpy as np
import pandas as pd

from . import book, reports
from .core import local_tz, log_line, now_utc, paths, read_json, write_json
from .data.store import research_frame
from .engine import Costs
from .features import add_features, phases_from
from .gates import run_gates, variants_used_today
from .strategies.base import neighbours
from .strategies.library import BY_ID, LIBRARY


def load_research_frames(cfg: dict) -> tuple[dict, list, pd.Series | None]:
    """The research pool: traded coins plus research coins (delisted ones included)."""
    from .engine import clear_cache
    clear_cache()
    pool = {}
    traded = [c["symbol"] for c in cfg["universe"]]
    for c in list(cfg["universe"]) + list(cfg.get("research_coins", [])):
        df = research_frame(c["symbol"])
        if len(df) > 24 * 200:
            df = add_features(df, cfg)
            df.attrs["slip_mult"] = float(c.get("slip_mult", 1.0))
            pool[c["symbol"]] = df
    ph = phases_from(pool["BTC"], cfg) if "BTC" in pool else None
    return pool, [t for t in traded if t in pool], ph


def _next_run_id(sid: str) -> str:
    t = now_utc()
    base = f"BT-{t:%Y%m%d}-{sid}"
    n = 1
    while (paths().backtests / f"{base}-{n}").exists():
        n += 1
    return f"{base}-{n}"


# Bumped whenever fills, costs or data cleaning change in a way that invalidates earlier verdicts.
# v2 (2026-12-01): maker/taker fees, limits must trade through, crash candles restored, 17-coin pool.
ENGINE_VERSION = 2


def queue(cfg: dict, btc_regime: str) -> list:
    """Never-tested ideas first, then stale ones. Killed ideas stay in the graveyard for a month
    unless the market regime has changed since they died."""
    st = book.strategies_state()
    now = pd.Timestamp(now_utc())
    q_new, q_old = [], []
    for s in LIBRARY:
        rec = st.get(s.id, {"status": "research"})
        status = rec.get("status", "research")
        last = rec.get("last_tested")
        if status in ("paper", "challenger", "approval_pending", "paused", "demoted", "permutation"):
            continue  # champions are re-run monthly; paused/demoted wait for a human
        if last and rec.get("engine_version", 1) < ENGINE_VERSION:
            q_new.append(s)  # judged by an older engine: that verdict doesn't stand, test again
            continue
        if status == "killed":
            age = (now - pd.Timestamp(rec.get("killed_on", now.isoformat()))).days
            regime_changed = rec.get("killed_regime") not in (None, btc_regime)
            if age >= cfg["learning"]["graveyard_days"] or regime_changed:
                q_old.append(s)
            continue
        if not last:
            q_new.append(s)
        elif (now - pd.Timestamp(last)).days >= 30:
            q_old.append(s)
    return q_new + q_old


def _one_line(text: str, n: int = 140) -> str:
    first = text.split(". ")[0].strip().rstrip(".")
    return first if len(first) <= n else first[:n].rsplit(" ", 1)[0] + "…"


def write_backtest_folder(res: dict, strat, cfg: dict) -> None:
    d = paths().backtests / res["run_id"]
    d.mkdir(parents=True, exist_ok=True)
    oos = res.get("oos")
    if isinstance(oos, pd.DataFrame) and not oos.empty:
        oos.to_csv(d / "oos_trades.csv", index=False)
    summ = {k: v for k, v in res.items() if k not in ("oos",)}
    summ["settings"] = {"costs": cfg["costs"], "execution": cfg["execution"], "research": cfg["research"],
                        "universe": [c["symbol"] for c in cfg["universe"]]}
    (d / "summary.json").write_text(json.dumps(summ, indent=2, default=str))
    lines = [f"# {res['run_id']} — {strat.id} {strat.name}", "",
             f"Run {now_utc():%Y-%m-%d %H:%M} UTC. Real data only (see data/sources.md). All R figures are net of "
             "fees, slippage and funding unless marked gross.", "",
             "```", reports.research_memo({**res, "one_line": _one_line(strat.reason), "who_pays": strat.who_pays,
                                          "kill_if": strat.kill_if}), "```", "",
             "| gate | pass | detail |", "|---|---|---|"]
    for k, v in res["gates"].items():
        lines.append(f"| {k} | {'yes' if v['pass'] else 'NO'} | {v['detail']} |")
    if res.get("skeptic"):
        lines += ["", "## Skeptic", "", "| attack | survived | result |", "|---|---|---|"]
        for k, v in res["skeptic"].items():
            lines.append(f"| {k} | {'yes' if v['pass'] else 'NO'} | {v['detail']} |")
    if res.get("choices"):
        lines += ["", "## Walk-forward windows", "", "| window | train | test | chosen variant | train t-stat | test trades | test R |",
                  "|---|---|---|---|---|---|---|"]
        for c in res["choices"]:
            lines.append(f"| {c['window']} | {c['train']} | {c['test']} | {c.get('variant') or '-'} | "
                         f"{c.get('train_t') if c.get('train_t') is not None else '-'} | {c['test_trades']} | {c['test_r']:+.2f} |")
    if isinstance(oos, pd.DataFrame) and not oos.empty:
        sample = oos.sample(min(20, len(oos)), random_state=1).sort_values("entry_time")
        lines += ["", "## Read these 20 trades by hand", "",
                  "A great equity curve with weird trades is a bug, not an edge.", "",
                  "| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for _, t in sample.iterrows():
            lines.append(f"| {t['symbol']} | {'L' if t['side'] > 0 else 'S'} | {t['signal_time']:%Y-%m-%d %H:%M} | "
                         f"{t['entry_time']:%Y-%m-%d %H:%M} | {t['entry_px']:.6g} | {t['stop']:.6g} | "
                         f"{(format(t['target'], '.6g') if pd.notna(t['target']) else '–')} | {t['exit_time']:%Y-%m-%d %H:%M} | {t['exit_px']:.6g} | "
                         f"{t['exit_reason']} | {t['bars_held']} | {t['r_gross']:+.2f} | {t['cost_r']:.3f} | {t['r']:+.2f} |")
        if res.get("passed"):
            try:
                import matplotlib
                matplotlib.use("Agg")
                import matplotlib.pyplot as plt
                fig, ax = plt.subplots(figsize=(9, 3.5))
                o = oos.sort_values("exit_time")
                ax.plot(pd.to_datetime(o["exit_time"]), o["r"].cumsum(), lw=1.4, color="#2a6fdb")
                ax.set_title(f"{res['run_id']} out-of-sample equity (R, net of costs)")
                ax.grid(alpha=0.3)
                fig.tight_layout()
                fig.savefig(d / "equity.png", dpi=110)
                plt.close(fig)
                lines += ["", "![equity](equity.png)"]
            except Exception as e:  # noqa: BLE001
                log_line(f"plot failed: {e!r}")
    (d / "report.md").write_text("\n".join(lines) + "\n")


def append_killed(res: dict, strat, cfg: dict) -> None:
    p = paths().root / "killed.md"
    if not p.exists():
        p.write_text("# Killed ideas\n\nThe graveyard. Each entry names the gate it failed. No retest within "
                     "a month unless the regime changed.\n\n| date | strategy | failed at | evidence | backtest |\n|---|---|---|---|---|\n")
    fa = res["failed_at"] or "-"
    detail = res["gates"].get(fa, {}).get("detail") if fa in res["gates"] else \
        "; ".join(f"{k}: {v['detail']}" for k, v in res.get("skeptic", {}).items() if not v["pass"])
    with open(p, "a") as f:
        f.write(f"| {now_utc():%Y-%m-%d} | {strat.id} {strat.name} | {fa} | {str(detail).replace('|', '/')} | {res['run_id']} |\n")


def write_strategy_card(strat, rec: dict, res: dict | None) -> None:
    lines = [f"# {strat.id} — {strat.name}", "",
             f"Status: **{rec.get('status', 'research')}**  ·  family: {strat.family}  ·  style: {strat.style}  ·  "
             f"built for regimes: {', '.join(strat.regimes)}", "",
             f"**Why it should work:** {strat.reason}", "",
             f"**Who pays:** {strat.who_pays}", "",
             f"**Checkable prediction:** {strat.checkable}", "",
             f"**Kill it if:** {strat.kill_if}", "",
             f"Data needed beyond prices: {', '.join(strat.needs) or 'none'}", "",
             f"Parameter grid ({len(strat.variants())} variants): `{json.dumps(strat.grid)}`", ""]
    if rec.get("backtest_id"):
        lines.append(f"Latest backtest: [{rec['backtest_id']}](../backtests/{rec['backtest_id']}/report.md)")
    if rec.get("params"):
        lines.append(f"Deployed / modal parameters: `{json.dumps(rec['params'])}`")
    if res is not None:
        lines += ["", "| gate | pass |", "|---|---|"] + [f"| {k} | {'yes' if v['pass'] else 'NO'} |" for k, v in res["gates"].items()]
    lines += ["", "## History", ""] + [f"- {h['time']}: {h['from']} → {h['to']} {h.get('note', '')}" for h in rec.get("history", [])]
    (paths().strategies / f"{strat.id}.md").write_text("\n".join(lines) + "\n")


def night(cfg: dict) -> dict:
    """Quant + Skeptic, inside the variant budget and the time box."""
    t0 = time.time()
    tally = {"tested": 0, "survived": 0, "killed": 0, "reasons": [], "runs": [], "deferred": []}
    from .data.pipeline import needs_backfill
    if needs_backfill(cfg):
        tally["note"] = "research data not ready (history download still running): tests wait"
        write_json(paths().state / "night.json", {**tally, "date": now_utc().isoformat()})
        return tally
    pool, traded, ph = load_research_frames(cfg)
    if not traded or ph is None:
        tally["note"] = "research data not ready (backfill still running or blocked): tests wait"
        write_json(paths().state / "night.json", {**tally, "date": now_utc().isoformat()})
        return tally
    uni = {s: pool[s] for s in traded}
    btc_regime = str(uni["BTC"]["regime"].iloc[-1])
    costs = Costs.from_cfg(cfg)
    from .quant import walk_forward
    yard = walk_forward(BY_ID["S00"], pool, costs, cfg, params_list=[BY_ID["S00"].defaults])["oos"]
    tally["pool"] = sorted(pool)
    budget = cfg["research"]["daily_variant_budget"]
    for strat in queue(cfg, btc_regime):
        if time.time() - t0 > cfg["research"]["time_budget_minutes"] * 60:
            tally["deferred"].append(f"{strat.id} (time box)")
            continue
        # needs at least two traded coins with the data (open interest is only kept for BTC and ETH);
        # coins without it simply produce no signals for that strategy
        if sum(strat.has_data(df) for df in uni.values()) < min(2, len(uni)):
            tally["deferred"].append(f"{strat.id} (waiting for data: {', '.join(strat.needs)})")
            continue
        if strat.needs and sum(strat.has_data(df) for s_, df in pool.items() if s_ not in traded) < 3:
            # the other-coins robustness check would be untestable: the test waits rather than kills
            tally["deferred"].append(f"{strat.id} (waiting for {', '.join(strat.needs)} history on other coins)")
            continue
        need = len(strat.variants()) + 2 * len(strat.grid) + 2
        used = variants_used_today(cfg)
        if used + need > budget:
            tally["deferred"].append(f"{strat.id} (variant budget: {used}/{budget} used, needs ~{need})")
            continue
        run_id = _next_run_id(strat.id)
        res = run_gates(strat, pool, traded, ph, costs, cfg, run_id, yardstick=yard)
        write_backtest_folder(res, strat, cfg)
        tally["tested"] += 1
        tally["runs"].append(run_id)
        gates_summary = {"window_share_positive": res.get("window_share_positive", 0),
                         "dsr": (res.get("dsr") or {}).get("dsr", 0)}
        if res["passed"]:
            tally["survived"] += 1
            perm = (cfg["research"].get("permutation") or {}).get("enabled", False)
            book.set_status(strat.id, "permutation" if perm else "survivor", backtest_id=run_id,
                            params=res["modal_params"], ev_stats=res["ev_stats"], gates_summary=gates_summary,
                            passed_all=True, engine_version=ENGINE_VERSION, last_tested=now_utc().isoformat(),
                            note=f"passed 7 gates + Skeptic ({run_id})" + ("; permutation test next" if perm else ""))
            if perm:
                from .permutation import request
                request(strat.id, run_id, cfg)
        else:
            tally["killed"] += 1
            tally["reasons"].append(res["failed_at"])
            book.set_status(strat.id, "killed", backtest_id=run_id, last_tested=now_utc().isoformat(),
                            killed_on=now_utc().isoformat(), killed_regime=btc_regime, passed_all=False,
                            engine_version=ENGINE_VERSION,
                            note=f"failed {res['failed_at']} ({run_id})")
            append_killed(res, strat, cfg)
        write_strategy_card(strat, book.get(strat.id), res)
    if tally["reasons"]:
        tally["top_reason"] = pd.Series(tally["reasons"]).value_counts().index[0]
    write_json(paths().state / "night.json", {**tally, "date": now_utc().isoformat(),
                                              "variants_used_today": variants_used_today(cfg)})
    return tally


def rank(cfg: dict, live_regimes: dict) -> list[dict]:
    """Score survivors on evidence, check today's regime fit, ask to promote the best (section 3, stage 6)."""
    st = book.strategies_state()
    rows = []
    for sid, rec in st.items():
        if rec.get("status") not in ("survivor", "paper", "challenger", "approval_pending"):
            continue
        strat = BY_ID.get(sid)
        if not strat:
            continue
        e = rec.get("ev_stats") or {}
        from .setup_eval import ev_card
        card = ev_card(rec, cfg)
        fits = [s for s, r in live_regimes.items() if strat.in_regime(r)]
        rows.append({"sid": sid, "name": strat.name, "status": rec["status"], "ev": card.get("ev"),
                     "p": card.get("p"), "n": e.get("n", 0), "fits": fits, "backtest": rec.get("backtest_id"),
                     "dd95": e.get("mc_dd95_pct"), "tpm": e.get("trades_per_month")})
        auto = bool((cfg.get("approvals") or {}).get("auto_promote_to_paper"))
        if rec["status"] == "approval_pending" and auto:
            # asks made before the standing yes was turned on are approved by it
            for a in book.approvals():
                if a["kind"] == "promote" and a["subject"] == sid and a["status"] == "pending":
                    book.decide(a["id"], True, "standing yes (config approvals)")
            rec["status"] = "survivor"
        if rec["status"] == "survivor":
            champ = [k for k, v in st.items() if v.get("status") == "paper" and BY_ID.get(k) and BY_ID[k].family == strat.family]
            if champ:
                book.set_status(sid, "challenger", note=f"shadow-testing against champion {champ[0]}")
            elif auto:
                book.set_status(sid, "paper", approved_on=now_utc().isoformat(),
                                note="auto-promoted: passed all 7 gates (Kevin's standing yes, config approvals)")
                st[sid] = {**rec, "status": "paper"}   # a second survivor in the same family becomes its challenger
                rows[-1]["status"] = "paper"
                book.auto_promoted(sid, f"{sid} {strat.name} passed all 7 gates and is now paper trading "
                                        f"(params {json.dumps(rec.get('params'))}).\n"
                                        f"Backtest {rec.get('backtest_id')}: {e.get('n')} OOS trades, "
                                        f"{e.get('mean_net_r', 0):+.3f}R avg after costs, worst-5% drawdown "
                                        f"{e.get('mc_dd95_pct', 0):.1%}, about {e.get('trades_per_month', 0):.1f} trades a month.\n"
                                        f"Each setup still needs a score of {cfg['ev']['min_score']}+ and room in every risk limit.\n"
                                        f"To stop it, tell Claude or add it under pause: in bot/approvals.yaml.")
            else:
                item = book.request_approval(
                    "promote", sid,
                    f"Promote {sid} {strat.name} to paper trading with params {json.dumps(rec.get('params'))}",
                    f"Backtest {rec.get('backtest_id')}: {e.get('n')} OOS trades, {e.get('mean_net_r', 0):+.3f}R avg after costs, "
                    f"EV card {card.get('ev', float('nan')):+.2f}R, worst-5% drawdown {e.get('mc_dd95_pct', 0):.1%}, "
                    f"about {e.get('trades_per_month', 0):.1f} trades a month at <= {cfg['account']['risk_per_trade']:.0%} risk each.")
                if item:
                    book.set_status(sid, "approval_pending", note=item["id"])
    rows.sort(key=lambda r: -(r["ev"] if r["ev"] == r["ev"] else -9))
    lines = ["# Shortlist", "", f"Scored survivors, {now_utc():%Y-%m-%d %H:%M} UTC. Live setups still need a score of "
             f"{cfg['ev']['min_score']}+ at signal time.", "",
             "| strategy | status | EV card | P(win) | OOS trades | fits today's regime in | worst-5% DD | trades/month | backtest |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['sid']} {r['name']} | {r['status']} | {r['ev']:+.2f}R | {r['p']:.0%} | {r['n']} | "
                     f"{', '.join(r['fits']) or 'none'} | {r['dd95'] or 0:.1%} | {r['tpm'] or 0:.1f} | {r['backtest']} |")
    if not rows:
        lines.append("| none yet | | | | | | | | |")
    (paths().root / "shortlist.md").write_text("\n".join(lines) + "\n")
    for s in LIBRARY:
        write_strategy_card(s, book.get(s.id), None) if not (paths().strategies / f"{s.id}.md").exists() else None
    return rows


def monthly(cfg: dict) -> list[str]:
    """Re-run every champion on fresh data (section 13, rule 7)."""
    msgs = []
    pool, traded, ph = load_research_frames(cfg)
    if not traded or ph is None:
        return ["monthly re-run skipped: research data not ready"]
    costs = Costs.from_cfg(cfg)
    from .quant import walk_forward
    yard = walk_forward(BY_ID["S00"], pool, costs, cfg, params_list=[BY_ID["S00"].defaults])["oos"]
    for sid, rec in book.deployed().items():
        strat = BY_ID.get(sid)
        if strat is None:
            continue
        run_id = _next_run_id(sid)
        res = run_gates(strat, pool, traded, ph, costs, cfg, run_id, yardstick=yard)
        write_backtest_folder(res, strat, cfg)
        if res["passed"]:
            book.set_status(sid, "paper", backtest_id=run_id, ev_stats=res["ev_stats"],
                            last_tested=now_utc().isoformat(), note=f"monthly re-run passed ({run_id})")
            msgs.append(f"{sid} re-run on fresh data: still passes ({run_id})")
        else:
            book.set_status(sid, "paused", backtest_id=run_id, last_tested=now_utc().isoformat(),
                            note=f"monthly re-run failed {res['failed_at']} ({run_id})")
            msgs.append(f"{sid} PAUSED: monthly re-run failed {res['failed_at']} ({run_id})")
        write_strategy_card(strat, book.get(sid), res)
    return msgs


def review_challengers(cfg: dict, main_trades: list[dict], shadow: dict) -> list[str]:
    """A challenger replaces the champion only after beating it on paper for 2 weeks."""
    out = []
    st = book.strategies_state()
    weeks = cfg["learning"]["challenger_weeks"]
    for sid, rec in st.items():
        if rec.get("status") != "challenger" or not BY_ID.get(sid):
            continue
        since = pd.Timestamp([h for h in rec.get("history", []) if h["to"] == "challenger"][-1]["time"])
        if (pd.Timestamp(now_utc()) - since).days < 7 * weeks:
            continue
        fam = BY_ID[sid].family
        champ = next((k for k, v in st.items() if v.get("status") == "paper" and BY_ID.get(k) and BY_ID[k].family == fam), None)
        if not champ:
            continue
        def r_since(trades, s_id):
            return sum(float(t["r_multiple"]) for t in trades if t["strategy"] == s_id and t.get("r_multiple") not in (None, "")
                       and pd.Timestamp(t["entry_time"]) >= since)
        ch_r = r_since(shadow.get(sid, []), sid)
        cp_r = r_since(main_trades, champ)
        if ch_r > cp_r:
            item = book.request_approval("swap", sid, f"Replace champion {champ} with challenger {sid}",
                                         f"Over {weeks} weeks of paper: challenger {ch_r:+.2f}R vs champion {cp_r:+.2f}R.")
            if item:
                out.append(f"challenger {sid} beat {champ} ({ch_r:+.2f}R vs {cp_r:+.2f}R): asked {item['id']}")
    return out
