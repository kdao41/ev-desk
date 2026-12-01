"""Section 5, rule 5: check gaps, duplicates, zero-volume bars and bad prints. Fix or drop, and log it."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core import now_utc, paths


def clean_candles(df: pd.DataFrame, symbol: str, source: str) -> tuple[pd.DataFrame, dict]:
    rep = {"symbol": symbol, "source": source, "rows_in": int(len(df))}
    if df.empty:
        rep.update(rows_out=0)
        return df, rep
    df = df.sort_index()
    dup = df.index.duplicated(keep="last")
    rep["duplicates_dropped"] = int(dup.sum())
    df = df[~dup]
    cols = ["open", "high", "low", "close", "volume"]
    df = df[cols].astype(float)
    bad_ohlc = ((df["high"] < df[["open", "close"]].max(axis=1)) |
                (df["low"] > df[["open", "close"]].min(axis=1)) |
                (df[["open", "high", "low", "close"]] <= 0).any(axis=1) |
                df[cols].isna().any(axis=1))
    rep["bad_ohlc_dropped"] = int(bad_ohlc.sum())
    df = df[~bad_ohlc]
    zero = df["volume"] <= 0
    rep["zero_volume_dropped"] = int(zero.sum())
    df = df[~zero]
    # bad prints: a spike of 10+ robust sigmas that reverses on the next bar
    lr = np.log(df["close"]).diff()
    med = lr.rolling(168, min_periods=48).median()
    mad = (lr - med).abs().rolling(168, min_periods=48).median() * 1.4826
    big = (lr - med).abs() > 10 * mad
    revert = (np.sign(lr) != np.sign(lr.shift(-1))) & ((lr.shift(-1) - med).abs() > 5 * mad)
    wick_up = (df["high"] - df[["open", "close"]].max(axis=1)) > 40 * mad * df["close"]
    wick_dn = (df[["open", "close"]].min(axis=1) - df["low"]) > 40 * mad * df["close"]
    extreme = (big & revert) | ((wick_up | wick_dn) & mad.notna() & (mad > 0))
    # A real crash (2020-03-12, a liquidation cascade) comes with heavy volume; a bad print does not.
    # Only extremes with no more than normal volume behind them are treated as bad prints.
    vol_med = df["volume"].rolling(168, min_periods=48).median()
    thin = df["volume"] <= vol_med
    spike = extreme & thin
    rep["bad_prints_dropped"] = int(spike.sum())
    rep["extremes_kept_high_volume"] = int((extreme & ~thin).sum())
    rep["bad_print_times"] = [t.isoformat() for t in df.index[spike][:20]]
    df = df[~spike]
    full = pd.date_range(df.index[0], df.index[-1], freq="1h", tz="UTC")
    missing = full.difference(df.index)
    rep["missing_bars"] = int(len(missing))
    runs = []
    if len(missing):
        s = pd.Series(1, index=missing)
        grp = (s.index.to_series().diff() != pd.Timedelta(hours=1)).cumsum()
        for _, g in s.groupby(grp.values):
            runs.append((g.index[0], len(g)))
    runs.sort(key=lambda x: -x[1])
    rep["largest_gaps"] = [f"{t:%Y-%m-%d %H:%M} ({n}h)" for t, n in runs[:5]]
    rep["rows_out"] = int(len(df))
    rep["range"] = f"{df.index[0]:%Y-%m-%d} .. {df.index[-1]:%Y-%m-%d}" if len(df) else ""
    return df, rep


def write_integrity_log(reports: list[dict]) -> None:
    p = paths().data / "integrity.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with open(p, "a") as f:
        if new:
            f.write("# Data integrity log\n\nGaps are never filled. Dropped bars become gaps, and a test "
                    "that needs them waits (section 5, rule 6).\n")
        f.write(f"\n## Check run {now_utc():%Y-%m-%d %H:%M} UTC\n\n")
        f.write("| symbol | source | range | rows in | duplicates | bad OHLC | zero volume | bad prints | extremes kept (real volume) | missing bars | largest gaps |\n")
        f.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
        for r in reports:
            f.write(f"| {r['symbol']} | {r['source']} | {r.get('range', '')} | {r['rows_in']} | "
                    f"{r.get('duplicates_dropped', 0)} | {r.get('bad_ohlc_dropped', 0)} | "
                    f"{r.get('zero_volume_dropped', 0)} | {r.get('bad_prints_dropped', 0)} | {r.get('extremes_kept_high_volume', 0)} | "
                    f"{r.get('missing_bars', 0)} | {'; '.join(r.get('largest_gaps', []))} |\n")
