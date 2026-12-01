"""Candidate cards (section 4) and the 0-10 score (section 7) for a live setup."""
from __future__ import annotations

import math

import numpy as np

from . import stats
from .core import paths, read_json


def calibration_factor(p: float) -> float:
    """Overconfidence rule (section 12): a bucket that ran 8+ points hot gets pulled toward the base rate."""
    cal = read_json(paths().state / "calibration.json", {})
    for key, f in cal.get("bucket_shrink", {}).items():
        lo, hi = (float(x) for x in key.split("-"))
        if lo <= p < hi:
            return float(f)
    return 1.0


def ev_card(rec: dict, cfg: dict) -> dict:
    """EV in R = P(win) x avg win - P(loss) x avg loss - costs, from real out-of-sample analogs."""
    e = rec.get("ev_stats") or {}
    n = int(e.get("n", 0))
    if n == 0:
        return {"n": 0, "ev": float("nan"), "p": float("nan"), "confidence": "none"}
    base = float(e.get("base_rate", 0.5))
    p_raw = e["wins"] / n
    p = stats.shrink_rate(e["wins"], n, base, cfg["ev"]["shrink_prior_n"])
    f = calibration_factor(p)
    p_adj = base + (p - base) * f
    ev = p_adj * e["avg_win_r"] - (1 - p_adj) * e["avg_loss_r"] - e["avg_cost_r"]
    conf = "low" if n < 100 else ("medium" if n < 300 else "high")
    return {"n": n, "p_raw": p_raw, "p": p_adj, "base_rate": base, "calibration_factor": f,
            "avg_win": e["avg_win_r"], "avg_loss": e["avg_loss_r"], "costs": e["avg_cost_r"],
            "ev": ev, "confidence": conf}


def score(rec: dict, strat, regime: str, regime_days: int, tag_value: float, signal, atr_now: float,
          notional: float, day_volume: float, spread: float, cfg: dict) -> dict:
    gates = rec.get("gates_summary", {})
    need = cfg["research"]["gates"]["min_oos_trades_swing" if strat.style == "slow_swing" else "min_oos_trades"]
    n = (rec.get("ev_stats") or {}).get("n", 0)
    ev_pts = [("passed all 7 gates and the Skeptic", rec.get("passed_all", False)),
              (f"OOS trades {n} >= 2x the {need} minimum", n >= 2 * need),
              ("70%+ of test windows positive", gates.get("window_share_positive", 0) >= 0.7),
              ("deflated Sharpe probability >= 0.99", gates.get("dsr", 0) >= 0.99)]
    e = rec.get("ev_stats") or {}
    lo, hi = e.get("fit_p10"), e.get("fit_p90")
    in_dist = lo is not None and hi is not None and math.isfinite(tag_value) and lo <= tag_value <= hi
    fit_pts = [(f"today's regime '{regime}' is one it was built for", strat.in_regime(regime)),
               (f"regime stable {regime_days} days (>= {cfg['regime']['stable_days_for_fit']})",
                regime_days >= cfg["regime"]["stable_days_for_fit"]),
               ("setup inside the 10th-90th percentile of tested setups", in_dist)]
    dist = abs(signal.entry - signal.stop)
    rr = abs(signal.target - signal.entry) / dist if signal.target is not None and dist > 0 else 0.0
    stop_atr = dist / atr_now if atr_now and atr_now > 0 else float("nan")
    liq_ok = (day_volume > 0 and notional <= 0.005 * day_volume
              and (not math.isfinite(spread) or spread <= 0.001))
    q_pts = [(f"reward:risk {rr:.1f} >= 2", rr >= 2.0),
             (f"clean stop ({stop_atr:.1f} ATR, inside 0.5-3.0)", 0.5 <= stop_atr <= 3.0),
             ("enough liquidity (size <= 0.5% of 24h volume, spread <= 0.1%)", liq_ok)]
    ev_s, fit_s, q_s = (sum(1 for _, ok in pts if ok) for pts in (ev_pts, fit_pts, q_pts))
    return {"total": ev_s + fit_s + q_s, "evidence": ev_s, "fit": fit_s, "quality": q_s,
            "regime_match": strat.in_regime(regime), "rr": rr,
            "detail": {"evidence": ev_pts, "fit": fit_pts, "quality": q_pts}}
