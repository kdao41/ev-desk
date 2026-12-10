"""Machinery tests for S12-S13 (idea session 2026-12-10). Synthetic prices only: nothing here is a result.

* signals fire only at the closes of each strategy's own timeframe (the daily 23:00 bar for S12, the
  Sunday 23:00 bar for the weekly S13);
* removing or changing future bars never changes a past signal (no look-ahead), at day-aligned and
  mid-day cuts, with prices, funding and open interest all bent after the cut;
* each signal follows its written rule: S12's setup (open-interest build, flat week) and its side (against
  the side paying funding); S13 is exactly S10 when funding sits at the baseline, and its gate only
  removes trades.
"""
from __future__ import annotations

import numpy as np
import pytest

from desk.core import load_config
from desk.features import add_features
from desk.strategies.library import BY_ID, _FUND_BASE
from tests.fixtures import synthetic_frame

NEW = ("S12", "S13")
HOURS = 24 * 500


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def raw():
    df = synthetic_frame(hours=HOURS, seed=11, start="2022-01-03", price=100.0)
    # livelier open interest than the fixture's default, so week-long builds of 5-10% actually happen
    rng = np.random.default_rng(12)
    df["oi"] = 1e5 * np.exp(np.cumsum(rng.normal(0, 0.006, len(df))))
    df["oi_chg1"] = df["oi"] / df["oi"].shift(1) - 1
    return df


@pytest.fixture(scope="module")
def full(cfg, raw):
    return add_features(raw, cfg)


def _all_signals(sid, df):
    s = BY_ID[sid]
    return [(tuple(sorted(v.items())), x) for v in s.variants() for x in s.signals(df, v)]


def _with_funding(cfg, raw, level):
    r = raw.copy()
    r["funding_level"] = level
    r["funding"] = level
    return add_features(r, cfg)


def test_new_ideas_are_registered_with_small_grids():
    for sid in NEW:
        s = BY_ID[sid]
        assert s.gate1_ok()[0], sid
        assert 1 <= len(s.variants()) <= 8, sid
        assert s.defaults in s.variants(), sid
        assert s.style == "slow_swing", sid


def test_signals_only_at_their_own_bar_closes(full):
    for sid in NEW:
        sigs = _all_signals(sid, full)
        assert sigs, f"{sid} produced no signals on the synthetic frame, so the test proves nothing"
        assert {full.index[x.i].hour for _, x in sigs} == {23}, sid          # daily close only
        if sid == "S13":
            assert {full.index[x.i].dayofweek for _, x in sigs} == {6}        # Sunday: the weekly close


@pytest.mark.parametrize("cut_n", [24 * 300, 24 * 300 + 13, 24 * 401 + 5])
def test_removing_future_bars_does_not_change_past_signals(cfg, raw, full, cut_n):
    cut = add_features(raw.iloc[:cut_n], cfg)
    for sid in NEW:
        s = BY_ID[sid]
        for v in s.variants():
            a = sorted((x.i, x.side, x.entry, x.stop, x.max_hold) for x in s.signals(full, v) if x.i < cut_n)
            b = sorted((x.i, x.side, x.entry, x.stop, x.max_hold) for x in s.signals(cut, v))
            assert [t[:2] for t in a] == [t[:2] for t in b], (sid, v, cut_n)
            assert all(x[4] == y[4] for x, y in zip(a, b))
            assert np.allclose([t[2:4] for t in a], [t[2:4] for t in b], equal_nan=True) if a else not b


def test_changing_future_bars_does_not_change_past_signals(cfg, raw):
    cut_n = 24 * 350 + 7
    bent = raw.copy()
    bent.iloc[cut_n:, :4] = bent.iloc[cut_n:, :4].to_numpy() * 1.5        # a huge jump after the cut
    bent.iloc[cut_n:, bent.columns.get_loc("funding_level")] = 10 * _FUND_BASE
    bent.iloc[cut_n:, bent.columns.get_loc("oi")] = bent["oi"].iloc[cut_n:].to_numpy() * 3.0
    fa, fb = add_features(raw, cfg), add_features(bent, cfg)
    for sid in NEW:
        s = BY_ID[sid]
        for v in s.variants():
            a = {(x.i, x.side) for x in s.signals(fa, v) if x.i < cut_n}
            b = {(x.i, x.side) for x in s.signals(fb, v) if x.i < cut_n}
            assert a == b, (sid, v)


def test_s12_follows_its_rule(full):
    c = full["close"].to_numpy(float)
    a = full["atr_d"].to_numpy(float)
    oi = full["oi"].to_numpy(float)
    fx = (full["funding_level"].rolling(168, min_periods=120).mean() / _FUND_BASE).to_numpy(float)
    sides = set()
    for params, x in _all_signals("S12", full):
        p = dict(params)
        i = x.i
        assert x.valid() and x.target is None and x.max_hold == 24 * p["hold_days"]
        assert x.tag["value"] == pytest.approx(oi[i] / oi[i - 168] - 1.0)
        assert oi[i] / oi[i - 168] - 1.0 >= p["oi_thr"] - 1e-9                # open interest built over 7 days
        assert abs(c[i] - c[i - 168]) <= p["flat_atr"] * a[i] + 1e-9          # while price went nowhere
        prem = fx[i] - 1.0
        assert (prem >= p["crowd"] - 1e-9) if x.side < 0 else (prem <= -p["crowd"] + 1e-9)
        assert abs(x.entry - x.stop) == pytest.approx(p["stop_atr"] * a[i])
        sides.add(x.side)
    assert sides == {-1, 1}, "both sides should occur on the synthetic frame"


def test_s12_trades_against_the_side_paying_funding(cfg, raw):
    s = BY_ID["S12"]
    p = s.defaults
    flat = _with_funding(cfg, raw, _FUND_BASE)            # baseline funding: nobody is paying a premium
    assert s.signals(flat, p) == []
    hot = s.signals(_with_funding(cfg, raw, 2 * _FUND_BASE), p)        # longs pay a premium
    cold = s.signals(_with_funding(cfg, raw, -1 * _FUND_BASE), p)      # shorts pay
    assert hot and {x.side for x in hot} == {-1}
    assert cold and {x.side for x in cold} == {1}
    assert {x.i for x in hot} == {x.i for x in cold}     # same setups; funding only picks the side


def test_s12_needs_open_interest_and_a_short_history_is_enough(full):
    s = BY_ID["S12"]
    p = s.defaults
    assert s.signals(full.drop(columns=["oi"]), p) == []
    assert s.signals(full.drop(columns=["funding_level"]), p) == []
    blank = full.copy()
    blank["oi"] = np.nan
    assert s.signals(blank, p) == []
    # live open interest only goes back a few days: blanking all of it before bar k changes nothing from
    # k + 7 days on, and removes only signals inside that first week
    k = 24 * 380
    short = full.copy()
    short.iloc[:k, short.columns.get_loc("oi")] = np.nan
    a = {(x.i, x.side) for x in s.signals(full, p)}
    b = {(x.i, x.side) for x in s.signals(short, p)}
    assert {t for t in a if t[0] >= k + 168} == b and b


def test_s13_is_s10_when_funding_sits_at_the_baseline(cfg, raw):
    calm = _with_funding(cfg, raw, _FUND_BASE)
    s10, s13 = BY_ID["S10"], BY_ID["S13"]
    n = 0
    for v in s13.variants():
        p10 = {"lookback": v["lookback"], "thr": v["thr"], "stop_atr": v["stop_atr"]}
        a = sorted((x.i, x.side, x.entry, x.stop, x.max_hold) for x in s13.signals(calm, v))
        b = sorted((x.i, x.side, x.entry, x.stop, x.max_hold) for x in s10.signals(calm, p10))
        assert a == b, v
        n += len(a)
    assert n > 0


def test_s13_funding_gate_only_removes_trades(cfg, raw, full):
    s13 = BY_ID["S13"]
    calm = _with_funding(cfg, raw, _FUND_BASE)
    hot = _with_funding(cfg, raw, 3 * _FUND_BASE)        # longs pay 2x the baseline extra: no longs at fund_k <= 1
    cold = _with_funding(cfg, raw, -1 * _FUND_BASE)      # shorts pay: no shorts at fund_k <= 1
    for v in s13.variants():
        base = {(x.i, x.side) for x in s13.signals(calm, v)}
        h = {(x.i, x.side) for x in s13.signals(hot, v)}
        c = {(x.i, x.side) for x in s13.signals(cold, v)}
        assert h <= base and {t[1] for t in h} <= {-1}, v
        assert c <= base and {t[1] for t in c} <= {1}, v
    fx = (full["funding_level"].rolling(168, min_periods=120).mean() / _FUND_BASE).to_numpy(float)
    for params, x in _all_signals("S13", full):
        p = dict(params)
        assert x.valid() and x.target is None and x.max_hold == 24 * 28 - 2
        assert x.side * x.tag["value"] >= p["thr"]                       # with a strong trend only
        if x.side > 0:
            assert fx[x.i] <= 1 + p["fund_k"] + 1e-6                     # long only if longs aren't paying up
        else:
            assert fx[x.i] >= 1 - p["fund_k"] - 1e-6                     # short only if shorts aren't paying up


def test_s13_needs_funding(full):
    s = BY_ID["S13"]
    assert s.signals(full.drop(columns=["funding_level"]), s.defaults) == []
    blank = full.copy()
    blank["funding_level"] = np.nan
    assert s.signals(blank, s.defaults) == []
