"""Exchange rounding, position sizing and portfolio limits (sections 8, 12 and 14)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .stats import kelly_r

MAX_DECIMALS_PERP = 6  # Hyperliquid: prices <= 5 significant figures and <= 6 - szDecimals decimals


def round_price(px: float, sz_decimals: int, direction: str = "nearest") -> float:
    """Valid Hyperliquid perp price. direction: nearest / up / down."""
    if px <= 0 or not math.isfinite(px):
        return px
    if px >= 1e5 and float(px).is_integer():
        return float(px)
    max_dec = max(0, MAX_DECIMALS_PERP - sz_decimals)
    sig_dec = max(0, 5 - int(math.floor(math.log10(abs(px)))) - 1)
    dec = min(max_dec, sig_dec)
    q = 10 ** dec
    f = {"nearest": round, "up": math.ceil, "down": math.floor}[direction]
    out = f(px * q) / q
    if out >= 1e5:  # 5 significant figures above 100,000 means whole numbers
        out = float({"nearest": round, "up": math.ceil, "down": math.floor}[direction](px))
    return out


def round_size_down(sz: float, sz_decimals: int) -> float:
    q = 10 ** sz_decimals
    return math.floor(sz * q) / q


def risk_fraction(cfg: dict, p_win: float, avg_win_r: float, avg_loss_r: float,
                  volatile: bool, half_size: bool) -> tuple[float, dict]:
    """Fractional Kelly, never above the risk-per-trade cap; halved in high volatility and after events."""
    a = cfg["account"]
    k = kelly_r(p_win, avg_win_r, avg_loss_r)
    frac = min(a["risk_per_trade"], a["kelly_fraction"] * k)
    why = {"kelly_full": round(k, 4), "kelly_capped": round(frac, 4)}
    if volatile:
        frac *= 0.5
        why["volatile_half"] = True
    if half_size:
        frac *= cfg["events"]["post_event_size"]
        why["post_event_half"] = True
    return max(0.0, frac), why


def size_order(cfg: dict, equity: float, entry: float, stop: float, frac: float,
               sz_decimals: int) -> tuple[float, float, str]:
    """size = (equity x risk) / distance to stop, capped by max leverage. Returns (size, risk_usd, note)."""
    dist = abs(entry - stop)
    if dist <= 0:
        return 0.0, 0.0, "zero stop distance"
    risk_usd = equity * frac
    size = risk_usd / dist
    cap = cfg["account"]["max_leverage"] * equity / entry
    note = ""
    if size > cap:
        size, note = cap, f"capped by {cfg['account']['max_leverage']}x leverage"
    size = round_size_down(size, sz_decimals)
    if size * entry < cfg["account"]["min_order_value_usd"]:
        return 0.0, 0.0, "below minimum order value"
    return size, size * dist, note


def correlations(frames: dict[str, pd.DataFrame], lookback: int) -> pd.DataFrame:
    rets = {s: df["close"].pct_change().iloc[-lookback:] for s, df in frames.items()}
    return pd.DataFrame(rets).corr()


def open_risk_check(cfg: dict, equity: float, new_symbol: str, new_side: int, new_risk: float,
                    book: list[dict], corr: pd.DataFrame) -> tuple[float, str]:
    """Positions that move together count as one bet. Returns allowed risk for the new trade."""
    a = cfg["account"]
    total = sum(x["risk_usd"] for x in book)
    room_total = a["max_open_risk"] * equity - total
    cluster = 0.0
    for x in book:
        c = 1.0 if x["symbol"] == new_symbol else float(corr.get(new_symbol, {}).get(x["symbol"], 0.0)) \
            if new_symbol in corr and x["symbol"] in corr else 0.0
        if c * x["side"] * new_side > a["correlation_threshold"]:
            cluster += x["risk_usd"]
    room_cluster = a["risk_per_trade"] * equity - cluster
    allowed = max(0.0, min(new_risk, room_total, room_cluster))
    why = ""
    if allowed < new_risk:
        why = (f"reduced: open risk {total:.0f} of {a['max_open_risk'] * equity:.0f}, "
               f"correlated cluster {cluster:.0f} of {a['risk_per_trade'] * equity:.0f}")
    return allowed, why
