"""Clean data lives in data/clean as small CSV partitions (git-friendly, one file per month or year).
Everything is UTC. Missing bars stay missing: never fill prices with guesses."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..core import paths


def _part_key(ts: pd.Timestamp, freq: str) -> str:
    return f"{ts:%Y}" if freq == "Y" else f"{ts:%Y-%m}"


def write_partitioned(df: pd.DataFrame, base: Path, freq: str = "M") -> int:
    """Merge rows into partition files (dedupe on time, newest wins). Returns rows written."""
    if df is None or df.empty:
        return 0
    base.mkdir(parents=True, exist_ok=True)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]
    keys = pd.Series([_part_key(t, freq) for t in df.index], index=df.index)
    n = 0
    for key, grp in df.groupby(keys.values):
        f = base / f"{key}.csv"
        if f.exists():
            old = read_csv_ts(f)
            grp = pd.concat([old, grp])
            grp = grp[~grp.index.duplicated(keep="last")].sort_index()
        grp.to_csv(f, index_label="time_utc", date_format="%Y-%m-%dT%H:%M:%SZ")
        n += len(grp)
    return n


def read_csv_ts(f: Path) -> pd.DataFrame:
    d = pd.read_csv(f)
    d.index = pd.to_datetime(d.pop("time_utc"), utc=True)
    return d


def read_partitioned(base: Path) -> pd.DataFrame:
    if not base.exists():
        return pd.DataFrame()
    files = sorted(base.glob("*.csv"))
    if not files:
        return pd.DataFrame()
    df = pd.concat([read_csv_ts(f) for f in files])
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def research_dir(sym: str, kind: str) -> Path:
    return paths().clean / "research" / sym / kind


def live_dir(sym: str, kind: str) -> Path:
    return paths().clean / "live" / sym / kind


def assemble(candles: pd.DataFrame, funding: pd.DataFrame | None, oi: pd.DataFrame | None) -> pd.DataFrame:
    """1h frame on a complete hourly grid. Gaps stay NaN (signals need full lookbacks to fire)."""
    if candles.empty:
        return pd.DataFrame()
    c = candles[["open", "high", "low", "close", "volume"]].astype(float)
    grid = pd.date_range(c.index[0], c.index[-1], freq="1h", tz="UTC")
    df = c.reindex(grid)
    df["funding"] = 0.0
    if funding is not None and not funding.empty:
        f = funding.copy()
        f.index = f.index.floor("1h")
        pay = f["rate"].groupby(level=0).sum()
        df["funding"] = pay.reindex(grid).fillna(0.0)
        level = (f["rate"] / f["interval_h"].clip(lower=1)).groupby(level=0).last()
        df["funding_level"] = level.reindex(grid).ffill(limit=24 * 3)
    if oi is not None and not oi.empty:
        o = oi["oi"].groupby(oi.index.floor("1h")).last()
        df["oi"] = o.reindex(grid)
        df["oi_chg1"] = df["oi"] / df["oi"].shift(1) - 1.0
    return df


def research_frame(sym: str) -> pd.DataFrame:
    candles = read_partitioned(research_dir(sym, "candles_1h"))
    funding = read_partitioned(research_dir(sym, "funding"))
    oi = read_partitioned(research_dir(sym, "oi"))
    if funding.empty:  # fall back to Hyperliquid funding history (from 2023) if Binance was blocked
        funding = read_partitioned(live_dir(sym, "funding"))
    return assemble(candles, funding, oi)


def live_frame(sym: str) -> pd.DataFrame:
    candles = read_partitioned(live_dir(sym, "candles_1h"))
    funding = read_partitioned(live_dir(sym, "funding"))
    ctx = read_partitioned(live_dir(sym, "ctx"))
    oi = ctx.rename(columns={"open_interest": "oi"})[["oi"]] if "open_interest" in ctx else None
    return assemble(candles, funding, oi)
