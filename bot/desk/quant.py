"""Backtests and walk-forward testing (pipeline stage 4, Gate 3). Everything is net of fees,
spread/slippage and funding unless a column says gross."""
from __future__ import annotations

from collections import Counter
from datetime import datetime

import numpy as np
import pandas as pd

from .core import UTC, month_add
from .engine import Costs, Signal, simulate
from .stats import t_stat
from .strategies.base import Strategy, variant_id


def run_variant(strat: Strategy, frames: dict[str, pd.DataFrame], params: dict, costs: Costs,
                delay: int = 1, expiry: int = 3) -> pd.DataFrame:
    parts = []
    for sym, df in frames.items():
        sigs = strat.signals(df, params)
        t = simulate(df, sigs, costs, delay=delay, expiry=expiry, symbol=sym, strategy=strat.id)
        if not t.empty:
            atr_at = df["atr"].reindex(t["signal_time"]).to_numpy(float)
            t["stop_atr"] = t["risk_per_unit"].to_numpy(float) / atr_at
            t["target_r_plan"] = np.where(t["target"].notna(),
                                          (t["target"] - t["entry_px"]).abs() / t["risk_per_unit"], np.nan)
            parts.append(t)
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["variant"] = variant_id(strat.id, params)
    return out.sort_values("signal_time").reset_index(drop=True)


def first_valid_time(frames: dict[str, pd.DataFrame]) -> datetime | None:
    ts = []
    for df in frames.values():
        ok = df.index[(df["regime"] != "unknown") & df["atr"].notna()]
        if len(ok):
            ts.append(ok[0])
    return max(ts).to_pydatetime() if ts else None


def last_time(frames: dict[str, pd.DataFrame]) -> datetime:
    return max(df.index[-1] for df in frames.values()).to_pydatetime()


def make_windows(start: datetime, end: datetime, train_m: int, test_m: int, offset_m: int = 0):
    s = month_add(start.replace(day=1, hour=0, minute=0, second=0, microsecond=0), 1 + offset_m)
    wins = []
    while True:
        tr0, tr1 = s, month_add(s, train_m)
        te0, te1 = tr1, month_add(tr1, test_m)
        if te0 >= end:
            break
        if te1 > end:
            if (end - te0).days < 28:  # a stub shorter than a month is not a test window
                break
            te1 = end
        wins.append((tr0, tr1, te0, te1))
        s = month_add(s, test_m)
    return wins


def _slice(t: pd.DataFrame, a, b) -> pd.DataFrame:
    if t.empty:
        return t
    st = pd.to_datetime(t["signal_time"], utc=True)
    return t[(st >= pd.Timestamp(a)) & (st < pd.Timestamp(b))]


def walk_forward(strat: Strategy, frames: dict[str, pd.DataFrame], costs: Costs, cfg: dict,
                 delay: int = 1, offset_m: int = 0, params_list: list[dict] | None = None,
                 cache: dict | None = None, cache_tag: str = "base") -> dict:
    rc = cfg["research"]
    params_list = params_list or strat.variants()
    cache = {} if cache is None else cache
    by_param = {}
    for p in params_list:
        key = (variant_id(strat.id, p), delay, cache_tag)
        if key not in cache:
            cache[key] = run_variant(strat, frames, p, costs, delay=delay,
                                     expiry=cfg["execution"]["limit_expiry_bars"])
        by_param[variant_id(strat.id, p)] = (p, cache[key])
    start = first_valid_time(frames)
    if start is None:
        return {"oos": pd.DataFrame(), "windows": [], "choices": [], "by_param": by_param}
    wins = make_windows(start, last_time(frames), rc["train_months"], rc["test_months"], offset_m)
    oos_parts, choices = [], []
    for w, (tr0, tr1, te0, te1) in enumerate(wins):
        best, best_score = None, -np.inf
        for vid, (p, t) in by_param.items():
            tr = _slice(t, tr0, tr1)
            if len(tr) < rc["min_train_trades"]:
                continue
            sc = t_stat(tr["r"].to_numpy())
            if sc > best_score:
                best, best_score = vid, sc
        if best is None:
            choices.append({"window": w, "train": f"{tr0:%Y-%m}..{tr1:%Y-%m}", "test": f"{te0:%Y-%m}..{te1:%Y-%m}",
                            "variant": None, "train_t": None, "test_trades": 0, "test_r": 0.0})
            continue
        te = _slice(by_param[best][1], te0, te1).copy()
        te["window"] = w
        oos_parts.append(te)
        choices.append({"window": w, "train": f"{tr0:%Y-%m}..{tr1:%Y-%m}", "test": f"{te0:%Y-%m}..{te1:%Y-%m}",
                        "variant": best, "params": by_param[best][0], "train_t": round(best_score, 2),
                        "test_trades": len(te), "test_r": round(float(te["r"].sum()), 2)})
    oos = pd.concat(oos_parts, ignore_index=True) if oos_parts else pd.DataFrame()
    picked = [c["variant"] for c in choices if c.get("variant")]
    modal = Counter(picked).most_common(1)[0][0] if picked else None
    return {"oos": oos, "windows": wins, "choices": choices, "by_param": by_param,
            "modal_variant": modal, "modal_params": by_param[modal][0] if modal else None,
            "span": (wins[0][2], wins[-1][3]) if wins else None}


def random_entry_baseline(oos: pd.DataFrame, frames: dict[str, pd.DataFrame], costs: Costs,
                          windows: list, runs: int, seed: int = 3) -> dict:
    """Random entry bars with the same sides, stop distance (in ATR), target and max hold."""
    rng = np.random.default_rng(seed)
    means, winrates = [], []
    if oos.empty:
        return {"means": np.array([0.0]), "base_rate": 0.5}
    for _ in range(runs):
        all_r = []
        for (sym, w), grp in oos.groupby(["symbol", "window"]):
            df = frames[sym]
            te0, te1 = windows[int(w)][2], windows[int(w)][3]
            pos = np.flatnonzero((df.index >= pd.Timestamp(te0)) & (df.index < pd.Timestamp(te1))
                                 & df["atr"].notna().to_numpy())
            if len(pos) < 2:
                continue
            picks = np.sort(rng.choice(pos[:-1], size=min(len(grp), len(pos) - 1), replace=False))
            c = df["close"].to_numpy(float)
            a = df["atr"].to_numpy(float)
            g = grp.reset_index(drop=True)
            sigs = []
            for k, i in enumerate(picks):
                row = g.iloc[k % len(g)]
                side = int(row["side"])
                k_atr = float(row.get("stop_atr", 2.0)) if np.isfinite(row.get("stop_atr", np.nan)) else 2.0
                tr = float(row.get("target_r_plan", 2.0)) if np.isfinite(row.get("target_r_plan", np.nan)) else 2.0
                mh = int(row.get("max_hold", 48)) if np.isfinite(row.get("max_hold", np.nan)) else 48
                stop = c[i] - side * k_atr * a[i]
                sigs.append(Signal(int(i), side, "market", c[i], stop, c[i] + side * tr * k_atr * a[i], mh))
            t = simulate(df, sigs, costs, delay=1, expiry=1, symbol=sym)
            if not t.empty:
                all_r.append(t)
        if all_r:
            tt = pd.concat(all_r)
            means.append(float(tt["r"].mean()))
            winrates.append(float((tt["r_gross"] > 0).mean()))
    return {"means": np.array(means) if means else np.array([0.0]),
            "base_rate": float(np.mean(winrates)) if winrates else 0.5}


def account_view(trades: pd.DataFrame, max_per_day: int = 3, max_open: int = 3,
                 one_per_direction: bool = True) -> pd.DataFrame:
    """The trades the paper account would actually have taken, for drawdown checks on many coins.
    Crypto coins mostly move together (correlation above 0.7), and the account counts correlated
    same-direction positions as one 1% bet, so a signal is skipped while a same-direction trade is
    open on any traded coin. Also at most `max_per_day` entries per UTC day and `max_open` at once."""
    if trades.empty:
        return trades
    t = trades.sort_values("entry_time")
    entry = pd.to_datetime(t["entry_time"], utc=True)
    exit_ = pd.to_datetime(t["exit_time"], utc=True)
    keep, open_ = [], []          # open_: (exit_time, side)
    per_day: dict = {}
    for i, (en, ex, side) in enumerate(zip(entry, exit_, t["side"].to_numpy())):
        open_ = [(x, s) for x, s in open_ if x > en]
        day = en.floor("1D")
        if per_day.get(day, 0) >= max_per_day or len(open_) >= max_open or \
                (one_per_direction and any(s == side for _, s in open_)):
            continue
        keep.append(i)
        open_.append((ex, side))
        per_day[day] = per_day.get(day, 0) + 1
    return t.iloc[keep]


def daily_r_series(trades: pd.DataFrame, span) -> pd.Series:
    days = pd.date_range(pd.Timestamp(span[0]).floor("1D"), pd.Timestamp(span[1]).floor("1D"),
                         freq="1D", tz=UTC)
    if trades.empty:
        return pd.Series(0.0, index=days)
    ex = pd.to_datetime(trades["exit_time"], utc=True).dt.floor("1D")
    s = trades.groupby(ex)["r"].sum()
    return s.reindex(days, fill_value=0.0)


def buy_hold_daily(frames: dict[str, pd.DataFrame], span) -> pd.Series:
    rets = []
    for df in frames.values():
        d = df["close"].resample("1D").last()
        d = d[(d.index >= pd.Timestamp(span[0]).floor("1D")) & (d.index <= pd.Timestamp(span[1]))]
        rets.append(d.pct_change().dropna())
    if not rets:
        return pd.Series(dtype=float)
    return pd.concat(rets, axis=1).mean(axis=1)
