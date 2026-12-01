"""Indicators and the regime filter (section 10). Every feature at bar t uses closed bars <= t only."""
from __future__ import annotations

import numpy as np
import pandas as pd

HOURS_30D = 24 * 30


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    prev_c = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - prev_c).abs(),
                    (df["low"] - prev_c).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / n, min_periods=n, adjust=False).mean()


def daily_bars(df: pd.DataFrame) -> pd.DataFrame:
    """UTC daily bars from 1h bars. Days with fewer than 24 hourly bars are dropped (incomplete)."""
    g = df.resample("1D", label="left", closed="left")
    d = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "volume": g["volume"].sum(),
                      "bars": g["close"].count()})
    return d[d["bars"] >= 24].drop(columns="bars")


def regime_daily(d: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    rc = cfg["regime"]
    sma = d["close"].rolling(rc["sma_days"], min_periods=rc["sma_days"]).mean()
    slope = sma / sma.shift(rc["slope_lookback_days"]) - 1.0
    rng = (d["high"] - d["low"]) / d["close"]
    norm = rng.rolling(rc["vol_lookback_days"], min_periods=rc["vol_lookback_days"]).mean().shift(1)
    high_vol = rng > rc["vol_multiple"] * norm
    up = (d["close"] > sma) & (slope > rc["flat_slope"])
    down = (d["close"] < sma) & (slope < -rc["flat_slope"])
    label = np.where(high_vol, "volatile", np.where(up | down, "trend", "range"))
    label = pd.Series(label, index=d.index).where(sma.notna() & norm.notna(), "unknown")
    direction = pd.Series(np.where(up, 1, np.where(down, -1, 0)), index=d.index)
    # how many days in a row the label has held (for the Fit score)
    run = label.groupby((label != label.shift()).cumsum()).cumcount() + 1
    return pd.DataFrame({"regime": label, "trend_dir": direction, "regime_days": run,
                         "sma50": sma, "range_ratio": rng / norm})


def map_daily_to_hourly(daily: pd.DataFrame, hourly_index: pd.DatetimeIndex) -> pd.DataFrame:
    """A daily label is known only after that day closes, so it applies from the next day."""
    shifted = daily.copy()
    shifted.index = shifted.index + pd.Timedelta(days=1)
    return shifted.reindex(hourly_index, method="ffill")


def add_features(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    df = df.copy()
    df["atr"] = atr(df, 14)
    df["ret"] = df["close"].pct_change()
    vol_med = df["volume"].rolling(HOURS_30D, min_periods=HOURS_30D // 2).median()
    df["vol_ratio"] = df["volume"] / vol_med
    rng = df["high"] - df["low"]
    df["range_ratio_1h"] = rng / rng.rolling(HOURS_30D, min_periods=HOURS_30D // 2).median()
    if "funding_level" in df:
        fl = df["funding_level"]
        m = fl.rolling(HOURS_30D, min_periods=HOURS_30D // 2).mean()
        s = fl.rolling(HOURS_30D, min_periods=HOURS_30D // 2).std()
        df["funding_z"] = (fl - m) / s.replace(0, np.nan)
    if "oi" in df and df["oi"].notna().sum() > 0:
        df["oi_chg24"] = df["oi"] / df["oi"].shift(24) - 1.0
    ret24 = df["close"] / df["close"].shift(24) - 1.0
    df["ret24"] = ret24
    df["ret24_z"] = (ret24 - ret24.rolling(HOURS_30D, min_periods=HOURS_30D // 2).mean()) / \
        ret24.rolling(HOURS_30D, min_periods=HOURS_30D // 2).std()
    d = daily_bars(df)
    if len(d) > 0:
        reg = regime_daily(d, cfg)
        d_atr = atr(d, 14)
        reg["atr_d"] = d_atr
        mapped = map_daily_to_hourly(reg, df.index)
        for col in ["regime", "trend_dir", "regime_days", "atr_d", "range_ratio"]:
            df[col if col != "range_ratio" else "range_ratio_d"] = mapped[col]
    else:
        df["regime"], df["trend_dir"], df["regime_days"], df["atr_d"] = "unknown", 0, 0, np.nan
    df["regime"] = df["regime"].fillna("unknown")
    return df


def phases_from(df_btc: pd.DataFrame, cfg: dict) -> pd.Series:
    """Bull / bear / chop label per hour, from BTC's daily regime (used by the robustness gate)."""
    d = daily_bars(df_btc)
    reg = regime_daily(d, cfg)
    ph = np.where((reg["regime"] == "trend") & (reg["trend_dir"] > 0), "bull",
                  np.where((reg["regime"] == "trend") & (reg["trend_dir"] < 0), "bear", "chop"))
    s = pd.Series(ph, index=reg.index)
    s.index = s.index + pd.Timedelta(days=1)
    return s
