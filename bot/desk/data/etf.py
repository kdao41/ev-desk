"""Daily ETF prices for the multi-market trend test.

Source: Tiingo's end-of-day API (dividend- and split-adjusted closes), which is built for programmatic
access and needs a free API key in the TIINGO_API_KEY secret. Stooq's public CSV download is tried as
a fallback. The bot identifies itself honestly and does not work around any site's access limits:
if no source answers, the trend account simply waits.

Stored as data/clean/etf/<SYMBOL>.csv (date, open, high, low, close, adj_close, volume)."""
from __future__ import annotations

import io
import os
import time

import pandas as pd
import requests

from ..core import now_utc, paths, read_json, write_json
from .net import UA, DataError, log_source

TIINGO = "https://api.tiingo.com/tiingo/daily/{sym}/prices"
STOOQ = "https://stooq.com/q/d/l/"


def has_key() -> bool:
    return bool(os.environ.get("TIINGO_API_KEY", "").strip())


def _tiingo(sym: str) -> pd.DataFrame:
    key = os.environ.get("TIINGO_API_KEY", "").strip()
    if not key:
        raise DataError("no TIINGO_API_KEY")
    r = requests.get(TIINGO.format(sym=sym.lower()), timeout=(5, 20),
                     headers={**UA, "Content-Type": "application/json", "Authorization": f"Token {key}"},
                     params={"startDate": "2005-01-01"})
    if r.status_code != 200:
        raise DataError(f"tiingo {sym}: HTTP {r.status_code}")
    rows = r.json()
    if not rows:
        raise DataError(f"tiingo {sym}: no rows")
    df = pd.DataFrame(rows)
    df.index = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    df.index.name = "date"
    out = pd.DataFrame({"open": df["adjOpen"], "high": df["adjHigh"], "low": df["adjLow"], "close": df["close"],
                        "adj_close": df["adjClose"], "volume": df["adjVolume"]})
    return out.dropna(subset=["adj_close"])


def _stooq(sym: str) -> pd.DataFrame:
    r = requests.get(STOOQ, params={"s": f"{sym.lower()}.us", "i": "d"}, timeout=(5, 12), headers=UA)
    if r.status_code != 200 or not r.text.startswith("Date"):
        raise DataError(f"stooq {sym}: HTTP {r.status_code}")
    df = pd.read_csv(io.StringIO(r.text), parse_dates=["Date"]).rename(columns=str.lower).set_index("date")
    df["adj_close"] = df["close"]  # Stooq's history is already adjusted
    return df[["open", "high", "low", "close", "adj_close", "volume"]].dropna(subset=["close"])


def refresh(symbols: list[str], max_age_hours: float = 6, budget_s: float = 120) -> dict:
    """Download each ETF's full daily history again if the stored copy is older than max_age_hours.
    Never spends more than budget_s; after a symbol fails it waits max_age_hours before trying it again,
    and if the first three attempts all fail the sources are treated as down for this run.
    Returns {symbol: "tiingo" | "stooq" | "cached" | "later" | "failed: ..."}."""
    out_dir = paths().data / "clean" / "etf"
    out_dir.mkdir(parents=True, exist_ok=True)
    fails_p = paths().state / "etf_failures.json"
    fails = read_json(fails_p, {})
    status, t0, tried, ok = {}, time.time(), 0, 0
    sources = ([("tiingo", _tiingo, TIINGO)] if has_key() else []) + [("stooq", _stooq, STOOQ)]
    for sym in symbols:
        f = out_dir / f"{sym}.csv"
        if f.exists() and (time.time() - f.stat().st_mtime) < max_age_hours * 3600:
            status[sym] = "cached"
            continue
        last_fail = fails.get(sym, {}).get("at", 0)
        if time.time() - last_fail < max_age_hours * 3600 or time.time() - t0 > budget_s or (tried >= 3 and ok == 0):
            status[sym] = "cached" if f.exists() else "later"
            continue
        tried += 1
        last_err = ""
        for name, fn, url in sources:
            try:
                df = fn(sym)
                if len(df) < 300:
                    raise DataError(f"only {len(df)} rows")
                if (df["adj_close"] <= 0).any():
                    raise DataError("non-positive prices")
                df.to_csv(f)
                log_source(name, "etf daily", sym, f"{df.index[0]:%Y-%m-%d}..{df.index[-1]:%Y-%m-%d}", len(df), "ok",
                           url.format(sym=sym.lower()) if "{sym}" in url else url)
                status[sym] = name
                fails.pop(sym, None)
                ok += 1
                break
            except Exception as e:  # noqa: BLE001
                last_err = f"{name}: {e}"
                log_source(name, "etf daily", sym, f"..{now_utc():%Y-%m-%d}", 0, f"failed: {e}"[:120],
                           url.format(sym=sym.lower()) if "{sym}" in url else url)
        else:
            status[sym] = "failed: " + last_err
            fails[sym] = {"at": time.time(), "error": last_err[:200]}
        time.sleep(0.5)
    write_json(fails_p, fails)
    return status


def load(symbols: list[str]) -> pd.DataFrame:
    """Adjusted daily closes, one column per ETF, aligned on US trading days."""
    d = paths().data / "clean" / "etf"
    cols = {}
    for sym in symbols:
        f = d / f"{sym}.csv"
        if f.exists():
            cols[sym] = pd.read_csv(f, index_col="date", parse_dates=True)["adj_close"]
    return pd.DataFrame(cols).sort_index()
