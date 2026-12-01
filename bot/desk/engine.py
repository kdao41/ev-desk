"""The one fill engine. Backtests, the Skeptic, analog cards and the paper bot all use these
functions, so paper fills and backtest fills follow exactly the same rules (section 8).

Rules encoded here:
  * A signal comes from a closed bar. The order is live from the next bar (1-bar delay).
  * A resting limit order (entry or take-profit target) fills only when price trades THROUGH it by
    a buffer (`limit_through`), at the limit price, never better. Touching it is not a fill: fills
    that only just happen are the ones adverse selection makes worst.
  * Limit entries and take-profit targets pay the maker fee; market entries, stops and time exits
    pay the taker fee plus slippage.
  * If the bar opens beyond the stop, the setup is invalid and the order is cancelled.
  * Every position has its stop from the bar it fills on. If that bar also touched the stop,
    the trade is stopped on that bar (we never assume the good path inside a bar).
  * Stops fill at the next available price: a gap fills at the open, which can be worse.
  * If stop and target are both inside one bar, the stop wins.
  * Funding is charged for every funding timestamp the position is held through.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd


@dataclass
class Costs:
    fee_taker: float = 0.00045
    fee_maker: float = 0.00015
    slip_market: float = 0.0002
    slip_stop: float = 0.0005
    limit_through: float = 0.0003
    include_funding: bool = True
    venue: str = "hyperliquid"

    @classmethod
    def from_cfg(cls, cfg: dict) -> "Costs":
        c = cfg["costs"]
        v = c["venues"][c["venue"]]
        return cls(fee_taker=v["taker"], fee_maker=v["maker"], slip_market=c["slippage_market"],
                   slip_stop=c["slippage_stop"], limit_through=c.get("limit_through", 0.0),
                   include_funding=c.get("include_funding", True), venue=c["venue"])

    def for_symbol(self, slip_mult: float = 1.0) -> "Costs":
        """Smaller coins have wider spreads: scale slippage, keep fees."""
        if slip_mult == 1.0:
            return self
        return replace(self, slip_market=self.slip_market * slip_mult, slip_stop=self.slip_stop * slip_mult)

    def deeper_limits(self, mult: float) -> "Costs":
        return replace(self, limit_through=self.limit_through * mult)


@dataclass
class Signal:
    i: int              # index of the closed signal bar
    side: int           # +1 long, -1 short
    kind: str           # "limit" or "market"
    entry: float        # limit price, or reference price for a market order
    stop: float
    target: float | None
    max_hold: int       # bars after the fill bar
    tag: dict = field(default_factory=dict)

    def valid(self) -> bool:
        if not np.isfinite(self.entry) or not np.isfinite(self.stop):
            return False
        if self.side > 0 and not self.stop < self.entry:
            return False
        if self.side < 0 and not self.stop > self.entry:
            return False
        if self.target is not None:
            if not np.isfinite(self.target):
                return False
            if self.side > 0 and not self.target > self.entry:
                return False
            if self.side < 0 and not self.target < self.entry:
                return False
        return True


def try_fill(side: int, kind: str, limit_px: float, stop: float,
             o: float, h: float, l: float, costs: Costs):
    """Return (raw_fill_price, slippage_amount, is_maker), None (not filled) or "invalid"."""
    if (side > 0 and o <= stop) or (side < 0 and o >= stop):
        return "invalid"
    if kind == "market":
        return (o, o * costs.slip_market, False)
    if side > 0:
        return (limit_px, 0.0, True) if l < limit_px * (1 - costs.limit_through) else None
    return (limit_px, 0.0, True) if h > limit_px * (1 + costs.limit_through) else None


def check_exit(side: int, stop: float, target: float | None, o: float, h: float, l: float,
               c: float, fill_bar: bool, held: int, max_hold: int, costs: Costs):
    """Return (raw_exit_price, slippage_amount, reason) or None. reason "target" is a maker fill."""
    buf = costs.limit_through
    if side > 0:
        if not fill_bar and o <= stop:
            return (o, o * costs.slip_stop, "stop_gap")
        if l <= stop:
            return (stop, stop * costs.slip_stop, "stop")
        if target is not None and not fill_bar and (o > target * (1 + buf) or h > target * (1 + buf)):
            return (target, 0.0, "target")
    else:
        if not fill_bar and o >= stop:
            return (o, o * costs.slip_stop, "stop_gap")
        if h >= stop:
            return (stop, stop * costs.slip_stop, "stop")
        if target is not None and not fill_bar and (o < target * (1 - buf) or l < target * (1 - buf)):
            return (target, 0.0, "target")
    if held >= max_hold:
        return (c, c * costs.slip_market, "time")
    return None


def fee_rates(costs: Costs, entry_maker: bool, exit_reason: str) -> tuple[float, float]:
    return (costs.fee_maker if entry_maker else costs.fee_taker,
            costs.fee_maker if exit_reason == "target" else costs.fee_taker)


def r_parts(side: int, entry: float, stop: float, exit_px: float, entry_slip: float,
            exit_slip: float, funding_per_unit: float, fee_in: float, fee_out: float) -> dict:
    risk = abs(entry - stop)
    r_gross = side * (exit_px - entry) / risk
    fee_r = (fee_in * entry + fee_out * exit_px) / risk
    slip_r = (entry_slip + exit_slip) / risk
    funding_r = funding_per_unit / risk
    cost_r = fee_r + slip_r + funding_r
    return {"risk_per_unit": risk, "r_gross": r_gross, "fee_r": fee_r, "slip_r": slip_r,
            "funding_r": funding_r, "cost_r": cost_r, "r": r_gross - cost_r}


def r_with_cost_multiple(trades: pd.DataFrame, m: float) -> pd.Series:
    """R after multiplying every cost by m. Funding income is not multiplied (that would flatter)."""
    if trades.empty:
        return pd.Series(dtype=float)
    fund = trades["funding_r"]
    fund_m = np.where(fund > 0, fund * m, fund)
    return trades["r_gross"] - m * (trades["fee_r"] + trades["slip_r"]) - fund_m


TRADE_COLS = ["symbol", "strategy", "side", "kind", "signal_time", "entry_time", "entry_px", "stop",
              "target", "exit_time", "exit_px", "exit_reason", "bars_held", "risk_per_unit",
              "r_gross", "fee_r", "slip_r", "funding_r", "cost_r", "r", "tag_value", "max_hold"]

_ARRAYS: dict = {}


def arrays(df: pd.DataFrame) -> dict:
    """Plain Python lists of a frame's prices, cached per frame (simulate is called thousands of times)."""
    key = id(df)
    hit = _ARRAYS.get(key)
    if hit is not None and hit["n"] == len(df) and hit["ref"] is df:
        return hit
    a = {"n": len(df), "ref": df, "idx": df.index,
         "o": df["open"].to_numpy(float).tolist(), "h": df["high"].to_numpy(float).tolist(),
         "l": df["low"].to_numpy(float).tolist(), "c": df["close"].to_numpy(float).tolist(),
         "f": (df["funding"].fillna(0.0).to_numpy(float).tolist() if "funding" in df else [0.0] * len(df))}
    if len(_ARRAYS) > 64:
        _ARRAYS.clear()
    _ARRAYS[key] = a
    return a


def clear_cache() -> None:
    _ARRAYS.clear()


def simulate(df: pd.DataFrame, signals: list[Signal], costs: Costs, delay: int = 1,
             expiry: int = 3, symbol: str = "", strategy: str = "") -> pd.DataFrame:
    """Run signals through the fill rules. One position or pending order at a time per call."""
    if not signals:
        return pd.DataFrame(columns=TRADE_COLS)
    costs = costs.for_symbol(float(df.attrs.get("slip_mult", 1.0)))
    A = arrays(df)
    idx, o, h, l, c = A["idx"], A["o"], A["h"], A["l"], A["c"]
    fund = A["f"] if costs.include_funding else None
    n = A["n"]
    out = []
    busy_until = -1
    for s in sorted(signals, key=lambda x: x.i):
        if s.i <= busy_until or not s.valid():
            continue
        start = s.i + delay
        if start >= n:
            break
        filled = None
        last_try = min(start + expiry, n) - 1 if s.kind == "limit" else start
        j = start
        while j <= last_try:
            if o[j] != o[j]:  # NaN: missing bar
                j += 1
                continue
            r = try_fill(s.side, s.kind, s.entry, s.stop, o[j], h[j], l[j], costs)
            if r == "invalid":
                break
            if r is not None:
                filled = (j, r[0], r[1], r[2])
                break
            j += 1
        if filled is None:
            busy_until = j if j <= last_try else last_try
            continue
        j, epx, eslip, maker_in = filled
        if abs(epx - s.stop) <= 0:
            busy_until = j
            continue
        funding_pu = 0.0
        ex = None
        k = j
        while k < n:
            if o[k] != o[k]:  # missing bar: never fill with guesses, wait for real data
                k += 1
                continue
            if k > j and fund is not None:
                funding_pu += s.side * fund[k] * o[k]
            ex = check_exit(s.side, s.stop, s.target, o[k], h[k], l[k], c[k], k == j, k - j,
                            s.max_hold, costs)
            if ex is not None:
                break
            k += 1
        if ex is None:  # still open at the end of the data: not a completed trade
            busy_until = n
            break
        xpx, xslip, reason = ex
        fin, fout = fee_rates(costs, maker_in, reason)
        parts = r_parts(s.side, epx, s.stop, xpx, eslip, xslip, funding_pu, fin, fout)
        out.append({"symbol": symbol, "strategy": strategy, "side": s.side, "kind": s.kind,
                    "signal_time": idx[s.i], "entry_time": idx[j], "entry_px": epx,
                    "stop": s.stop, "target": s.target, "exit_time": idx[k], "exit_px": xpx,
                    "exit_reason": reason, "bars_held": k - j,
                    "tag_value": s.tag.get("value", np.nan), "max_hold": s.max_hold, **parts})
        busy_until = k
    return pd.DataFrame(out, columns=TRADE_COLS)
