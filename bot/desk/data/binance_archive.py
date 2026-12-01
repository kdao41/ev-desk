"""Binance bulk archive (data.binance.vision): USD-M perp klines, funding and open-interest metrics.
Binance's live futures API blocks US IPs (HTTP 451); whether the static archive answers from
GitHub's US runners is tested on the first run and logged in data/sources.md either way."""
from __future__ import annotations

import hashlib
import io
import zipfile
from datetime import date, timedelta

import pandas as pd

from ..core import paths
from .net import DataError, log_source, request

BASE = "https://data.binance.vision/data/futures/um"


def _get_zip(url: str) -> bytes | None:
    r = request("GET", url, timeout=60)
    if r.status_code == 404:
        return None
    blob = r.content
    ck = request("GET", url + ".CHECKSUM", timeout=20)
    if ck.status_code == 200 and ck.text.strip():
        want = ck.text.split()[0].strip().lower()
        got = hashlib.sha256(blob).hexdigest()
        if want != got:
            raise DataError(f"checksum mismatch for {url}")
    raw = paths().raw / url.split("/data/", 1)[1]
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_bytes(blob)  # data/raw is git-ignored; data/clean holds the checked result
    return blob


def _read_csv_from_zip(blob: bytes, names: list[str]) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = z.namelist()[0]
        txt = z.read(name).decode()
    first = txt.split("\n", 1)[0]
    has_header = any(ch.isalpha() for ch in first.split(",")[0])
    return pd.read_csv(io.StringIO(txt), header=0 if has_header else None,
                       names=None if has_header else names)


def _ts(col: pd.Series) -> pd.DatetimeIndex:
    v = pd.to_numeric(col, errors="coerce")
    unit = "us" if v.dropna().gt(1e14).any() else "ms"
    return pd.to_datetime(v.astype("int64"), unit=unit, utc=True)


def months(start: date, end: date):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


KLINE_COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
              "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]


def klines_month(sym: str, y: int, m: int) -> pd.DataFrame:
    url = f"{BASE}/monthly/klines/{sym}/1h/{sym}-1h-{y}-{m:02d}.zip"
    blob = _get_zip(url)
    if blob is None:
        log_source("binance-archive", "um klines 1h", sym, f"{y}-{m:02d}", 0, "404 (not listed that month)", url)
        return pd.DataFrame()
    d = _read_csv_from_zip(blob, KLINE_COLS)
    d.index = _ts(d["open_time"])
    out = d[["open", "high", "low", "close", "volume"]].astype(float)
    log_source("binance-archive", "um klines 1h", sym, f"{y}-{m:02d}", len(out), "ok sha256", url)
    return out


def funding_month(sym: str, y: int, m: int) -> pd.DataFrame:
    url = f"{BASE}/monthly/fundingRate/{sym}/{sym}-fundingRate-{y}-{m:02d}.zip"
    blob = _get_zip(url)
    if blob is None:
        log_source("binance-archive", "um fundingRate", sym, f"{y}-{m:02d}", 0, "404", url)
        return pd.DataFrame()
    d = _read_csv_from_zip(blob, ["calc_time", "funding_interval_hours", "last_funding_rate"])
    d.index = _ts(d["calc_time"])
    out = pd.DataFrame({"rate": d["last_funding_rate"].astype(float),
                        "interval_h": d["funding_interval_hours"].astype(float), "source": "binance"},
                       index=d.index)
    log_source("binance-archive", "um fundingRate", sym, f"{y}-{m:02d}", len(out), "ok sha256", url)
    return out


def metrics_day(sym: str, day: date) -> pd.DataFrame:
    url = f"{BASE}/daily/metrics/{sym}/{sym}-metrics-{day:%Y-%m-%d}.zip"
    blob = _get_zip(url)
    if blob is None:
        return pd.DataFrame()
    d = _read_csv_from_zip(blob, ["create_time", "symbol", "sum_open_interest", "sum_open_interest_value",
                                  "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
                                  "count_long_short_ratio", "sum_taker_long_short_vol_ratio"])
    d.index = pd.to_datetime(d["create_time"], utc=True)
    return pd.DataFrame({"oi": d["sum_open_interest"].astype(float),
                         "oi_value": d["sum_open_interest_value"].astype(float)}, index=d.index)


def probe() -> tuple[bool, str]:
    """Can this machine reach the archive? Used by the first run and the self-test."""
    url = f"{BASE}/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2024-01.zip"
    try:
        r = request("GET", url + ".CHECKSUM", timeout=20)
        return r.status_code == 200, f"HTTP {r.status_code}"
    except DataError as e:
        return False, str(e)


def last_complete_month(today: date) -> tuple[int, int]:
    first = today.replace(day=1) - timedelta(days=1)
    return first.year, first.month
