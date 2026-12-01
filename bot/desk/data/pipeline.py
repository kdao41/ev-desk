"""Night 2 backfill (resumable, time-boxed) and the hourly live refresh."""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta

import pandas as pd

from ..core import UTC, log_line, now_utc, paths, read_json, write_json
from . import binance_archive as bn
from . import coinbase as cb
from . import hyperliquid as hl
from .integrity import clean_candles, write_integrity_log
from .net import DataError, log_source
from .store import live_dir, read_csv_ts, read_partitioned, research_dir, write_partitioned


def _state_path():
    return paths().state / "backfill.json"


def all_coins(cfg: dict) -> list[dict]:
    return list(cfg["universe"]) + list(cfg.get("research_coins", []))


def _replace_partitions(df: pd.DataFrame, base, freq: str) -> None:
    """Overwrite the partitions that df covers (used after cleaning, so dropped bars really go)."""
    base.mkdir(parents=True, exist_ok=True)
    key = (lambda t: f"{t:%Y}") if freq == "Y" else (lambda t: f"{t:%Y-%m}")
    keys = pd.Series([key(t) for t in df.index], index=df.index)
    for k, grp in df.groupby(keys.values):
        grp.to_csv(base / f"{k}.csv", index_label="time_utc", date_format="%Y-%m-%dT%H:%M:%SZ")


CLEAN_VERSION = 2  # v2: extremes with real volume behind them are kept (v1 dropped real crash bars)


def needs_backfill(cfg: dict) -> bool:
    """True until every coin has history to the last complete month (new coins and new months too)."""
    st = read_json(_state_path(), {})
    if not st.get("complete") or st.get("clean_version") != CLEAN_VERSION:
        return True
    ly, lm = bn.last_complete_month(now_utc().date())
    want = f"{ly}-{lm:02d}"
    return any(st.get("done", {}).get(f"{c['symbol']}:candles") != want for c in all_coins(cfg))


def _backfill_coin(cfg, coin, st, start, end_month, ly, lm, out_of_time, universe_syms) -> None:
    sym = coin["symbol"]
    # ---- candles
    key = f"{sym}:candles"
    if st["done"].get(key) != f"{ly}-{lm:02d}":
        if st["binance_ok"] and coin.get("binance"):
            last = st["done"].get(key)
            first = start if not last else (date.fromisoformat(last + "-01") + timedelta(days=32)).replace(day=1)
            chunks = []
            for y, m in bn.months(first, end_month):
                if out_of_time():
                    break
                try:
                    chunks.append(bn.klines_month(coin["binance"], y, m))
                except DataError as e:
                    log_line(f"{sym} {y}-{m:02d} klines failed twice: {e}")
                    break
                st["done"][key] = f"{y}-{m:02d}"
                write_json(_state_path(), st)
            if chunks:
                write_partitioned(pd.concat(chunks), research_dir(sym, "candles_1h"), "Y")
        elif coin.get("coinbase"):
            try:
                have = read_partitioned(research_dir(sym, "candles_1h"))
                s = have.index[-1].to_pydatetime() if len(have) else datetime(start.year, start.month, start.day, tzinfo=UTC)
                e = datetime(ly, lm, 1, tzinfo=UTC) + timedelta(days=32)
                e = e.replace(day=1)
                df = cb.candles_1h(coin["coinbase"], s, min(e, now_utc()))
                write_partitioned(df, research_dir(sym, "candles_1h"), "Y")
                st["done"][key] = f"{ly}-{lm:02d}"
            except DataError as e:
                log_line(f"{sym} coinbase candles failed twice: {e}")
        else:
            log_source("none", "candles 1h", sym, "-", 0, "skipped: no reachable source", "-")
            st["done"][key] = f"{ly}-{lm:02d}"
        write_json(_state_path(), st)
    if out_of_time():
        return
    # ---- funding (needed for funding strategies and their robustness check)
    fkey = f"{sym}:funding"
    if st["binance_ok"] and coin.get("binance") and st["done"].get(fkey) != f"{ly}-{lm:02d}":
        last = st["done"].get(fkey)
        first = start if not last else (date.fromisoformat(last + "-01") + timedelta(days=32)).replace(day=1)
        chunks = []
        for y, m in bn.months(first, end_month):
            if out_of_time():
                break
            try:
                chunks.append(bn.funding_month(coin["binance"], y, m))
            except DataError as e:
                log_line(f"{sym} funding {y}-{m:02d} failed twice: {e}")
                break
            st["done"][fkey] = f"{y}-{m:02d}"
        if chunks:
            write_partitioned(pd.concat(chunks), research_dir(sym, "funding"), "Y")
        write_json(_state_path(), st)
    # ---- open interest (universe only; daily files, resumable)
    okey = f"{sym}:oi"
    if st["binance_ok"] and sym in set(cfg.get("oi_history", ["BTC", "ETH"])) and coin.get("binance") and not out_of_time():
        last = st["done"].get(okey)
        day = (date.fromisoformat(last) + timedelta(days=1)) if last else max(start, date(2021, 12, 1))
        stop_day = now_utc().date() - timedelta(days=2)
        chunks, fetched = [], 0
        while day <= stop_day and fetched < 300 and not out_of_time():
            try:
                d = bn.metrics_day(coin["binance"], day)
            except DataError as e:
                log_line(f"{sym} metrics {day} failed twice: {e}")
                break
            if not d.empty:
                chunks.append(d.resample("1h").last())
            st["done"][okey] = day.isoformat()
            day += timedelta(days=1)
            fetched += 1
        if chunks:
            df = pd.concat(chunks)
            write_partitioned(df, research_dir(sym, "oi"), "Y")
            log_source("binance-archive", "um metrics (OI, hourly last)", coin["binance"],
                       f"{df.index[0]:%Y-%m-%d}..{df.index[-1]:%Y-%m-%d}", len(df), "ok sha256",
                       f"{bn.BASE}/daily/metrics/{coin['binance']}/")
        write_json(_state_path(), st)


def backfill(cfg: dict, budget_s: float = 1500) -> dict:
    t0 = time.time()
    st = read_json(_state_path(), {"done": {}, "binance_ok": None, "complete": False})
    if st.get("clean_version") != CLEAN_VERSION:
        # the cleaning rules changed: download candles again so bars dropped by older rules come back
        st["done"] = {k: v for k, v in st.get("done", {}).items() if not k.endswith(":candles")}
        st["clean_version"] = CLEAN_VERSION
        st["complete"] = False
        write_json(_state_path(), st)
        log_line(f"data cleaning rules v{CLEAN_VERSION}: re-downloading research candles")
    out_of_time = lambda: time.time() - t0 > budget_s  # noqa: E731
    if st.get("binance_ok") is None:
        ok, why = bn.probe()
        st["binance_ok"] = ok
        st["binance_probe"] = why
        log_line(f"binance archive probe: {ok} ({why})")
    start = date.fromisoformat(cfg["history_start"])
    ly, lm = bn.last_complete_month(now_utc().date())
    end_month = date(ly, lm, 1)
    reports = []
    universe_syms = {c["symbol"] for c in cfg["universe"]}

    for coin in all_coins(cfg):
        try:
            _backfill_coin(cfg, coin, st, start, end_month, ly, lm, out_of_time, universe_syms)
        except Exception as e:  # noqa: BLE001 - a malformed file or odd listing skips this coin only
            log_line(f"{coin['symbol']} backfill error (skipped this run): {e!r}")
            log_source("backfill", "coin", coin["symbol"], "-", 0, f"error: {e!r}"[:120], "-")
        write_json(_state_path(), st)
        if out_of_time():
            break

    # ---- Hyperliquid live history for the traded universe (5,000-bar limit: save it now)
    for coin in cfg["universe"]:
        sym = coin["symbol"]
        if out_of_time():
            break
        if not st["done"].get(f"{sym}:hl_candles"):
            try:
                df = hl.candles(sym, now_utc() - timedelta(hours=4990))
                df, rep = clean_candles(df, sym, "hyperliquid")
                reports.append(rep)
                write_partitioned(df, live_dir(sym, "candles_1h"), "M")
                st["done"][f"{sym}:hl_candles"] = now_utc().isoformat()
            except DataError as e:
                log_line(f"{sym} hyperliquid candles failed twice: {e}")
        if not st["done"].get(f"{sym}:hl_funding"):
            try:
                fstart = datetime(2023, 5, 1, tzinfo=UTC) if not st["binance_ok"] else now_utc() - timedelta(days=90)
                f = hl.funding_history(sym, fstart)
                write_partitioned(f, live_dir(sym, "funding"), "M")
                st["done"][f"{sym}:hl_funding"] = now_utc().isoformat()
            except DataError as e:
                log_line(f"{sym} hyperliquid funding failed twice: {e}")
        write_json(_state_path(), st)

    # ---- if the Binance archive is blocked, other coins' funding comes from Hyperliquid (2023+)
    #      so the funding strategies' "other coins" robustness check is still testable
    if not st["binance_ok"]:
        for coin in cfg.get("research_coins", []):
            sym = coin["symbol"]
            if coin.get("delisted") or st["done"].get(f"{sym}:hl_funding_rob") or out_of_time():
                continue
            try:
                f = hl.funding_history(sym, datetime(2023, 5, 1, tzinfo=UTC))
                write_partitioned(f, research_dir(sym, "funding"), "Y")
            except Exception as e:  # noqa: BLE001 - one coin (e.g. not listed there) never blocks the rest
                log_line(f"{sym} hyperliquid funding (research pool) skipped: {e!r}")
                log_source("hyperliquid", "fundingHistory", sym, "-", 0, f"skipped: {e!r}"[:120], "-")
            st["done"][f"{sym}:hl_funding_rob"] = now_utc().isoformat()
            write_json(_state_path(), st)

    # ---- integrity pass over each research series (final clean, rewrite, log)
    if not out_of_time():
        for coin in all_coins(cfg):
            sym = coin["symbol"]
            base = research_dir(sym, "candles_1h")
            raw = read_partitioned(base)
            if raw.empty:
                continue
            cleaned, rep = clean_candles(raw, sym, "binance" if st["binance_ok"] else "coinbase")
            reports.append(rep)
            if len(cleaned) < len(raw):
                for f in base.glob("*.csv"):
                    f.unlink()
                _replace_partitions(cleaned, base, "Y")
    if reports:
        write_integrity_log(reports)

    done_all = all(st["done"].get(f"{c['symbol']}:candles") == f"{ly}-{lm:02d}" for c in all_coins(cfg)) \
        and all(st["done"].get(f"{c['symbol']}:hl_candles") for c in cfg["universe"])
    st["complete"] = bool(done_all)
    st["last_run"] = now_utc().isoformat()
    write_json(_state_path(), st)
    return {"complete": st["complete"], "binance_ok": st["binance_ok"], "elapsed_s": round(time.time() - t0),
            "reports": reports}


def oi_progress(cfg: dict, budget_s: float = 240) -> None:
    """Hourly, after the main download: a few minutes more of daily open-interest files (BTC, ETH) until
    they reach the present, so the OI strategy (S06) gets its history without holding up research."""
    st = read_json(_state_path(), {})
    if not st.get("binance_ok"):
        return
    t0 = time.time()
    ly, lm = bn.last_complete_month(now_utc().date())
    start = date.fromisoformat(cfg["history_start"])
    wanted = set(cfg.get("oi_history", ["BTC", "ETH"]))
    for coin in all_coins(cfg):
        if coin["symbol"] not in wanted:
            continue
        last = st.get("done", {}).get(f"{coin['symbol']}:oi")
        if last and date.fromisoformat(last) >= now_utc().date() - timedelta(days=3):
            continue
        try:
            _backfill_coin(cfg, coin, st, start, date(ly, lm, 1), ly, lm,
                           lambda: time.time() - t0 > budget_s, set())
        except Exception as e:  # noqa: BLE001
            log_line(f"{coin['symbol']} open-interest download error (retried next hour): {e!r}")
        write_json(_state_path(), st)
        if time.time() - t0 > budget_s:
            break


def live_refresh(cfg: dict) -> dict:
    """Hourly: new closed Hyperliquid bars, funding, and an OI/mark/volume snapshot per market."""
    status = {"ok": [], "failed": {}, "meta": {}}
    syms = [c["symbol"] for c in cfg["universe"]]
    try:
        snap, meta = hl.snapshot(syms)
        have = set(snap.index.get_level_values(0))
        for sym in syms:
            if sym not in have:
                status["failed"][sym] = "not in Hyperliquid's list"
                continue
            write_partitioned(snap.loc[[sym]].droplevel(0), live_dir(sym, "ctx"), "M")
            status["meta"][sym] = meta.get(sym, {})
        write_json(paths().state / "meta.json", status["meta"])
    except (DataError, KeyError, ValueError) as e:
        status["failed"]["snapshot"] = str(e)
    for sym in syms:
        try:
            base = live_dir(sym, "candles_1h")
            have = read_partitioned(base)
            since = (have.index[-1] - pd.Timedelta(hours=3)).to_pydatetime() if len(have) else now_utc() - timedelta(hours=4990)
            new = hl.candles(sym, since)
            if not len(have):
                time.sleep(15)  # a first 5,000-bar download is heavy; pace new coins under Hyperliquid's rate limit
            # merge with this month and last month, clean, and rewrite those partitions
            recent_keys = {f"{t:%Y-%m}" for t in new.index} | {f"{now_utc():%Y-%m}"}
            old = [read_csv_ts(base / f"{k}.csv") for k in sorted(recent_keys) if (base / f"{k}.csv").exists()]
            merged = pd.concat(old + [new]) if old else new
            merged = merged[~merged.index.duplicated(keep="last")].sort_index()
            cleaned, rep = clean_candles(merged, sym, "hyperliquid")
            if rep.get("bad_prints_dropped") or rep.get("bad_ohlc_dropped") or rep.get("zero_volume_dropped"):
                write_integrity_log([rep])
            _replace_partitions(cleaned[["open", "high", "low", "close", "volume"]], base, "M")
            fb = live_dir(sym, "funding")
            fh = read_partitioned(fb)
            fs = (fh.index[-1] - pd.Timedelta(hours=2)).to_pydatetime() if len(fh) else now_utc() - timedelta(days=90)
            write_partitioned(hl.funding_history(sym, fs), fb, "M")
            status["ok"].append(sym)
        except DataError as e:
            status["failed"][sym] = str(e)
    return status
