"""The first coded strategies. Each one names who loses and why before any test (Gate 1).
They are hypotheses. None has passed the gates until a backtest folder says so."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..engine import Signal
from .base import Strategy


_QCACHE: dict = {}


def _mk(df, idx_list, side, kind, entry, stop, target, max_hold, tagcol, sid):
    out = []
    tag = df[tagcol].to_numpy(float) if tagcol in df else np.full(len(df), np.nan)
    for i in idx_list:
        tgt = None if target is None else float(target[i])
        out.append(Signal(int(i), side, kind, float(entry[i]), float(stop[i]), tgt, int(max_hold),
                          {"value": float(tag[i]), "strategy": sid}))
    return out


class FundingFade(Strategy):
    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        if not self.has_data(df):
            return []
        a = df["atr"].to_numpy(float)
        c = df["close"].to_numpy(float)
        z = df["funding_z"].to_numpy(float)
        hi = (df["close"] >= df["close"].rolling(24, min_periods=24).max()).to_numpy()
        lo = (df["close"] <= df["close"].rolling(24, min_periods=24).min()).to_numpy()
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(z)
        short_i = np.flatnonzero(ok & (z >= p["z"]) & hi)
        long_i = np.flatnonzero(ok & (z <= -p["z"]) & lo)
        sigs = []
        for side, ids in ((-1, short_i), (1, long_i)):
            entry = c - side * 0.25 * a          # fade: ask for a slightly better price
            stop = entry - side * p["stop_atr"] * a
            target = entry + side * p["target_r"] * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "limit", entry, stop, target, 48, "funding_z", self.id)
        return sigs


class FlushReversal(Strategy):
    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        a_prev = df["atr"].shift(1).to_numpy(float)
        vr = df["vol_ratio"].to_numpy(float)
        body = (c - o) / a_prev
        rng = np.where(h - l > 0, h - l, np.nan)
        pos = (c - l) / rng                     # where the bar closed inside its range
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(body) & np.isfinite(vr)
        if "oi_chg1" in df and df["oi_chg1"].notna().sum() > 0 and p.get("oi_drop", 0) > 0:
            oi_ok = (df["oi_chg1"].to_numpy(float) <= -p["oi_drop"])
        else:
            oi_ok = np.ones(len(df), bool)
        long_i = np.flatnonzero(ok & oi_ok & (body <= -p["move_atr"]) & (vr >= p["vol_mult"]) & (pos <= 0.3))
        short_i = np.flatnonzero(ok & oi_ok & (body >= p["move_atr"]) & (vr >= p["vol_mult"]) & (pos >= 0.7))
        sigs = []
        for side, ids in ((1, long_i), (-1, short_i)):
            extreme = l if side > 0 else h
            stop = extreme - side * 0.5 * a_prev
            entry = c
            target = entry + side * p["target_r"] * np.abs(entry - stop)
            sigs += _mk(df, ids, side, "market", entry, stop, target, 24, "vol_ratio", self.id)
        return sigs


class SqueezeBreakout(Strategy):
    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        c = df["close"]
        mid = c.rolling(20, min_periods=20).mean()
        bw = 4 * c.rolling(20, min_periods=20).std() / mid
        key = (id(df), len(df), p["q"])
        thr = _QCACHE.get(key)
        if thr is None:  # a rolling quantile is slow; the same frame and q come back for every variant
            if len(_QCACHE) > 128:
                _QCACHE.clear()
            thr = _QCACHE[key] = bw.rolling(720, min_periods=360).quantile(p["q"])
        squeeze_recent = (bw <= thr).astype(float).rolling(6, min_periods=1).max() > 0
        hh = df["high"].rolling(20, min_periods=20).max().shift(1)
        ll = df["low"].rolling(20, min_periods=20).min().shift(1)
        a = df["atr"].to_numpy(float)
        cc = c.to_numpy(float)
        ok = (df["regime"].isin(self.regimes) & squeeze_recent).to_numpy() & np.isfinite(a)
        long_i = np.flatnonzero(ok & (cc > hh.to_numpy(float)))
        short_i = np.flatnonzero(ok & (cc < ll.to_numpy(float)))
        df = df.assign(bw_pct=bw / thr)
        sigs = []
        for side, ids in ((1, long_i), (-1, short_i)):
            stop = cc - side * p["stop_atr"] * a
            target = cc + side * p["target_r"] * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", cc, stop, target, 72, "bw_pct", self.id)
        return sigs


class TrendPullback(Strategy):
    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        ema = df["close"].ewm(span=p["ema"], adjust=False, min_periods=p["ema"]).mean().to_numpy(float)
        l, h, c = (df[k].to_numpy(float) for k in ("low", "high", "close"))
        a = df["atr"].to_numpy(float)
        d = df["trend_dir"].fillna(0).to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(ema)
        long_i = np.flatnonzero(ok & (d > 0) & (l <= ema) & (c > ema))
        short_i = np.flatnonzero(ok & (d < 0) & (h >= ema) & (c < ema))
        dist = (c - ema) / a
        df = df.assign(ema_dist=dist)
        sigs = []
        for side, ids in ((1, long_i), (-1, short_i)):
            stop = c - side * p["stop_atr"] * a
            target = c + side * p["target_r"] * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, target, 120, "ema_dist", self.id)
        return sigs


class DonchianTrend(Strategy):
    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        # daily breakout, decided on the last hourly bar of each UTC day (23:00 bar closes the day)
        g = df.resample("1D", label="left", closed="left")
        dh, dl, dc = g["high"].max(), g["low"].min(), g["close"].last()
        n = p["n"]
        up = dc > dh.rolling(n, min_periods=n).max().shift(1)
        dn = dc < dl.rolling(n, min_periods=n).min().shift(1)
        is_last = (df.index.hour == 23)
        day = df.index.floor("1D")
        up_h = up.reindex(day).to_numpy(bool) & is_last
        dn_h = dn.reindex(day).to_numpy(bool) & is_last
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a)
        sigs = []
        for side, mask in ((1, up_h), (-1, dn_h)):
            ids = np.flatnonzero(ok & mask)
            stop = c - side * p["stop_atr"] * a
            target = c + side * p["target_r"] * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, target, 24 * 20, "range_ratio_d", self.id)
        return sigs


class OIDivergence(Strategy):
    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        if not self.has_data(df) or "oi_chg24" not in df:
            return []
        z = df["ret24_z"].to_numpy(float)
        oi = df["oi_chg24"].to_numpy(float)
        a = df["atr"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(z) & np.isfinite(oi) & np.isfinite(a)
        # rally on falling OI = short covering, no new buyers -> fade it
        short_i = np.flatnonzero(ok & (z >= p["ret_z"]) & (oi <= -p["oi_thr"]))
        # dump on falling OI = forced long liquidation exhausting -> buy it
        long_i = np.flatnonzero(ok & (z <= -p["ret_z"]) & (oi <= -p["oi_thr"]))
        sigs = []
        for side, ids in ((-1, short_i), (1, long_i)):
            stop = c - side * 2.0 * a
            target = c + side * p["target_r"] * 2.0 * a
            sigs += _mk(df, ids, side, "market", c, stop, target, 48, "oi_chg24", self.id)
        return sigs


class TrendFollow(Strategy):
    """Plain time-series momentum: hold the direction of the last N days, re-checked daily."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        g = df.resample("1D", label="left", closed="left")
        dc = g["close"].last()
        ret = dc / dc.shift(p["n"]) - 1.0
        day = df.index.floor("1D")
        r_h = ret.reindex(day).to_numpy(float)
        is_last = (df.index.hour == 23)
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = is_last & np.isfinite(a) & np.isfinite(r_h)
        sigs = []
        for side, mask in ((1, r_h > 0), (-1, r_h < 0)):
            ids = np.flatnonzero(ok & mask)
            stop = c - side * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, None, 24 * p["hold_days"], "ret24_z", self.id)
        return sigs


def _blocks(df: pd.DataFrame, rule: str):
    """OHLC bars of a slower timeframe built from the hourly frame, and an ATR on those bars."""
    g = df.resample(rule, label="left", closed="left")
    bh, bl, bc = g["high"].max(), g["low"].min(), g["close"].last()
    prev = bc.shift(1)
    tr = pd.concat([bh - bl, (bh - prev).abs(), (bl - prev).abs()], axis=1).max(axis=1)
    return bh, bl, bc, tr.rolling(14, min_periods=14).mean()


class SqueezeBreakout4h(Strategy):
    """S03's idea on 4-hour bars: same squeeze-then-break logic, stops sized on 4-hour ATR, so each
    trade risks more price distance and the same fees and slippage are a smaller share of it."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        bh, bl, bc, atr4 = _blocks(df, "4h")
        mid = bc.rolling(20, min_periods=20).mean()
        bw = 4 * bc.rolling(20, min_periods=20).std() / mid
        key = (id(df), len(df), p["q"], "4h")
        thr = _QCACHE.get(key)
        if thr is None:
            if len(_QCACHE) > 128:
                _QCACHE.clear()
            thr = _QCACHE[key] = bw.rolling(180, min_periods=90).quantile(p["q"])   # 30 days of 4h bars
        squeeze_recent = (bw <= thr).astype(float).rolling(2, min_periods=1).max() > 0
        up = (bc > bh.rolling(20, min_periods=20).max().shift(1)) & squeeze_recent
        dn = (bc < bl.rolling(20, min_periods=20).min().shift(1)) & squeeze_recent
        blk = df.index.floor("4h")
        is_last = (df.index.hour % 4 == 3)          # the hourly bar that closes each 4-hour bar
        a = atr4.reindex(blk).to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & is_last
        df = df.assign(bw_pct=(bw / thr).reindex(blk).to_numpy(float))
        sigs = []
        for side, mask in ((1, up), (-1, dn)):
            ids = np.flatnonzero(ok & mask.reindex(blk, fill_value=False).to_numpy(bool))
            stop = c - side * p["stop_atr"] * a
            target = c + side * p["target_r"] * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, target, 24 * 7, "bw_pct", self.id)
        return sigs


class DailyPullback(Strategy):
    """S04's idea on daily bars: in a daily trend, a day that dips through its daily EMA and closes back
    on the trend side. Decided on the 23:00 bar; stops sized on daily ATR."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        dh, dl, dc, _ = _blocks(df, "1D")
        ema = dc.ewm(span=p["ema"], adjust=False, min_periods=p["ema"]).mean()
        long_d = (dl <= ema) & (dc > ema)
        short_d = (dh >= ema) & (dc < ema)
        day = df.index.floor("1D")
        is_last = (df.index.hour == 23)
        d = df["trend_dir"].fillna(0).to_numpy(float)
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & is_last
        df = df.assign(ema_dist_d=((dc - ema) / dc).reindex(day).to_numpy(float))
        sigs = []
        for side, mask, trend in ((1, long_d, d > 0), (-1, short_d, d < 0)):
            ids = np.flatnonzero(ok & trend & mask.reindex(day, fill_value=False).to_numpy(bool))
            stop = c - side * p["stop_atr"] * a
            target = c + side * p["target_r"] * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, target, 24 * 20, "ema_dist_d", self.id)
        return sigs


# Funding's interest-rate part on Binance and Hyperliquid: 0.01% per 8 hours. Above it, perp buyers are
# paying a premium to hold longs; below it, shorts are paying. funding_level is stored per hour.
_FUND_BASE = 0.0001 / 8


class FundingFilteredBreakout(Strategy):
    """S05's daily breakout, taken only while the perp crowd is not already paying up on the same side
    (7-day average funding near or below the 0.01%/8h baseline). Decided on the 23:00 bar (the UTC daily
    close); stops on daily ATR. Funding is read straight from the frame, so a short live history works."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        if "funding_level" not in df:
            return []
        dh, dl, dc, _ = _blocks(df, "1D")
        n = p["n"]
        up = dc > dh.rolling(n, min_periods=n).max().shift(1)
        dn = dc < dl.rolling(n, min_periods=n).min().shift(1)
        day = df.index.floor("1D")
        is_last = (df.index.hour == 23)
        # 7-day average funding in multiples of the baseline, from hourly bars up to this one only
        fx = (df["funding_level"].rolling(168, min_periods=120).mean() / _FUND_BASE).to_numpy(float)
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(fx) & is_last
        k = p["fund_k"]
        df = df.assign(fund7_x=fx)
        sigs = []
        # longs only if longs aren't paying more than (1 + k) x baseline; shorts only if shorts aren't paying
        # more than k x baseline (funding at least (1 - k) x baseline)
        for side, mask, calm in ((1, up, fx <= 1 + k + 1e-6), (-1, dn, fx >= 1 - k - 1e-6)):
            ids = np.flatnonzero(ok & calm & mask.reindex(day, fill_value=False).to_numpy(bool))
            stop = c - side * p["stop_atr"] * a
            target = c + side * 3.0 * p["stop_atr"] * a      # S05's default 3R target, unchanged
            sigs += _mk(df, ids, side, "market", c, stop, target, 24 * 20, "fund7_x", self.id)
        return sigs


class RiskAdjustedTrend(Strategy):
    """Long-horizon time-series momentum scaled by volatility: the trailing L-day log return divided by
    that span's own volatility (a trend t-stat). Decided at the Sunday 23:00 bar (the UTC weekly close),
    flat when the trend is weak, held up to 4 weeks with a wide daily-ATR stop."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        _, _, dc, _ = _blocks(df, "1D")
        L = p["lookback"]
        lr = np.log(dc).diff()
        mom = np.log(dc / dc.shift(L))
        vol = lr.rolling(L, min_periods=int(L * 0.9)).std() * np.sqrt(L)
        tstat = mom / vol.replace(0, np.nan)
        day = df.index.floor("1D")
        t_h = tstat.reindex(day).to_numpy(float)
        is_week = (df.index.dayofweek == 6) & (df.index.hour == 23)
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(t_h) & is_week
        df = df.assign(trend_t=t_h)
        sigs = []
        # 4 weeks minus 2 bars: the time exit lands just before the next weekly close, so that close can
        # re-decide instead of being skipped while the old trade is still open
        hold = 24 * 28 - 2
        with np.errstate(invalid="ignore"):
            masks = ((1, t_h >= p["thr"]), (-1, t_h <= -p["thr"]))
        for side, mask in masks:
            ids = np.flatnonzero(ok & mask)
            stop = c - side * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, None, hold, "trend_t", self.id)
        return sigs


class WeekendReversion(Strategy):
    """Fade a large weekend move (Friday's UTC close to Sunday's, in daily ATRs) at the Sunday 23:00 bar
    (the UTC weekly close); time exit on Monday or Tuesday afternoon UTC, wide daily-ATR stop."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        _, _, dc, _ = _blocks(df, "1D")
        wk = dc - dc.shift(2)                  # the resampled index has every calendar day: Sunday - 2 = Friday
        day = df.index.floor("1D")
        mv = wk.reindex(day).to_numpy(float)
        a = df["atr_d"].to_numpy(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            z = mv / a
        is_week = (df.index.dayofweek == 6) & (df.index.hour == 23)
        c = df["close"].to_numpy(float)
        ok = df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(z) & is_week
        df = df.assign(weekend_z=z)
        sigs = []
        with np.errstate(invalid="ignore"):
            masks = ((-1, z >= p["thr"]), (1, z <= -p["thr"]))
        for side, mask in masks:
            ids = np.flatnonzero(ok & mask)
            stop = c - side * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, None, p["hold_h"], "weekend_z", self.id)
        return sigs


def _fund7_x(df: pd.DataFrame) -> np.ndarray:
    """7-day average funding in multiples of the 0.01%/8h baseline, from hourly bars up to this one only."""
    return (df["funding_level"].rolling(168, min_periods=120).mean() / _FUND_BASE).to_numpy(float)


class OIBuildRange(Strategy):
    """Idea 11: open interest builds while price goes nowhere, and funding shows which side is paying to be
    there. Decided on the 23:00 bar (the UTC daily close): open interest (in coins) up oi_thr or more over the
    last 7 days, the 7-day close-to-close move within flat_atr daily ATRs, and the 7-day average funding at least
    `crowd` x the baseline above it (longs crowded: short) or below it (shorts crowded: long). Stops on daily
    ATR, time exit, no target. Coins without open-interest history produce no signals. Open interest and funding
    are read straight from the frame (as S09 does), so 7 days of live history is enough to decide."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        if "oi" not in df or "funding_level" not in df:
            return []
        _, _, dc, _ = _blocks(df, "1D")
        day = df.index.floor("1D")
        mv = (dc - dc.shift(7)).reindex(day).to_numpy(float)          # 7 calendar days of daily closes
        oi7 = (df["oi"] / df["oi"].shift(168) - 1.0).to_numpy(float)   # 7 days of hourly bars, up to this bar
        prem = _fund7_x(df) - 1.0                                       # funding premium over the baseline
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        is_last = (df.index.hour == 23)
        ok = (df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(mv)
              & np.isfinite(oi7) & np.isfinite(prem) & is_last)
        with np.errstate(invalid="ignore"):
            ok &= (np.abs(mv) <= p["flat_atr"] * a) & (oi7 >= p["oi_thr"] - 1e-9)
            sides = ((-1, prem >= p["crowd"] - 1e-9), (1, prem <= -p["crowd"] + 1e-9))
        df = df.assign(oi_chg7=oi7)
        sigs = []
        for side, crowd in sides:
            ids = np.flatnonzero(ok & crowd)
            stop = c - side * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, None, 24 * p["hold_days"], "oi_chg7", self.id)
        return sigs


class CarryGatedTrend(Strategy):
    """S10's weekly volatility-scaled trend without the trades whose side is paying a funding premium: a long
    only while 7-day average funding is at most (1 + fund_k) x the 0.01%/8h baseline, a short only while it is
    at least (1 - fund_k) x. Decided at the Sunday 23:00 bar (the UTC weekly close); held up to 4 weeks behind
    a wide daily-ATR stop. S10's trend threshold stays at its default (0.5), a one-value grid entry."""

    def signals(self, df: pd.DataFrame, p: dict) -> list[Signal]:
        if "funding_level" not in df:
            return []
        _, _, dc, _ = _blocks(df, "1D")
        L = p["lookback"]
        lr = np.log(dc).diff()
        mom = np.log(dc / dc.shift(L))
        vol = lr.rolling(L, min_periods=int(L * 0.9)).std() * np.sqrt(L)
        tstat = mom / vol.replace(0, np.nan)
        t_h = tstat.reindex(df.index.floor("1D")).to_numpy(float)
        fx = _fund7_x(df)
        is_week = (df.index.dayofweek == 6) & (df.index.hour == 23)
        a = df["atr_d"].to_numpy(float)
        c = df["close"].to_numpy(float)
        ok = (df["regime"].isin(self.regimes).to_numpy() & np.isfinite(a) & np.isfinite(t_h)
              & np.isfinite(fx) & is_week)
        df = df.assign(trend_t=t_h)
        k = p["fund_k"]
        hold = 24 * 28 - 2          # as S10: the time exit lands just before the next weekly close
        with np.errstate(invalid="ignore"):
            masks = ((1, (t_h >= p["thr"]) & (fx <= 1 + k + 1e-6)),
                     (-1, (t_h <= -p["thr"]) & (fx >= 1 - k - 1e-6)))
        sigs = []
        for side, mask in masks:
            ids = np.flatnonzero(ok & mask)
            stop = c - side * p["stop_atr"] * a
            sigs += _mk(df, ids, side, "market", c, stop, None, hold, "trend_t", self.id)
        return sigs


LIBRARY: list[Strategy] = [
    TrendFollow(
        id="S00", name="Plain trend-following (yardstick)", family="yardstick",
        reason="Time-series momentum is the most documented effect in crypto under realistic costs; this is "
               "the simplest version, used as the bar every other idea has to clear.",
        who_pays="Slow money and late rebalancers who buy after rises and sell after falls.",
        checkable="Holding the sign of the trailing N-day return earns a positive Sharpe net of costs across "
                  "coins and years, out of sample.",
        kill_if="Net Sharpe out of sample is no better than buy and hold, or it only works on one coin.",
        regimes=("trend", "range", "volatile", "unknown"), style="slow_swing", needs=(),
        grid={"n": [20, 60], "stop_atr": [3.0], "hold_days": [5, 10]},
        defaults={"n": 20, "stop_atr": 3.0, "hold_days": 5}, fit_feature="ret24_z"),
    FundingFade(
        id="S01", name="Crowded-funding fade", family="funding",
        reason="When perp funding is far above its 30-day norm while price sits at a 24h extreme, "
               "late leveraged traders are paying to hold a crowded position; small moves force them out.",
        who_pays="Late leveraged longs (or shorts) paying extreme funding who get squeezed out on reversal.",
        checkable="After funding z-scores beyond +/-2 at a 24h price extreme, the next 48h return leans "
                  "against the crowd more often than unconditional 48h returns do.",
        kill_if="Win rate after extreme funding is no better than the random-entry base rate with the same exits.",
        regimes=("range", "volatile"), style="intraday", needs=("funding_level",),
        grid={"z": [1.5, 2.0, 2.5], "stop_atr": [1.5, 2.5], "target_r": [1.5, 2.0]},
        defaults={"z": 2.0, "stop_atr": 2.5, "target_r": 2.0}, fit_feature="funding_z"),
    FlushReversal(
        id="S02", name="Liquidation flush reversal", family="liquidations",
        reason="A one-hour candle of 3+ ATR on 3x normal volume that closes near its extreme is usually forced "
               "selling (liquidations, stop cascades), which pushes price past fair value for a short time.",
        who_pays="Liquidated and stopped-out traders who must sell (or buy) at any price.",
        checkable="Bars that move 3+ ATR on 3x volume and close in the outer 30% of their range "
                  "retrace part of the move within 24h more often than random bars do.",
        kill_if="Forward 24h returns after flushes match random entries, or continuation beats reversal.",
        regimes=("volatile", "range"), style="intraday", needs=(),
        grid={"move_atr": [2.5, 3.0, 3.5], "vol_mult": [2.0, 3.0], "target_r": [1.5, 2.0]},
        defaults={"move_atr": 3.0, "vol_mult": 3.0, "target_r": 1.5}, fit_feature="vol_ratio"),
    SqueezeBreakout(
        id="S03", name="Volatility squeeze breakout", family="volatility",
        reason="Long low-volatility ranges collect short-volatility positions and tight stops just outside the "
               "range; a break triggers those stops and pulls in momentum traders.",
        who_pays="Range sellers and short-volatility positions stopped out when the range breaks.",
        checkable="Breakouts that follow a bottom-decile Bollinger bandwidth travel further in the breakout "
                  "direction over 72h than breakouts without a squeeze.",
        kill_if="Squeeze breakouts fail back into the range as often as non-squeeze breakouts.",
        regimes=("range",), style="intraday", needs=(),
        grid={"q": [0.10, 0.20], "stop_atr": [1.5, 2.0], "target_r": [2.0, 3.0]},
        defaults={"q": 0.10, "stop_atr": 1.5, "target_r": 2.0}, fit_feature="bw_pct"),
    TrendPullback(
        id="S04", name="Trend pullback continuation", family="momentum",
        reason="In a confirmed daily trend, dips to the hourly moving average are bought (or rallies sold) by "
               "slower money that under-reacts to the trend.",
        who_pays="Counter-trend traders fading strength, and slow capital that adjusts late.",
        checkable="In daily trend regimes, hourly bars that wick through the EMA and close back on the trend "
                  "side have better 5-day forward returns in the trend direction than random trend-regime bars.",
        kill_if="Pullback entries do no better than random entries inside the same trend regime.",
        regimes=("trend",), style="intraday", needs=(),
        grid={"ema": [20, 50], "stop_atr": [1.5, 2.5], "target_r": [2.0, 3.0]},
        defaults={"ema": 50, "stop_atr": 2.5, "target_r": 2.0}, fit_feature="ema_dist"),
    DonchianTrend(
        id="S05", name="Daily breakout trend", family="momentum",
        reason="Time-series momentum: assets breaking multi-week highs keep drifting because information "
               "spreads slowly and trend followers add as the move extends.",
        who_pays="Traders who sell strength early and investors who rebalance late.",
        checkable="Days closing above the prior N-day high have positive average 20-day forward returns "
                  "net of costs across coins and years.",
        kill_if="Breakout days show no forward drift versus random days, or the drift lives in one coin only.",
        regimes=("trend",), style="slow_swing", needs=(),
        grid={"n": [20, 55], "stop_atr": [2.0, 3.0], "target_r": [2.0, 3.0]},
        defaults={"n": 20, "stop_atr": 3.0, "target_r": 3.0}, fit_feature="range_ratio_d"),
    OIDivergence(
        id="S06", name="Open-interest divergence", family="positioning",
        reason="A big 24h move while open interest falls is positions closing, not new conviction; once the "
               "forced closing ends, price tends to give back part of the move.",
        who_pays="Shorts forced to cover in a squeeze (or longs liquidated in a dump) at bad prices.",
        checkable="24h moves beyond 2 standard deviations with OI down 3%+ mean-revert over the next 48h "
                  "more often than similar moves with OI rising.",
        kill_if="Reversal rates are the same whether OI fell or rose during the move.",
        regimes=("range", "volatile", "trend"), style="intraday", needs=("oi",),
        grid={"ret_z": [1.5, 2.0], "oi_thr": [0.03, 0.06], "target_r": [1.5, 2.0]},
        defaults={"ret_z": 2.0, "oi_thr": 0.03, "target_r": 1.5}, fit_feature="oi_chg24"),
    SqueezeBreakout4h(
        id="S07", name="4-hour squeeze breakout", family="volatility",
        reason="S03 showed about +0.09R a trade before costs on hourly bars, but costs took 0.15R. The same "
               "squeeze-then-break idea on 4-hour bars risks several times more price distance per trade, so "
               "fees and slippage become a much smaller share of each trade.",
        who_pays="Range sellers and short-volatility positions stopped out when a multi-day range breaks.",
        checkable="4-hour breakouts after a bottom-decile 4-hour Bollinger bandwidth travel further in the "
                  "breakout direction over the next week than 4-hour breakouts without a squeeze, net of costs.",
        kill_if="Net of costs it does no better than random entries with the same exits, or costs still eat "
                "more than half of the gross edge.",
        regimes=("range",), style="intraday", needs=(),  # keeps the stricter 100-trade sample bar
        grid={"q": [0.10, 0.20], "stop_atr": [1.5, 2.5], "target_r": [2.0, 3.0]},
        defaults={"q": 0.10, "stop_atr": 1.5, "target_r": 2.0}, fit_feature="bw_pct"),
    DailyPullback(
        id="S08", name="Daily trend pullback", family="momentum",
        reason="S04's buy-the-dip-in-a-trend idea on daily bars instead of hourly: fewer, larger trades, so "
               "costs are a small share of each one (the daily trend yardstick paid about 0.015R a trade).",
        who_pays="Counter-trend traders fading strength, and slow capital that adds to the trend late.",
        checkable="In daily trend regimes, days that dip through the daily EMA and close back on the trend side "
                  "have better 20-day forward returns in the trend direction than random trend-regime days.",
        kill_if="Pullback days do no better than random days inside the same trend regime, net of costs.",
        regimes=("trend",), style="slow_swing", needs=(),
        grid={"ema": [20, 50], "stop_atr": [1.5, 2.5], "target_r": [2.0, 3.0]},
        defaults={"ema": 20, "stop_atr": 2.5, "target_r": 3.0}, fit_feature="ema_dist_d"),
    FundingFilteredBreakout(
        id="S09", name="Funding-filtered daily breakout", family="momentum",
        reason="Fixes one flaw of S05 (daily breakout, killed at Gate 2): funding was 0.019R of its 0.032R cost "
               "a trade, because breakouts often come after leveraged longs have already crowded in and are "
               "paying a premium, and crowded positions unwind sharply. Taking a breakout only while 7-day "
               "average funding is near or below the 0.01%/8h baseline keeps the breaks the leveraged crowd "
               "hasn't joined yet: buyers are still to come and we pay little carry. Everything else is S05.",
        who_pays="Late leveraged buyers who chase the breakout after it has run and pay rising funding to hold "
                 "it (they buy from us higher), and short sellers fading the break who must cover.",
        checkable="Daily breakouts taken while 7-day average funding is at or below the baseline (the side's "
                  "own crowding measure) earn more over 20 days net of costs than S05's unfiltered breakouts on "
                  "the same coins and years, and pay less funding per trade (S05: 0.019R).",
        kill_if="Net of costs the filtered breakouts do no better than S05's unfiltered ones or than random "
                "entries with the same exits, or the difference comes from a single year or coin.",
        regimes=("trend",), style="slow_swing", needs=("funding_level",),
        grid={"n": [20, 55], "fund_k": [0.0, 1.0], "stop_atr": [2.0, 3.0]},
        defaults={"n": 20, "fund_k": 1.0, "stop_atr": 3.0}, fit_feature="fund7_x"),
    RiskAdjustedTrend(
        id="S10", name="Volatility-scaled weekly trend", family="momentum",
        reason="Time-series momentum is documented across asset classes at 3-12 month horizons (Moskowitz, Ooi "
               "& Pedersen 2012). S00 (sign of a 20/60-day return, re-decided daily, always in the market) failed "
               "the luck check with a 31% worst-5% drawdown: short lookbacks whipsaw in chop. This version uses "
               "90-180 days, scales the move by its own volatility, stands aside unless the trend is strong, "
               "decides once a week and holds 4 weeks behind a 3-4 daily-ATR stop, so far fewer trades.",
        who_pays="Investors who under-react to news and add only after a trend is long established, and "
                 "valuation-minded sellers who fade long uptrends (or buyers who catch long downtrends) early.",
        checkable="Weeks when the trailing 90/180-day return is at least 0.5-1.0 of its own volatility are "
                  "followed by 4-week returns in the same direction, net of costs, with a higher annual Sharpe "
                  "than S00 on the same coins and a smaller worst-5% drawdown.",
        kill_if="Out of sample it does not beat S00's annual Sharpe or buy and hold net of costs, its worst-5% "
                "drawdown is not smaller than S00's 31%, or it works on BTC/ETH only.",
        regimes=("trend", "range", "volatile"), style="slow_swing", needs=(),
        grid={"lookback": [90, 180], "thr": [0.5, 1.0], "stop_atr": [3.0, 4.0]},
        defaults={"lookback": 180, "thr": 0.5, "stop_atr": 3.0}, fit_feature="trend_t"),
    WeekendReversion(
        id="S11", name="Weekend thin-book reversion", family="liquidity",
        reason="On weekends CME is closed, bank rails that move dollars on and off exchanges are shut and "
               "institutional market makers run smaller books, so the same order flow moves price further than "
               "on a weekday. When weekday liquidity and arbitrage return on Monday, part of a large weekend "
               "overshoot is taken back. Decided once a week at the Sunday close; stops on daily ATR.",
        who_pays="Momentum chasers and leveraged retail traders who push price on thin weekend order books and "
                 "pay for that liquidity when deeper weekday books (and CME/ETF arbitrage) return.",
        checkable="Weekend moves (Friday's UTC close to Sunday's) beyond 1.0-1.5 daily ATRs are followed by "
                  "returns against the move by Monday/Tuesday afternoon UTC, net of costs, more than random "
                  "entries with the same exits; and more than equally large two-day moves ending midweek.",
        kill_if="Net of costs it does no better than random entries with the same exits, or big midweek "
                "two-day moves revert just as much (then it is plain short-term reversal, not a weekend effect).",
        regimes=("trend", "range", "volatile"), style="slow_swing", needs=(),
        grid={"thr": [1.0, 1.5], "stop_atr": [1.5, 2.5], "hold_h": [16, 40]},
        defaults={"thr": 1.5, "stop_atr": 2.5, "hold_h": 16}, fit_feature="weekend_z"),
    OIBuildRange(
        id="S12", name="Open-interest build in a flat range", family="positioning",
        reason="Codes idea 11 now that daily open-interest history exists (BTC, ETH, SOL, XRP, DOGE, BNB from "
               "2021-12). When open interest climbs 5-10% in a week while price goes nowhere, new leveraged "
               "positions are being opened inside a narrow range, and the funding premium shows which side is "
               "paying to hold them. Their entries are packed together, so their stops and liquidation prices "
               "sit just outside the range; when price leaves it against them, their forced exits push it "
               "further. Daily decisions and daily-ATR stops keep costs small (cost check: under 0.01R a trade, "
               "since the trade usually sits on the side that receives funding).",
        who_pays="The crowded side that funding reveals: longs paying a premium to build positions in a flat "
                 "market (or shorts paying to press one), whose stops and liquidations are clustered just "
                 "outside the range and fill against them when it breaks.",
        checkable="Days when open interest is up 5-10%+ over 7 days, the 7-day price move is within one daily "
                  "ATR and 7-day funding is 0.25x the baseline or more above (below) the 0.01%/8h baseline are "
                  "followed by 7-14 day returns against the side paying funding, net of costs, more than random "
                  "entries with the same exits.",
        kill_if="Net of doubled costs it does no better than random entries with the same exits, or the move "
                "after a build goes with the paying side as often as against it, or the result comes from one "
                "coin or one year.",
        regimes=("trend", "range", "volatile"), style="slow_swing", needs=("oi", "funding_level"),
        grid={"oi_thr": [0.05, 0.10], "hold_days": [7, 14], "stop_atr": [2.0, 3.0],
              "flat_atr": [1.0], "crowd": [0.25]},
        defaults={"oi_thr": 0.05, "hold_days": 7, "stop_atr": 3.0, "flat_atr": 1.0, "crowd": 0.25},
        fit_feature="oi_chg7"),
    CarryGatedTrend(
        id="S13", name="Carry-gated weekly trend", family="momentum",
        reason="Fixes one flaw of S10 (volatility-scaled weekly trend, killed at Gate 2 at +0.020R a trade at 1x "
               "costs and -0.012R at 2x): funding was 0.015R of its 0.025R cost a trade, because trend longs "
               "join a leveraged crowd that pays a premium to hold them. Carry and trend are distinct return "
               "sources across asset classes (Koijen, Moskowitz, Pedersen & Vrugt 2018), and high perp carry "
               "has been linked to later long liquidations (Schmeling, Schrimpf & Todorov 2023). Taking S10's "
               "signals only when our side is not paying well above the baseline keeps the trend and drops the "
               "most crowded, most expensive trades. Everything else is S10 at its default threshold.",
        who_pays="Investors who under-react and add late to long-established trends (as in S10), minus the weeks "
                 "when we would be the crowded leveraged side ourselves; on the short side, leveraged longs who "
                 "keep paying funding into a downtrend.",
        checkable="S10's weekly trend signals taken only while the trade's side pays at most 0.5-1.0x the "
                  "baseline in extra 7-day average funding earn more per trade net of costs than S10's "
                  "unfiltered signals on the same coins and weeks, pay less funding than S10's 0.015R a trade, "
                  "and stay positive at doubled costs.",
        kill_if="Net of doubled costs it is not positive, or per trade it does no better than S10's unfiltered "
                "signals or random entries with the same exits, or it does not beat S00's annual Sharpe, or the "
                "skipped high-funding trades did better than the kept ones.",
        regimes=("trend", "range", "volatile"), style="slow_swing", needs=("funding_level",),
        grid={"lookback": [90, 180], "fund_k": [0.5, 1.0], "stop_atr": [3.0, 4.0], "thr": [0.5]},
        defaults={"lookback": 180, "fund_k": 1.0, "stop_atr": 3.0, "thr": 0.5}, fit_feature="trend_t"),
]

BY_ID = {s.id: s for s in LIBRARY}
