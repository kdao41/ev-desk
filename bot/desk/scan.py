"""Scout (pipeline stage 1): find extremes in funding, open interest, volume, liquidation-style
moves, cross-venue gaps and momentum, and build a candidate card from real past analogs.
A candidate is an observation, not a trade: only strategies that passed the gates can trade."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import reports, stats
from .core import fmt_both, now_utc, paths
from .engine import Costs, Signal, simulate


def analog_card(frames: dict, mask_fn, side: int, cfg: dict, stop_atr=2.0, target_r=2.0, hold=24) -> dict:
    """Past bars where the same condition held, traded with a standard exit, vs random bars."""
    costs = Costs.from_cfg(cfg)
    trades, base = [], []
    rng = np.random.default_rng(5)
    for sym, df in frames.items():
        m = mask_fn(df).fillna(False).to_numpy()
        c, a = df["close"].to_numpy(float), df["atr"].to_numpy(float)
        ids = np.flatnonzero(m & np.isfinite(a))
        mk = lambda i: Signal(int(i), side, "market", c[i], c[i] - side * stop_atr * a[i],  # noqa: E731
                              c[i] + side * target_r * stop_atr * a[i], hold)
        t = simulate(df, [mk(i) for i in ids], costs, symbol=sym)
        if not t.empty:
            trades.append(t)
        pool = np.flatnonzero(np.isfinite(a))[:-hold - 2]
        if len(pool):
            rb = simulate(df, [mk(i) for i in np.sort(rng.choice(pool, size=min(2000, len(pool)), replace=False))], costs, symbol=sym)
            if not rb.empty:
                base.append(rb)
    if not trades:
        return {"n": 0, "confidence": "none"}
    t = pd.concat(trades)
    b = pd.concat(base) if base else t
    g = t["r_gross"].to_numpy()
    wins = g > 0
    base_rate = float((b["r_gross"] > 0).mean())
    p = stats.shrink_rate(int(wins.sum()), len(g), base_rate, cfg["ev"]["shrink_prior_n"])
    aw = float(g[wins].mean()) if wins.any() else 0.0
    al = float(-g[~wins].mean()) if (~wins).any() else 0.0
    cost = float(t["cost_r"].mean())
    return {"n": int(len(g)), "p_raw": float(wins.mean()), "p": p, "base_rate": base_rate, "avg_win": aw,
            "avg_loss": al, "costs": cost, "ev": p * aw - (1 - p) * al - cost,
            "confidence": "low" if len(g) < 100 else ("medium" if len(g) < 300 else "high")}


def run(cfg: dict, live: dict, research: dict, ctx: dict, coinbase_px=None, reason: str = "scheduled") -> str:
    now = now_utc()
    rows, cards = [], []
    rets7 = {s: float(df["close"].iloc[-1] / df["close"].iloc[-169] - 1) for s, df in live.items() if len(df) > 170}
    leader = max(rets7, key=rets7.get) if rets7 else None
    for sym, df in live.items():
        if df.empty:
            continue
        r = df.iloc[-1]
        cx = ctx.get(sym, {})
        fz = float(r.get("funding_z", np.nan))
        oi24 = float(r.get("oi_chg24", np.nan)) if "oi_chg24" in df else np.nan
        vr = float(r.get("vol_ratio", np.nan))
        rr = float(r.get("range_ratio_1h", np.nan))
        move = float((r["close"] - r["open"]) / r["atr"]) if r.get("atr") else np.nan
        bw = 4 * df["close"].rolling(20).std() / df["close"].rolling(20).mean()
        bw_pct = float((bw.iloc[-720:] < bw.iloc[-1]).mean()) if bw.notna().sum() > 100 else np.nan
        gap = np.nan
        if coinbase_px is not None and cx.get("mid"):
            try:
                gap = coinbase_px(sym) / cx["mid"] - 1
            except Exception:  # noqa: BLE001
                gap = np.nan
        rows.append(f"| {sym} | {r.get('regime', '-')} | {fz:+.2f} | {oi24:+.1%} | {vr:.1f}x | {rr:.1f}x | "
                    f"{move:+.1f} | {bw_pct:.0%}{' squeeze' if bw_pct <= 0.10 else ''} | {gap:+.2%} | "
                    f"{rets7.get(sym, np.nan):+.1%} |".replace("nan", "-"))
        # anomalies -> candidate cards from real analogs in the research history
        if research and np.isfinite(fz) and abs(fz) >= 2.0:
            side = -1 if fz > 0 else 1
            c = analog_card(research, lambda d, s=np.sign(fz): (d.get("funding_z", pd.Series(np.nan, index=d.index)) * s) >= 2.0, side, cfg)
            cards.append(reports.candidate_card(sym, "SHORT" if side < 0 else "LONG",
                                                f"funding z-score {fz:+.1f} vs 30 days", c,
                                                "fade fails: price keeps trending with funding for 24h"))
        if research and np.isfinite(move) and abs(move) >= 3.0 and np.isfinite(vr) and vr >= 3.0:
            side = 1 if move < 0 else -1
            c = analog_card(research, lambda d, s=np.sign(move): ((d["close"] - d["open"]) / d["atr"].shift(1) * s >= 3.0)
                            & (d["vol_ratio"] >= 3.0), side, cfg)
            cards.append(reports.candidate_card(sym, "LONG" if side > 0 else "SHORT",
                                                f"{move:+.1f} ATR hourly bar on {vr:.1f}x volume (liquidation-style)", c,
                                                "the flush continues instead of retracing within 24h"))
    lines = [f"# Scan — {fmt_both(now, cfg)} ({reason})", "",
             "Extremes vs each market's own 30-day norm. Cards use real past analogs, standard exit "
             "(2 ATR stop, 2R target, 24h max), win rate shrunk toward the base rate.", "",
             "| market | regime | funding z | OI 24h | volume | 1h range | last bar (ATR) | bandwidth pctile (30d) | Coinbase vs HL | 7d return |",
             "|---|---|---|---|---|---|---|---|---|---|"] + rows
    if leader:
        lines += ["", f"Momentum leader (7d): {leader} {rets7[leader]:+.1%}"]
    lines += ["", "## Candidate cards", ""]
    lines += [f"```\n{c}\n```" for c in cards] or ["No extremes beyond thresholds. Nothing to card."]
    lines += ["", "Candidates are observations. One only becomes a trade after a coded strategy built on it "
              "passes all 7 gates (it then paper-trades under Kevin's standing yes)."]
    text = "\n".join(lines) + "\n"
    (paths().root / "scan.md").write_text(text)
    return text
