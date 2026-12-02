"""Gate 8: permutation tests (Timothy Masters' method). Can the same tuning find an "edge" in fake
price histories that keep every coin's statistics but have every real pattern destroyed?

* In-sample: shuffle each coin's whole history, re-tune the full variant grid, keep the best score
  (t-stat of net R per trade). p = (shuffles that beat the real best + 1) / (shuffles + 1).
* Walk-forward: keep each coin's first training window, shuffle everything after it, run the full
  walk-forward (re-tuning every window). Compare out-of-sample mean R per trade.

Only strategies that pass gates 1-7 and the Skeptic get here. The work runs in chunks between hourly
desk runs (bot/loop.sh), resumes across runs, and stops early once the result is decided either way.
"""
from __future__ import annotations

import json
import os
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import book, notify
from .core import log_line, now_utc, paths, read_json, write_json
from .engine import Costs
from .features import add_features
from .quant import run_variant, walk_forward
from .stats import t_stat
from .strategies.library import BY_ID

RAW = ("open", "high", "low", "close")
JOBS = "permutation_jobs.json"


# ---------------------------------------------------------------- shuffling

def permute_bars(raw: pd.DataFrame, rng: np.random.Generator, keep: int = 0) -> pd.DataFrame:
    """Masters' bar permutation for one coin. Bars before `keep` stay as they are. After it, each bar's
    shape (high, low, close relative to its open, plus volume, funding and open interest) is shuffled,
    and the gaps from one close to the next open are shuffled separately. The first and last price and
    the distribution of moves are preserved; every time pattern is destroyed."""
    df = raw.copy()
    n = len(df)
    start = max(int(keep), 1)
    if n - start < 3:
        return df
    lo, lh, ll, lc = (np.log(df[c].to_numpy(float)) for c in RAW)
    gap = lo[start:] - lc[start - 1:-1]
    rh, rl, rc = lh[start:] - lo[start:], ll[start:] - lo[start:], lc[start:] - lo[start:]
    p_bar = rng.permutation(n - start)
    p_gap = rng.permutation(n - start)
    gap, rh, rl, rc = gap[p_gap], rh[p_bar], rl[p_bar], rc[p_bar]
    o, h, l, c = lo.copy(), lh.copy(), ll.copy(), lc.copy()
    prev = lc[start - 1]
    for i in range(n - start):  # rebuild the path bar by bar
        j = start + i
        o[j] = prev + gap[i]
        h[j], l[j], c[j] = o[j] + rh[i], o[j] + rl[i], o[j] + rc[i]
        prev = c[j]
    for col, arr in zip(RAW, (o, h, l, c)):
        df[col] = np.exp(arr)
    others = [col for col in df.columns if col not in RAW]
    if others:
        tail = df.iloc[start:][others].to_numpy()[p_bar]
        df.iloc[start:, [df.columns.get_loc(x) for x in others]] = tail
    return df


def _shuffled_pool(raw_pool: dict, cfg: dict, seed: int, keep_months: int | None) -> dict:
    out = {}
    for sym, raw in raw_pool.items():
        rng = np.random.default_rng([seed, zlib.crc32(sym.encode())])
        keep = 0
        if keep_months:
            first = raw.index[0] + pd.DateOffset(months=keep_months)
            keep = int(raw.index.searchsorted(first))
        df = add_features(permute_bars(raw, rng, keep), cfg)
        df.attrs.update(raw.attrs)
        out[sym] = df
    return out


# ---------------------------------------------------------------- the two scores

def best_in_sample(strat, pool: dict, costs: Costs, cfg: dict) -> float:
    """Best t-stat of net R per trade over the whole grid, on the whole history (the tuning step)."""
    best = -np.inf
    for p in strat.variants():
        t = run_variant(strat, pool, p, costs, expiry=cfg["execution"]["limit_expiry_bars"])
        if len(t) >= cfg["research"]["min_train_trades"]:
            best = max(best, t_stat(t["r"].to_numpy()))
    return float(best)


def walk_forward_mean(strat, pool: dict, costs: Costs, cfg: dict) -> float:
    oos = walk_forward(strat, pool, costs, cfg)["oos"]
    return float(oos["r"].mean()) if len(oos) else -np.inf


# ---------------------------------------------------------------- workers (forked, share the pool)

_W: dict = {}


def _work(task: tuple) -> tuple:
    kind, seed = task
    strat, cfg, costs = BY_ID[_W["sid"]], _W["cfg"], _W["costs"]
    if kind == "is":
        val = best_in_sample(strat, _shuffled_pool(_W["raw"], cfg, seed, None), costs, cfg)
    else:
        val = walk_forward_mean(strat, _shuffled_pool(_W["raw"], cfg, seed, cfg["research"]["train_months"]), costs, cfg)
    return kind, seed, val


# ---------------------------------------------------------------- jobs

def _jobs() -> dict:
    return read_json(paths().state / JOBS, {})


def pending() -> list[str]:
    return [sid for sid, j in _jobs().items() if j.get("status") == "pending"]


def request(sid: str, backtest_id: str, cfg: dict) -> None:
    jobs = _jobs()
    jobs[sid] = {"status": "pending", "backtest_id": backtest_id, "created": now_utc().isoformat(timespec="seconds"),
                 "is": [], "wf": [], "real_is": None, "real_wf": None}
    write_json(paths().state / JOBS, jobs)
    pc = cfg["research"]["permutation"]
    notify.send("alerts", f"{sid} passed gates 1-7 and the Skeptic. Last check before paper: the permutation test "
                          f"({pc['in_sample_runs']} shuffled histories re-tuned, then {pc['walk_forward_runs']} "
                          f"shuffled walk-forwards). Runs between hourly checks; about an hour unless it fails early.")


def _limits(pc: dict) -> tuple[int, int]:
    """Most shuffles allowed to beat the real result and still pass: (k+1)/(N+1) < p."""
    k_is = int(np.ceil(pc["in_sample_p"] * (pc["in_sample_runs"] + 1))) - 2
    k_wf = int(np.ceil(pc["walk_forward_p"] * (pc["walk_forward_runs"] + 1))) - 2
    return max(k_is, 0), max(k_wf, 0)


def _state(job: dict, pc: dict) -> str:
    k_is, k_wf = _limits(pc)
    beat_is = sum(v >= job["real_is"] for v in job["is"])
    beat_wf = sum(v >= job["real_wf"] for v in job["wf"])
    if beat_is > k_is:
        return "fail_is"
    if len(job["is"]) < pc["in_sample_runs"]:
        return "run_is"
    if beat_wf > k_wf:
        return "fail_wf"
    if len(job["wf"]) < pc["walk_forward_runs"]:
        return "run_wf"
    return "pass"


def step(cfg: dict, budget_s: float) -> bool:
    """Work on the oldest pending job for up to budget_s. Returns True if work remains."""
    todo = pending()
    if not todo:
        return False
    t0 = time.time()
    sid = todo[0]
    jobs = _jobs()
    job = jobs[sid]
    pc = cfg["research"]["permutation"]
    from .research import load_research_frames  # local import: research imports this module
    from .data.store import research_frame
    pool, _traded, _ph = load_research_frames(cfg)
    raw = {}
    for sym, df in pool.items():
        r = research_frame(sym)
        r.attrs.update(df.attrs)
        raw[sym] = r
    strat, costs = BY_ID[sid], Costs.from_cfg(cfg)
    if job["real_is"] is None:
        job["real_is"] = best_in_sample(strat, pool, costs, cfg)
        job["real_wf"] = walk_forward_mean(strat, pool, costs, cfg)
        write_json(paths().state / JOBS, jobs)
    _W.update(sid=sid, cfg=cfg, costs=costs, raw=raw)
    workers = max(1, min(int(pc.get("workers", 0)) or (os.cpu_count() or 1), 8))
    base = zlib.crc32(sid.encode())
    with ProcessPoolExecutor(max_workers=workers) as ex:
        while time.time() - t0 < budget_s:
            state = _state(job, pc)
            if state not in ("run_is", "run_wf"):
                break
            kind = "is" if state == "run_is" else "wf"
            need = (pc["in_sample_runs"] - len(job["is"])) if kind == "is" else (pc["walk_forward_runs"] - len(job["wf"]))
            done = len(job[kind])
            tasks = [(kind, base + (0 if kind == "is" else 100_000) + done + i) for i in range(min(workers, need))]
            for k, _seed, val in ex.map(_work, tasks):
                job[k].append(val)
            write_json(paths().state / JOBS, jobs)
    state = _state(job, pc)
    if state in ("pass", "fail_is", "fail_wf"):
        _finish(sid, job, state, cfg)
        jobs[sid] = job
        write_json(paths().state / JOBS, jobs)
    log_line(f"permutation {sid}: {len(job['is'])}/{pc['in_sample_runs']} in-sample, "
             f"{len(job['wf'])}/{pc['walk_forward_runs']} walk-forward, state {state}, {time.time() - t0:.0f}s")
    return bool(pending())


def _p(vals: list, real: float) -> float:
    return (sum(v >= real for v in vals) + 1) / (len(vals) + 1)


def _finish(sid: str, job: dict, state: str, cfg: dict) -> None:
    from .research import write_strategy_card
    strat = BY_ID[sid]
    p_is, p_wf = _p(job["is"], job["real_is"]), (_p(job["wf"], job["real_wf"]) if job["wf"] else None)
    passed = state == "pass"
    job.update(status="passed" if passed else "failed", finished=now_utc().isoformat(timespec="seconds"),
               p_in_sample=p_is, p_walk_forward=p_wf)
    detail = (f"in-sample: real best t-stat {job['real_is']:.2f}, p = {p_is:.3f} over {len(job['is'])} shuffled "
              f"histories; walk-forward: real OOS {job['real_wf']:+.3f}R/trade, "
              + (f"p = {p_wf:.3f} over {len(job['wf'])} shuffles" if p_wf is not None else "not run (failed in-sample)"))
    folder = paths().backtests / job["backtest_id"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "permutation.json").write_text(json.dumps(job, indent=1, default=float))
    hist = np.histogram([v for v in job["is"] if np.isfinite(v)], bins=12)
    (folder / "permutation.md").write_text(
        f"# Gate 8: permutation test, {sid} {strat.name}\n\n**{'PASS' if passed else 'FAIL'}**: {detail}\n\n"
        f"Pass needs p < {cfg['research']['permutation']['in_sample_p']} in-sample and "
        f"p < {cfg['research']['permutation']['walk_forward_p']} walk-forward.\n\n"
        "In-sample best t-stat on shuffled histories (count per bin; the real value is marked):\n\n"
        + "\n".join(f"- {lo:+.2f} to {hi:+.2f}: {n}{'  <- real' if lo <= job['real_is'] < hi else ''}"
                    for lo, hi, n in zip(hist[1][:-1], hist[1][1:], hist[0]))
        + (f"\n- real {job['real_is']:+.2f} is above every bin" if job["real_is"] >= hist[1][-1] else "") + "\n")
    if passed:
        book.set_status(sid, "survivor", permutation=detail, note=f"passed gate 8 permutation ({job['backtest_id']})")
        notify.send("alerts", f"{sid} {strat.name} PASSED the permutation test. {detail}. "
                              "It joins the shortlist at the 5 a.m. ranking.")
    else:
        book.set_status(sid, "killed", killed_on=now_utc().isoformat(), passed_all=False,
                        note=f"failed 8. Permutation ({job['backtest_id']})")
        p = paths().root / "killed.md"
        with open(p, "a") as f:
            f.write(f"| {now_utc():%Y-%m-%d} | {sid} {strat.name} | 8. Permutation | {detail} | {job['backtest_id']} |\n")
        notify.send("alerts", f"{sid} {strat.name} FAILED the permutation test: the same tuning found as good a "
                              f"result in shuffled, pattern-free price histories. {detail}. Killed.")
    write_strategy_card(strat, book.get(sid), None)
