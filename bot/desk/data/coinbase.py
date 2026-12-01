"""Coinbase Exchange public API: long US-accessible hourly history (fallback for research candles)
and the second price source for event-day checks."""
from __future__ import annotations

import time
from datetime import datetime, timedelta

import pandas as pd

from ..core import UTC, now_utc
from .net import DataError, log_source, request

BASE = "https://api.exchange.coinbase.com"


def candles_1h(product: str, start: datetime, end: datetime | None = None) -> pd.DataFrame:
    end = end or now_utc()
    rows, cur = [], start
    while cur < end:
        nxt = min(cur + timedelta(hours=299), end)  # 300 candles per request is the API maximum (inclusive ends)
        r = request("GET", f"{BASE}/products/{product}/candles",
                    params={"granularity": 3600, "start": cur.isoformat(), "end": nxt.isoformat()})
        if r.status_code == 404:
            break
        rows += r.json()
        cur = nxt
        time.sleep(0.15)
    if not rows:
        log_source("coinbase", "candles 1h", product, f"{start:%Y-%m-%d}..{end:%Y-%m-%d}", 0, "empty",
                   f"{BASE}/products/{product}/candles")
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=["time", "low", "high", "open", "close", "volume"])
    df.index = pd.to_datetime(df["time"].astype("int64"), unit="s", utc=True)
    out = df[["open", "high", "low", "close", "volume"]].astype(float)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out = out[out.index + pd.Timedelta(hours=1) <= pd.Timestamp(now_utc())]
    log_source("coinbase", "candles 1h (spot)", product,
               f"{out.index[0]:%Y-%m-%d}..{out.index[-1]:%Y-%m-%d}", len(out), "ok",
               f"{BASE}/products/{product}/candles")
    return out


def ticker(product: str) -> float:
    r = request("GET", f"{BASE}/products/{product}/ticker")
    if r.status_code != 200:
        raise DataError(f"coinbase ticker {product}: HTTP {r.status_code}")
    return float(r.json()["price"])
