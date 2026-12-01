"""HTTP with exactly one retry (section 8, rule 7: retry once, never loop) and source logging."""
from __future__ import annotations

import time

import requests

from ..core import append_csv, log_event, now_utc, paths

UA = {"User-Agent": "ev-desk/1.0 (paper research bot)"}
SOURCE_FIELDS = ["downloaded_utc", "source", "dataset", "symbol", "range", "rows", "status", "url"]


class DataError(RuntimeError):
    pass


def _once(method: str, url: str, **kw):
    r = requests.request(method, url, timeout=kw.pop("timeout", 25), headers=UA, **kw)
    if r.status_code == 404:
        return r  # "no such file" is an answer, not a failure
    if r.status_code == 429:
        time.sleep(5)
    r.raise_for_status()
    return r


def request(method: str, url: str, **kw):
    try:
        return _once(method, url, **kw)
    except Exception as first:  # noqa: BLE001
        time.sleep(2)
        try:
            return _once(method, url, **kw)
        except Exception as second:  # noqa: BLE001
            log_event("error", f"{method} {url} failed twice: {second!r} (first: {first!r})")
            raise DataError(f"{url}: {second!r}") from second


def log_source(source: str, dataset: str, symbol: str, rng: str, rows: int, status: str, url: str) -> None:
    """data/sources.md is a markdown table that grows one row per download."""
    p = paths().data / "sources.md"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# Data sources\n\nEvery download, with source and download time (section 5, rule 1).\n"
                     "All timestamps are UTC.\n\n| downloaded (UTC) | source | dataset | symbol | range | rows | status | url |\n"
                     "|---|---|---|---|---|---|---|---|\n")
    t = now_utc().isoformat(timespec="seconds")
    with open(p, "a") as f:
        f.write(f"| {t} | {source} | {dataset} | {symbol} | {rng} | {rows} | {status} | {url} |\n")
    append_csv(paths().data / "sources.csv", {"downloaded_utc": t, "source": source, "dataset": dataset,
                                              "symbol": symbol, "range": rng, "rows": rows,
                                              "status": status, "url": url}, SOURCE_FIELDS)
