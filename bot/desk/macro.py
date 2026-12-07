"""Multi-market trend: time-series momentum across unrelated markets (Moskowitz, Ooi & Pedersen 2012,
"Time series momentum", J. Financial Economics 104(2)), on liquid ETFs, paper only.

Each week, at a Friday close: for every market, the sign of its past-12-month return says long or short;
the size is a volatility target (calm markets like bonds get more weight than wild ones like oil),
so each market contributes similar risk. Orders fill at the next trading day's close (one-bar delay),
pay a turnover cost, and gross exposure above 1x pays financing. No parameters are tuned: lookback,
volatility window and target are the textbook values, so this adds one trial, not a grid.

Its own paper account (bot/state/paper_macro.json), labelled "not validated" until it passes the gates.
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from . import notify
from .core import log_event, log_line, now_utc, paths, read_json, write_json

NAMES = {"SPY": "US stocks", "EFA": "Developed-market stocks", "EEM": "Emerging-market stocks",
         "TLT": "Long US Treasuries", "IEF": "7-10y US Treasuries", "GLD": "Gold", "USO": "Crude oil",
         "DBA": "Agriculture", "UUP": "US dollar", "VNQ": "US real estate"}


# ---------------------------------------------------------------- signal and weights

def target_weights(px: pd.DataFrame, mc: dict) -> pd.DataFrame:
    """Weights decided at each day's close using only data up to that close."""
    lb, vd = mc["lookback_days"], mc["vol_days"]
    logp = np.log(px)
    mom = logp - logp.shift(lb)
    vol = logp.diff().rolling(vd, min_periods=vd).std() * math.sqrt(252)
    vol = vol.clip(lower=mc.get("vol_floor", 0.02))
    live = mom.notna() & vol.notna()
    n = live.sum(axis=1).replace(0, np.nan)
    k = mc["target_vol"] / np.sqrt(n)                     # equal risk; ~target vol if markets were unrelated
    w = np.sign(mom).where(live, 0.0).mul(k, axis=0) / vol
    w = w.where(live, 0.0).fillna(0.0)
    gross = w.abs().sum(axis=1)
    scale = (mc["max_gross"] / gross).clip(upper=1.0).fillna(1.0)
    return w.mul(scale, axis=0)


def rebalance_days(idx: pd.DatetimeIndex) -> pd.Series:
    """The last trading day of each week (normally Friday)."""
    s = pd.Series(idx, index=idx)
    return s.groupby(idx.to_period("W-FRI")).transform("max") == s


# ---------------------------------------------------------------- backtest

def backtest(px: pd.DataFrame, mc: dict, cost_mult: float = 1.0) -> pd.DataFrame:
    """Daily portfolio returns after costs. Decided at a rebalance close, filled at the next close."""
    w_all = target_weights(px, mc)
    reb = rebalance_days(px.index)
    decided = w_all.where(reb, np.nan).ffill().fillna(0.0)        # weights chosen at the latest rebalance
    held = decided.shift(1).fillna(0.0)                           # filled at the next close
    r = px.pct_change().fillna(0.0)
    gross_ret = (held.shift(1).fillna(0.0) * r).sum(axis=1)       # earned from the close after the fill
    turnover = (held - held.shift(1).fillna(0.0)).abs().sum(axis=1)
    cost = turnover * mc["cost_bps"] * cost_mult / 1e4
    fin = (held.abs().sum(axis=1) - 1.0).clip(lower=0) * mc["financing_rate"] / 252
    out = pd.DataFrame({"ret": gross_ret - cost - fin, "gross": held.abs().sum(axis=1), "turnover": turnover,
                        "cost": cost, "financing": fin})
    first = w_all.abs().sum(axis=1).gt(0).idxmax()
    return out.loc[first:]


def _stats(ret: pd.Series) -> dict:
    ret = ret.dropna()
    if len(ret) < 60:
        return {}
    eq = (1 + ret).cumprod()
    yrs = len(ret) / 252
    sd = ret.std() * math.sqrt(252)
    sharpe = ret.mean() * 252 / sd if sd > 0 else 0.0
    return {"years": round(yrs, 1), "cagr": float(eq.iloc[-1] ** (1 / yrs) - 1), "vol": float(sd),
            "sharpe": float(sharpe), "t_stat": float(sharpe * math.sqrt(yrs)),
            "max_dd": float((1 - eq / eq.cummax()).max()), "total": float(eq.iloc[-1] - 1)}


def run_backtest(cfg: dict, px: pd.DataFrame) -> dict:
    mc = cfg["macro"]
    bt = backtest(px, mc)
    bt2 = backtest(px, mc, cost_mult=2.0)
    s, s2 = _stats(bt["ret"]), _stats(bt2["ret"])
    cut = bt.index[int(len(bt) * 0.7)]
    s_late = _stats(bt.loc[cut:, "ret"])
    spy = px["SPY"].pct_change().loc[bt.index].fillna(0.0) if "SPY" in px else None
    sixty = (0.6 * px["SPY"].pct_change() + 0.4 * px["IEF"].pct_change()).loc[bt.index].fillna(0.0) \
        if {"SPY", "IEF"} <= set(px.columns) else None
    by_year = {str(y): float((1 + g).prod() - 1) for y, g in bt["ret"].groupby(bt.index.year)}
    from .gates import trial_stats
    from .stats import deflated_sharpe
    n_trials, _ = trial_stats()
    n_trials += 1
    sr_d = bt["ret"].mean() / bt["ret"].std() if bt["ret"].std() > 0 else 0.0
    try:  # null variance of a per-day Sharpe estimate is about 1/days
        dsr = float(deflated_sharpe(bt["ret"].to_numpy(), n_trials, 1.0 / max(len(bt), 1))["dsr"])
    except Exception:  # noqa: BLE001
        dsr = float("nan")
    gates = {
        "2. Costs": {"pass": s2.get("sharpe", -1) > 0,
                     "detail": f"Sharpe {s.get('sharpe', 0):.2f} at 1x costs, {s2.get('sharpe', 0):.2f} at 2x"},
        "3. Unseen data (last 30%)": {"pass": s_late.get("sharpe", -1) >= 0.3,
                                      "detail": f"Sharpe {s_late.get('sharpe', 0):.2f} since {cut:%Y-%m-%d} (pass >= 0.3)"},
        "5. Significance": {"pass": s.get("t_stat", 0) >= 3.0 or dsr >= 0.95,
                            "detail": f"t = {s.get('t_stat', 0):.2f} (pass >= 3), deflated Sharpe {dsr:.2f} over "
                                      f"{n_trials} trials (pass >= 0.95)"},
    }
    passed = all(g["pass"] for g in gates.values())
    bid = f"BT-{now_utc():%Y%m%d}-M01-1"
    res = {"backtest_id": bid, "name": "Multi-market trend (ETFs)", "markets": list(px.columns),
           "from": f"{bt.index[0]:%Y-%m-%d}", "to": f"{bt.index[-1]:%Y-%m-%d}", "stats": s, "stats_2x_costs": s2,
           "stats_last_30pct": s_late, "spy": _stats(spy) if spy is not None else {},
           "sixty_forty": _stats(sixty) if sixty is not None else {}, "by_year": by_year,
           "avg_gross": float(bt["gross"].mean()), "avg_weekly_turnover": float(bt["turnover"].sum() / (len(bt) / 5)),
           "gates": gates, "passed": passed, "per_day_sharpe": float(sr_d), "n_trials": n_trials,
           "params": {k: mc[k] for k in ("lookback_days", "vol_days", "target_vol", "max_gross", "cost_bps", "financing_rate")},
           "ran": now_utc().isoformat(timespec="seconds")}
    folder = paths().backtests / bid
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "summary.json").write_text(json.dumps(res, indent=1, default=float))
    bt.to_csv(folder / "daily.csv")
    lines = [f"# {bid}: multi-market trend on {len(px.columns)} ETFs, {res['from']} to {res['to']}", "",
             f"**{'PASS' if passed else 'NOT VALIDATED'}** (paper experiment either way).", "",
             "| | trend | SPY | 60/40 |", "|---|---|---|---|"]
    for key, label, fmt in (("cagr", "yearly return", "{:+.1%}"), ("vol", "volatility", "{:.1%}"),
                            ("sharpe", "Sharpe", "{:.2f}"), ("max_dd", "worst drawdown", "{:.1%}")):
        lines.append(f"| {label} | " + " | ".join(fmt.format(d.get(key, float('nan'))) if d else "-"
                                                for d in (s, res["spy"], res["sixty_forty"])) + " |")
    lines += ["", "| gate | pass | detail |", "|---|---|---|"]
    lines += [f"| {k} | {'yes' if g['pass'] else 'no'} | {g['detail']} |" for k, g in gates.items()]
    lines += ["", "By year: " + ", ".join(f"{y} {v:+.1%}" for y, v in by_year.items())]
    (folder / "report.md").write_text("\n".join(lines) + "\n")
    write_json(paths().state / "macro_backtest.json", {"backtest_id": bid, "ran": res["ran"]})
    log_line(f"macro backtest {bid}: Sharpe {s.get('sharpe', 0):.2f}, CAGR {s.get('cagr', 0):+.1%}, "
             f"max DD {s.get('max_dd', 0):.1%}, passed {passed}")
    return res


def latest_backtest() -> dict | None:
    st = read_json(paths().state / "macro_backtest.json", {})
    f = paths().backtests / st.get("backtest_id", "-") / "summary.json"
    return json.loads(f.read_text()) if f.exists() else None


# ---------------------------------------------------------------- paper account

class MacroAccount:
    def __init__(self, cfg: dict):
        self.cfg, self.mc = cfg, cfg["macro"]
        self.path = paths().state / "paper_macro.json"
        cap = self.mc["capital"]
        self.s = read_json(self.path, {"mode": "PAPER", "capital": cap, "equity": cap, "equity_high": cap,
                                       "weights": {}, "pending": None, "last_date": None, "curve": [],
                                       "rebalances": [], "created": now_utc().isoformat(timespec="seconds")})
        self.messages: list[str] = []

    def save(self) -> None:
        write_json(self.path, self.s)

    def step(self, px: pd.DataFrame) -> None:
        """Process every new daily close since the last one seen."""
        px = px.dropna(how="all")
        if px.empty:
            return
        w_all = target_weights(px, self.mc)
        reb = rebalance_days(px.index)
        last = self.s["last_date"]
        if last is None:  # first run: start today, place the first portfolio at the next close
            d = px.index[-1]
            self.s.update(last_date=f"{d:%Y-%m-%d}", day_equity=self.s["equity"])
            self._decide(d, w_all.loc[d])
            self.s["curve"].append([f"{d:%Y-%m-%d}", round(self.s["equity"], 2)])
            return
        new = px.index[px.index > pd.Timestamp(last)]
        r = px.pct_change()
        for d in new:
            held = self.s["weights"]
            day_r = sum(w * float(r.at[d, m]) for m, w in held.items() if m in r and pd.notna(r.at[d, m]))
            gross = sum(abs(w) for w in held.values())
            fin = max(0.0, gross - 1.0) * self.mc["financing_rate"] / 252
            self.s["day_equity"] = self.s["equity"]
            self.s["equity"] *= (1 + day_r - fin)
            if self.s["pending"]:
                self._fill(d)
            if bool(reb.get(d, False)):
                self._decide(d, w_all.loc[d])
            self.s["equity_high"] = max(self.s["equity_high"], self.s["equity"])
            self.s["last_date"] = f"{d:%Y-%m-%d}"
            self.s["curve"].append([f"{d:%Y-%m-%d}", round(self.s["equity"], 2)])
        self.s["curve"] = self.s["curve"][-1500:]

    def _decide(self, d, w: pd.Series) -> None:
        self.s["pending"] = {"decided": f"{d:%Y-%m-%d}", "weights": {m: round(float(x), 4) for m, x in w.items() if abs(x) > 1e-4}}

    def _fill(self, d) -> None:
        p = self.s["pending"]
        old, new = self.s["weights"], p["weights"]
        turnover = sum(abs(new.get(m, 0.0) - old.get(m, 0.0)) for m in set(old) | set(new))
        cost = turnover * self.mc["cost_bps"] / 1e4 * self.s["equity"]
        self.s["equity"] -= cost
        self.s["weights"] = new
        self.s["pending"] = None
        rec = {"decided": p["decided"], "filled": f"{d:%Y-%m-%d}", "weights": new, "turnover": round(turnover, 3),
               "cost": round(cost, 2), "equity": round(self.s["equity"], 2)}
        self.s["rebalances"] = (self.s["rebalances"] + [rec])[-60:]
        log_event("order", f"[macro] rebalance filled {d:%Y-%m-%d}: turnover {turnover:.2f}, cost ${cost:.2f}", "", "M01")
        legs = sorted(new.items(), key=lambda x: -abs(x[1]))
        self.messages.append(
            "[MULTI-MARKET TREND, not validated] Weekly rebalance filled at the " + f"{d:%b %d} close.\n"
            + "\n".join(f"{'LONG ' if w > 0 else 'SHORT'} {m:4s} {abs(w):5.0%}  {NAMES.get(m, '')}" for m, w in legs)
            + f"\ngross {sum(abs(w) for w in new.values()):.2f}x, turnover {turnover:.2f}, cost ${cost:.2f}, "
            f"equity ${self.s['equity']:,.2f} (started ${self.s['capital']:,.0f})\nMODE: PAPER")


def hourly(cfg: dict) -> list[str]:
    """Called every hour: refresh ETF prices (every few hours), process new closes, backtest weekly."""
    mc = cfg.get("macro") or {}
    if not mc.get("enabled"):
        return []
    from .data import etf
    status = etf.refresh(mc["markets"], max_age_hours=mc.get("refresh_hours", 4))
    failed = {k: v for k, v in status.items() if str(v).startswith("failed")}
    px = etf.load(mc["markets"])
    if px.empty or len(px.columns) < max(3, len(mc["markets"]) // 2):
        return [f"multi-market trend: price download failed for {len(failed)} of {len(mc['markets'])} ETFs "
                f"({'; '.join(f'{k} {v}' for k, v in list(failed.items())[:3])})"] if failed else []
    px = px.ffill(limit=3)
    bt = latest_backtest()
    if bt is None or (now_utc() - pd.Timestamp(bt["ran"]).to_pydatetime()).days >= 7:
        res = run_backtest(cfg, px)
        s = res["stats"]
        notify.send("research", f"Multi-market trend backtest ({res['from']} to {res['to']}, {len(px.columns)} ETFs, "
                                f"after costs): {s.get('cagr', 0):+.1%} a year, Sharpe {s.get('sharpe', 0):.2f}, worst "
                                f"drawdown {s.get('max_dd', 0):.0%}. SPY: Sharpe {res['spy'].get('sharpe', 0):.2f}. "
                                f"{'Passed' if res['passed'] else 'Not validated'}: "
                                + "; ".join(f"{k} {'ok' if g['pass'] else 'FAIL'}" for k, g in res["gates"].items())
                                + ". It paper-trades either way, labelled.")
    acct = MacroAccount(cfg)
    acct.step(px)
    acct.save()
    for m in acct.messages:
        notify.send("tickets", m)
    return [f"multi-market trend: {k} {v}" for k, v in failed.items()] if len(failed) > 2 else []


def dashboard_section(cfg: dict) -> dict | None:
    mc = cfg.get("macro") or {}
    if not mc.get("enabled"):
        return None
    s = read_json(paths().state / "paper_macro.json", {})
    bt = latest_backtest()
    if not s and not bt:
        from .data.etf import has_key
        return {"status": "Waiting for ETF prices: add a free Tiingo API key as the TIINGO_API_KEY repository secret "
                          "(see README)." if not has_key() else "Waiting for the first ETF price download."}
    w = (s or {}).get("weights", {})
    eq = (s or {}).get("equity")
    return {"capital": mc["capital"], "equity": eq, "day_pnl": (eq - s.get("day_equity", eq)) if eq else None,
            "drawdown": (1 - eq / s["equity_high"]) if eq and s.get("equity_high") else 0,
            "last_date": s.get("last_date"),
            "positions": [{"market": m, "name": NAMES.get(m, m), "side": "LONG" if x > 0 else "SHORT", "weight": x}
                          for m, x in sorted(w.items(), key=lambda kv: -abs(kv[1]))],
            "pending": (s or {}).get("pending"), "rebalances": (s or {}).get("rebalances", [])[-10:],
            "curve": (s or {}).get("curve", [])[-400:],
            "backtest": None if not bt else {k: bt[k] for k in ("backtest_id", "from", "to", "stats", "spy", "sixty_forty",
                                                                    "gates", "passed", "by_year")}}
