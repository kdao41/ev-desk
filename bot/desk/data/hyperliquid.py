"""Hyperliquid public info API (the paper venue's live prices, funding, OI). Read-only: no keys,
no wallets, no orders. Only the latest 5,000 candles exist there, so we save our own history."""
from __future__ import annotations

import time
from datetime import datetime, timedelta

import pandas as pd

from ..core import UTC, from_ms, ms, now_utc
from .net import DataError, log_source, request

URL = "https://api.hyperliquid.xyz/info"


def _post(body: dict):
    r = request("POST", URL, json=body)
    if r.status_code == 404:
        raise DataError(f"hyperliquid 404 for {body.get('type')}")
    return r.json()


def meta_and_ctx() -> tuple[dict, dict]:
    """Returns ({coin: meta}, {coin: ctx}) — szDecimals, maxLeverage, markPx, funding, openInterest..."""
    meta, ctxs = _post({"type": "metaAndAssetCtxs"})
    m, c = {}, {}
    for u, ctx in zip(meta["universe"], ctxs):
        m[u["name"]] = u
        c[u["name"]] = ctx
    return m, c


def candles(coin: str, start: datetime, end: datetime | None = None, interval: str = "1h") -> pd.DataFrame:
    end = end or now_utc()
    rows, cur = [], ms(start)
    stop = ms(end)
    for _ in range(40):  # 40 x 500 bars is far more than the 5,000 the API keeps
        data = _post({"type": "candleSnapshot",
                      "req": {"coin": coin, "interval": interval, "startTime": cur, "endTime": stop}})
        if not data:
            break
        rows += data
        last_t = int(data[-1]["t"])
        if len(data) < 500 or last_t + 1 >= stop:
            break
        cur = last_t + 1
        time.sleep(0.25)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df.index = pd.to_datetime(df["t"].astype("int64"), unit="ms", utc=True)
    out = pd.DataFrame({"open": df["o"].astype(float), "high": df["h"].astype(float),
                        "low": df["l"].astype(float), "close": df["c"].astype(float),
                        "volume": df["v"].astype(float), "trades": df["n"].astype(int)}, index=df.index)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    # only closed bars: a bar is closed once its open time + 1h is in the past
    out = out[out.index + pd.Timedelta(hours=1) <= pd.Timestamp(now_utc())]
    log_source("hyperliquid", f"candleSnapshot {interval}", coin,
               f"{out.index[0]:%Y-%m-%d %H:%M}..{out.index[-1]:%Y-%m-%d %H:%M}" if len(out) else "-",
               len(out), "ok", URL)
    return out


def funding_history(coin: str, start: datetime, end: datetime | None = None) -> pd.DataFrame:
    end = end or now_utc()
    rows, cur, stop = [], ms(start), ms(end)
    for _ in range(400):
        data = _post({"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": stop})
        if not data:
            break
        rows += data
        last_t = int(data[-1]["time"])
        if len(data) < 500 or last_t + 1 >= stop:
            break
        cur = last_t + 1
        time.sleep(0.25)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    idx = pd.to_datetime(df["time"].astype("int64"), unit="ms", utc=True)
    out = pd.DataFrame({"rate": df["fundingRate"].astype(float), "premium": df["premium"].astype(float),
                        "interval_h": 1, "source": "hyperliquid"}, index=idx)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    log_source("hyperliquid", "fundingHistory", coin,
               f"{out.index[0]:%Y-%m-%d}..{out.index[-1]:%Y-%m-%d}", len(out), "ok", URL)
    return out


def snapshot(coins: list[str]) -> tuple[pd.DataFrame, dict]:
    """One hourly row per coin: open interest, mark, mid, oracle, funding, 24h notional volume, spread."""
    m, c = meta_and_ctx()
    t = pd.Timestamp(now_utc()).floor("1min")
    rows = {}
    for coin in coins:
        ctx = c.get(coin)
        if ctx is None:
            log_source("hyperliquid", "metaAndAssetCtxs", coin, f"{t:%Y-%m-%d %H:%M}", 0,
                       "missing: not in Hyperliquid's list (delisted or renamed?)", URL)
            continue
        imp = ctx.get("impactPxs") or [None, None]
        rows[coin] = pd.DataFrame([{
            "open_interest": float(ctx["openInterest"]), "mark": float(ctx["markPx"]),
            "mid": float(ctx["midPx"]) if ctx.get("midPx") else float("nan"),
            "oracle": float(ctx["oraclePx"]), "funding": float(ctx["funding"]),
            "day_ntl_volume": float(ctx["dayNtlVlm"]), "premium": float(ctx.get("premium") or 0.0),
            "impact_bid": float(imp[0]) if imp[0] else float("nan"),
            "impact_ask": float(imp[1]) if imp[1] else float("nan"),
        }], index=[t])
    if not rows:
        raise DataError("none of the coins are in Hyperliquid's list")
    log_source("hyperliquid", "metaAndAssetCtxs", "+".join(rows), f"{t:%Y-%m-%d %H:%M}", len(rows), "ok", URL)
    return pd.concat(rows), m


def recent_start(days: int) -> datetime:
    return now_utc() - timedelta(days=days)
