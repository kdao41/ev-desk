"""Daily ETF prices for the multi-market trend test: Yahoo Finance's chart API (dividend- and
split-adjusted closes), with Stooq's CSV as the fallback. Stored as data/clean/etf/<SYMBOL>.csv
(date, open, high, low, close, adj_close, volume), one row per US trading day."""
from __future__ import annotations

import io
import time

import pandas as pd
import requests

from ..core import now_utc, paths, read_json, write_json
from .net import DataError, log_source

BROWSER = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/126.0 Safari/537.36", "Accept": "application/json,text/csv,*/*"}
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
STOOQ = "https://stooq.com/q/d/l/"


def _yahoo(sym: str) -> pd.DataFrame:
    url = YAHOO.format(sym=sym)
    r = None
    for host in ("query1", "query2"):
        r = requests.get(url.replace("query1", host), timeout=(5, 12), headers=BROWSER,
                         params={"period1": 0, "period2": int(time.time()) + 86400, "interval": "1d",
                                 "events": "div,split", "includeAdjustedClose": "true"})
        if r.status_code == 200:
            break
        time.sleep(2)
    if r is None or r.status_code != 200:
        raise DataError(f"yahoo {sym}: HTTP {getattr(r, 'status_code', '?')}")
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
    df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
                       "adj_close": adj, "volume": q["volume"]},
                      index=pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize()
                      .tz_localize(None))
    df.index.name = "date"
    return df.dropna(subset=["close", "adj_close"])


def _stooq(sym: str) -> pd.DataFrame:
    r = requests.get(STOOQ, params={"s": f"{sym.lower()}.us", "i": "d"}, timeout=(5, 12), headers=BROWSER)
    if r.status_code != 200 or not r.text.startswith("Date"):
        raise DataError(f"stooq {sym}: HTTP {r.status_code}")
    df = pd.read_csv(io.StringIO(r.text), parse_dates=["Date"]).rename(columns=str.lower).set_index("date")
    df["adj_close"] = df["close"]  # Stooq's history is already adjusted
    return df[["open", "high", "low", "close", "adj_close", "volume"]].dropna(subset=["close"])


def refresh(symbols: list[str], max_age_hours: float = 6, budget_s: float = 120) -> dict:
    """Download each ETF's full daily history again if the stored copy is older than max_age_hours.
    Never spends more than budget_s; after a symbol fails it waits max_age_hours before trying it again,
    and if the first three attempts all fail the sources are treated as down for this run.
    Returns {symbol: "yahoo" | "stooq" | "cached" | "later" | "failed: ..."}."""
    out_dir = paths().data / "clean" / "etf"
    out_dir.mkdir(parents=True, exist_ok=True)
    fails_p = paths().state / "etf_failures.json"
    fails = read_json(fails_p, {})
    status, t0, tried, ok = {}, time.time(), 0, 0
    for sym in symbols:
        last_fail = fails.get(sym, {}).get("at", 0)
        if time.time() - last_fail < max_age_hours * 3600 or time.time() - t0 > budget_s or (tried >= 3 and ok == 0):
            status[sym] = "cached" if (out_dir / f"{sym}.csv").exists() else "later"
            continue
        f = out_dir / f"{sym}.csv"
        if f.exists() and (time.time() - f.stat().st_mtime) < max_age_hours * 3600:
            status[sym] = "cached"
            continue
        last_err = ""
        tried += 1
        for name, fn, url in (("yahoo", _yahoo, YAHOO.format(sym=sym)), ("stooq", _stooq, STOOQ)):
            try:
                df = fn(sym)
                if len(df) < 300:
                    raise DataError(f"only {len(df)} rows")
                bad = (df["adj_close"] <= 0).sum()
                if bad:
                    raise DataError(f"{bad} non-positive prices")
                df.to_csv(f)
                log_source(name, "etf daily", sym, f"{df.index[0]:%Y-%m-%d}..{df.index[-1]:%Y-%m-%d}", len(df), "ok", url)
                status[sym] = name
                fails.pop(sym, None)
                ok += 1
                break
            except Exception as e:  # noqa: BLE001
                last_err = f"{name}: {e}"
                log_source(name, "etf daily", sym, f"..{now_utc():%Y-%m-%d}", 0, f"failed: {e}"[:120], url)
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
