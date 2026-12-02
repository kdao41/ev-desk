"""The 7 gates (section 6) and the Skeptic (pipeline stage 5). Every idea must pass all 7."""
from __future__ import annotations

import csv
import json
from datetime import datetime

import numpy as np
import pandas as pd

from . import stats
from .core import UTC, append_csv, local_tz, now_utc, paths
from .engine import Costs, r_with_cost_multiple
from .quant import buy_hold_daily, daily_r_series, random_entry_baseline, run_variant, walk_forward
from .strategies.base import Strategy, neighbours, shift_params, variant_id

REG_FIELDS = ["time_utc", "date_local", "run_id", "strategy", "variant", "params", "kind",
              "symbols", "n_trades", "mean_r", "sr_per_trade"]


# ---------- variant registry: every variant ever tried is logged (keeps the luck check honest)

def registry_path():
    return paths().backtests / "registry.csv"


def read_registry() -> pd.DataFrame:
    p = registry_path()
    if not p.exists():
        return pd.DataFrame(columns=REG_FIELDS)
    return pd.read_csv(p)


def register(run_id: str, strat: Strategy, params: dict, trades: pd.DataFrame, kind: str,
             symbols: list[str], cfg: dict) -> None:
    t = now_utc()
    r = trades["r"].to_numpy() if not trades.empty else np.array([])
    append_csv(registry_path(), {
        "time_utc": t.isoformat(timespec="seconds"), "date_local": t.astimezone(local_tz(cfg)).date().isoformat(),
        "run_id": run_id, "strategy": strat.id, "variant": variant_id(strat.id, params),
        "params": json.dumps(params, sort_keys=True), "kind": kind, "symbols": "+".join(symbols),
        "n_trades": len(r), "mean_r": round(float(r.mean()), 5) if len(r) else "",
        "sr_per_trade": round(stats.sharpe_per_trade(r), 5) if len(r) > 1 else ""}, REG_FIELDS)


def variants_used_today(cfg: dict) -> int:
    reg = read_registry()
    if reg.empty:
        return 0
    # A "research day" runs noon to noon local, so the 9 p.m. night and anything run by hand after
    # midnight share one budget, and a manual run the night before doesn't eat tonight's.
    tz = local_tz(cfg)
    night = lambda t: (t.astimezone(tz) - pd.Timedelta(hours=12)).date()  # noqa: E731
    when = pd.to_datetime(reg["time_utc"], utc=True, errors="coerce")
    return int((when.map(lambda t: night(t) if pd.notna(t) else None) == night(pd.Timestamp(now_utc()))).sum())


def trial_stats() -> tuple[int, float]:
    """Distinct variants ever tried (all strategies: strict multiple testing) and the variance of a
    per-trade Sharpe estimate under the null that none has an edge. That variance is sampling noise,
    about 1/trades per variant. The spread between genuinely different (bad) ideas is not luck, so it
    is not used: it would make the bar unreachable for any real edge."""
    reg = read_registry()
    if reg.empty:
        return 1, 0.0
    reg = reg[pd.to_numeric(reg["n_trades"], errors="coerce") >= 2]
    if reg.empty:
        return 1, 0.0
    per_variant = reg.groupby("variant")["n_trades"].last().astype(float)
    n = max(1, len(per_variant))
    var = float((1.0 / per_variant).mean())
    return n, var


# ---------- gates

def _mean(x) -> float:
    x = np.asarray(x, float)
    return float(x.mean()) if len(x) else float("nan")


def run_gates(strat: Strategy, frames: dict, traded: list[str], phases: pd.Series, costs: Costs,
              cfg: dict, run_id: str, yardstick: pd.DataFrame | None = None) -> dict:
    """frames = the whole research pool (traded coins included). traded = the coins paper trades."""
    g = cfg["research"]["gates"]
    acct = cfg["account"]
    res = {"run_id": run_id, "strategy": strat.id, "name": strat.name, "gates": {}, "skeptic": {},
           "passed": False, "failed_at": None, "pool": sorted(frames), "traded": traded}

    def gate(name, ok, detail):
        res["gates"][name] = {"pass": bool(ok), "detail": detail}
        if not ok and res["failed_at"] is None:
            res["failed_at"] = name
        return ok

    ok1, why1 = strat.gate1_ok()
    gate("1. Reason", ok1, why1)
    if not ok1:
        return res

    cache: dict = {}
    wf = walk_forward(strat, frames, costs, cfg, cache=cache)
    syms = list(frames)
    for vid, (p, t) in wf["by_param"].items():
        register(run_id, strat, p, t, "grid", syms, cfg)
    oos = wf["oos"]
    res["choices"] = wf["choices"]
    res["modal_params"] = wf.get("modal_params")
    res["oos_trades"] = int(len(oos))
    res["span"] = [str(x) for x in wf["span"]] if wf.get("span") else None
    if oos.empty:
        gate("3. Out of sample", False, "no out-of-sample trades: no window had enough training trades")
        res["oos"] = oos
        return res
    r = oos["r"].to_numpy()
    on_traded = oos[oos["symbol"].isin(traded)]
    rt = on_traded["r"].to_numpy()
    res["oos"] = oos
    res["oos_mean_r"] = _mean(r)
    res["oos_total_r"] = float(r.sum())
    res["oos_trades_traded"] = int(len(rt))
    res["oos_mean_r_traded"] = _mean(rt)

    # Gate 2: costs doubled
    r2 = r_with_cost_multiple(oos, g["cost_multiplier"]).to_numpy()
    gate("2. Costs", _mean(r2) > 0,
         f"OOS mean {_mean(r):+.3f}R at 1x costs, {_mean(r2):+.3f}R at {g['cost_multiplier']}x "
         f"(avg cost {oos['cost_r'].mean():.3f}R/trade: fees {oos['fee_r'].mean():.3f}, "
         f"slippage {oos['slip_r'].mean():.3f}, funding {oos['funding_r'].mean():+.3f}; venue {costs.venue})")

    # Gate 3: walk-forward, combined test windows profitable
    wins_pos = sum(1 for c in wf["choices"] if c["test_trades"] and c["test_r"] > 0)
    wins_tot = sum(1 for c in wf["choices"] if c["test_trades"])
    res["window_share_positive"] = wins_pos / wins_tot if wins_tot else 0.0
    gate("3. Out of sample", r.sum() > 0,
         f"{len(wf['windows'])} walk-forward windows (train {cfg['research']['train_months']}m, test "
         f"{cfg['research']['test_months']}m) on {len(frames)} coins. Combined OOS {r.sum():+.1f}R over {len(r)} trades; "
         f"{wins_pos}/{wins_tot} test windows positive")

    # Gate 4: robustness — neighbours, coin by coin, the coins we trade, bull / bear / chop, years
    modal = wf["modal_params"]
    nb = neighbours(strat.grid, modal) or [shift_params(modal, 0.8), shift_params(modal, 1.2)]
    nb_res = []
    for p in nb:
        key = (variant_id(strat.id, p), 1, "base")
        t = cache.get(key)
        if t is None:
            t = run_variant(strat, frames, p, costs)
            register(run_id, strat, p, t, "neighbour", syms, cfg)
        nb_res.append(_mean(t["r"]) if not t.empty else float("nan"))
    nb_share = np.mean([x > 0 for x in nb_res]) if nb_res else 0.0
    coin_res = {sym: _mean(grp["r"]) for sym, grp in oos.groupby("symbol") if len(grp) >= 20}
    coin_share = np.mean([v > 0 for v in coin_res.values()]) if coin_res else None
    traded_ok = len(rt) >= 20 and _mean(rt) > 0
    ph = phases.reindex(pd.to_datetime(oos["signal_time"], utc=True).dt.floor("1D")).fillna("chop").to_numpy()
    phase_res = {}
    for name in ("bull", "bear", "chop"):
        sel = r[ph == name]
        if len(sel) >= g["phase_min_trades"]:
            phase_res[name] = _mean(sel)
    years = pd.to_datetime(oos["signal_time"], utc=True).dt.year.to_numpy()
    year_res = {int(y): _mean(r[years == y]) for y in np.unique(years) if (years == y).sum() >= 10}
    phase_ok = (all(v > g["phase_floor_r"] for v in phase_res.values())
                and (np.mean([v > 0 for v in phase_res.values()]) >= 0.5 if phase_res else False))
    year_ok = np.mean([v > 0 for v in year_res.values()]) >= 0.5 if year_res else False
    coin_ok = coin_share is not None and coin_share >= g["other_coin_pass_share"]
    gate("4. Robustness", nb_share >= g["neighbour_pass_share"] and coin_ok and traded_ok and phase_ok and year_ok,
         f"neighbours positive {nb_share:.0%} ({len(nb_res)} tested); coins positive "
         f"{'n/a' if coin_share is None else f'{coin_share:.0%}'} of {len(coin_res)} with 20+ trades; "
         f"traded coins ({'+'.join(traded)}) {_mean(rt):+.3f}R over {len(rt)} trades; "
         f"phases {json.dumps({k: round(v, 3) for k, v in phase_res.items()})}; "
         f"years {json.dumps({k: round(v, 3) for k, v in year_res.items()})}; "
         f"by coin {json.dumps({k: round(v, 3) for k, v in sorted(coin_res.items())})}")

    # Gate 5: luck check — deflated Sharpe over every variant tried (whole pool), and Monte Carlo
    # drawdown on the trades the paper account would actually take (traded coins, 1% risk each,
    # one bet per direction at a time, the daily cap)
    from .quant import account_view
    taken = account_view(on_traded, acct["max_trades_per_day"],
                         int(round(acct["max_open_risk"] / acct["risk_per_trade"])))["r"].to_numpy()
    base_r = taken if len(taken) >= 20 else (rt if len(rt) >= 20 else r)
    dd = stats.mc_drawdowns(base_r, g["mc_runs"])
    dd95_pct = float(np.percentile(dd, 95)) * acct["risk_per_trade"]
    n_trials, var_sr = trial_stats()
    dsr = stats.deflated_sharpe(r, n_trials, var_sr)
    res["mc_dd95_pct"] = dd95_pct
    res["dsr"] = dsr
    gate("5. Luck check", dd95_pct <= acct["kill_switch_drawdown"] and dsr["dsr"] >= g["dsr_min"],
         f"worst-5% shuffled drawdown {dd95_pct:.1%} of account on the {len(base_r)} trades the account would take (limit "
         f"{acct['kill_switch_drawdown']:.0%}); deflated Sharpe probability {dsr['dsr']:.3f} after {n_trials} "
         f"variants tried (need {g['dsr_min']})")

    # Gate 6: baseline — random entries with the same exits, buy & hold, plain trend-following
    base = random_entry_baseline(oos, frames, costs, wf["windows"], g["random_entry_runs"])
    pct = float(np.percentile(base["means"], g["random_entry_pctile"]))
    res["base_rate"] = base["base_rate"]
    span = wf["span"]
    strat_sh = stats.annual_sharpe(daily_r_series(oos, span).to_numpy() * acct["risk_per_trade"])
    bh_sh = stats.annual_sharpe(buy_hold_daily(frames, span).to_numpy())
    yd_sh = None
    if g.get("beat_trend_yardstick") and yardstick is not None and strat.id != "S00":
        yd = yardstick
        if not yd.empty:
            st_ = pd.to_datetime(yd["signal_time"], utc=True)
            yd = yd[(st_ >= pd.Timestamp(span[0])) & (st_ < pd.Timestamp(span[1]))]
        yd_sh = stats.annual_sharpe(daily_r_series(yd, span).to_numpy() * acct["risk_per_trade"])
    res["sharpe_annual"], res["buyhold_sharpe"], res["yardstick_sharpe"] = strat_sh, bh_sh, yd_sh
    gate("6. Baseline", _mean(r) > pct and strat_sh > bh_sh and (yd_sh is None or strat_sh > yd_sh),
         f"OOS mean {_mean(r):+.3f}R vs random-entry {g['random_entry_pctile']}th pct {pct:+.3f}R; "
         f"annual Sharpe {strat_sh:.2f} vs buy & hold {bh_sh:.2f}"
         + (f" vs plain trend-following {yd_sh:.2f}" if yd_sh is not None else ""))

    # Gate 7: sample size, overall and on the coins we trade
    need = g["min_oos_trades_swing"] if strat.style == "slow_swing" else g["min_oos_trades"]
    need_t = g.get("min_traded_oos_trades", 30)
    gate("7. Sample", len(r) >= need and len(rt) >= need_t,
         f"{len(r)} out-of-sample trades (need {need}); {len(rt)} on the traded coins (need {need_t})")

    if res["failed_at"]:
        return res

    # ---------- Skeptic: try to break it
    sk = cfg["research"]["skeptic"]
    res["skeptic"]["double fees"] = {"pass": _mean(r2) > 0, "detail": f"{_mean(r2):+.3f}R"}
    deep = walk_forward(strat, frames, costs.deeper_limits(sk.get("deeper_limit_mult", 3)), cfg,
                        cache=cache, cache_tag="deep")
    dr = deep["oos"]["r"].to_numpy() if not deep["oos"].empty else np.array([])
    res["skeptic"]["limits need 3x the trade-through"] = {"pass": len(dr) > 0 and _mean(dr) > 0,
                                                        "detail": f"{_mean(dr):+.3f}R over {len(dr)}"}
    late = walk_forward(strat, frames, costs, cfg, delay=sk["late_entry_bars"], cache=cache)
    lr = late["oos"]["r"].to_numpy() if not late["oos"].empty else np.array([])
    res["skeptic"]["entries one bar late"] = {"pass": len(lr) > 0 and _mean(lr) > 0, "detail": f"{_mean(lr):+.3f}R over {len(lr)}"}
    for m in sk["date_shifts_months"]:
        sh = walk_forward(strat, frames, costs, cfg, offset_m=m, cache=cache)
        sr_ = sh["oos"]["r"].to_numpy() if not sh["oos"].empty else np.array([])
        res["skeptic"][f"dates shifted {m}m"] = {"pass": len(sr_) > 0 and _mean(sr_) > 0, "detail": f"{_mean(sr_):+.3f}R over {len(sr_)}"}
    for f in (1 - sk["param_shift"], 1 + sk["param_shift"]):
        p = shift_params(modal, f)
        t = run_variant(strat, frames, p, costs)
        register(run_id, strat, p, t, "skeptic_shift", syms, cfg)
        res["skeptic"][f"params x{f:.1f}"] = {"pass": not t.empty and _mean(t["r"]) > 0,
                                             "detail": f"{_mean(t['r']) if not t.empty else float('nan'):+.3f}R over {len(t)}"}
    trimmed = np.sort(r)[:-sk["remove_best"]] if len(r) > sk["remove_best"] else np.array([])
    res["skeptic"][f"best {sk['remove_best']} removed"] = {"pass": len(trimmed) > 0 and trimmed.mean() > 0,
                                                            "detail": f"{_mean(trimmed):+.3f}R"}
    bad = [k for k, v in res["skeptic"].items() if not v["pass"]]
    if bad:
        res["failed_at"] = f"Skeptic: {bad[0]}"
        return res

    # ---------- survivor statistics for EV cards, fit checks and drift alarms
    gross = oos["r_gross"].to_numpy()
    wins = gross > 0
    res["ev_stats"] = {
        "n": int(len(r)), "wins": int(wins.sum()),
        "avg_win_r": float(gross[wins].mean()) if wins.any() else 0.0,
        "avg_loss_r": float(-gross[~wins].mean()) if (~wins).any() else 0.0,
        "avg_cost_r": float(oos["cost_r"].mean()), "base_rate": base["base_rate"],
        "mean_net_r": _mean(r), "mean_net_r_traded": _mean(rt), "n_traded": int(len(rt)),
        "fit_p10": float(np.nanpercentile(oos["tag_value"], 10)) if oos["tag_value"].notna().any() else None,
        "fit_p90": float(np.nanpercentile(oos["tag_value"], 90)) if oos["tag_value"].notna().any() else None,
        "drift_floor_r": float(np.percentile(stats.bootstrap_sums(base_r, cfg["monitor"]["drift_window"]),
                                             cfg["monitor"]["drift_percentile"])),
        "trades_per_month": float(len(rt) / max(1.0, (pd.Timestamp(span[1]) - pd.Timestamp(span[0])).days / 30.4)),
        "mc_dd95_pct": dd95_pct, "modal_params": modal,
    }
    res["passed"] = True
    return res
