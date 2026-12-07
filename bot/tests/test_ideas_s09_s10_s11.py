"""Machinery tests for S09-S11 (idea session 2026-12-07). Synthetic prices only: nothing here is a result.

* signals fire only at the closes of each strategy's own timeframe (daily 23:00 bar for S09, the
  Sunday 23:00 bar for the weekly S10 and S11);
* removing future bars never changes a past signal (no look-ahead), at day-aligned and mid-day cuts;
* each signal is on the side its rule says, with the stop on the right side of the entry.
"""
from __future__ import annotations

import numpy as np
import pytest

from desk.core import load_config
from desk.features import add_features
from desk.strategies.library import BY_ID, _FUND_BASE
from tests.fixtures import synthetic_frame

NEW = ("S09", "S10", "S11")
HOURS = 24 * 500


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def raw():
    return synthetic_frame(hours=HOURS, seed=11, start="2022-01-03", price=100.0)


@pytest.fixture(scope="module")
def full(cfg, raw):
    return add_features(raw, cfg)


def _all_signals(sid, df):
    s = BY_ID[sid]
    return [(tuple(sorted(v.items())), x) for v in s.variants() for x in s.signals(df, v)]


def test_new_ideas_are_registered_with_small_grids():
    for sid in NEW:
        s = BY_ID[sid]
        assert s.gate1_ok()[0], sid
        assert 1 <= len(s.variants()) <= 8, sid
        assert s.defaults in s.variants(), sid


def test_signals_only_at_their_own_bar_closes(full):
    for sid in NEW:
        sigs = _all_signals(sid, full)
        assert sigs, f"{sid} produced no signals on the synthetic frame, so the test proves nothing"
        hours = {full.index[x.i].hour for _, x in sigs}
        assert hours == {23}, sid                                    # daily close only
        if sid in ("S10", "S11"):
            assert {full.index[x.i].dayofweek for _, x in sigs} == {6}, sid   # Sunday: the weekly close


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
    bent.iloc[cut_n:, :4] = bent.iloc[cut_n:, :4].to_numpy() * 1.5       # a huge jump after the cut
    bent.iloc[cut_n:, bent.columns.get_loc("funding_level")] = 10 * _FUND_BASE
    fa, fb = add_features(raw, cfg), add_features(bent, cfg)
    for sid in NEW:
        s = BY_ID[sid]
        for v in s.variants():
            a = {(x.i, x.side) for x in s.signals(fa, v) if x.i < cut_n}
            b = {(x.i, x.side) for x in s.signals(fb, v) if x.i < cut_n}
            assert a == b, (sid, v)


def test_sides_follow_the_rules(full):
    for _, x in _all_signals("S09", full):
        assert x.valid()
        fx = x.tag["value"]
        if x.side > 0:
            assert fx <= 2.0 + 1e-6            # longs only when funding is at most (1 + fund_k) x baseline
        else:
            assert fx >= 0.0 - 1e-6            # shorts only when shorts aren't paying more than fund_k x baseline
        assert abs(x.target - x.entry) == pytest.approx(3.0 * abs(x.entry - x.stop))
    for params, x in _all_signals("S10", full):
        p = dict(params)
        assert x.valid() and x.target is None
        assert x.side * x.tag["value"] >= p["thr"]          # long a strong uptrend, short a strong downtrend
    for params, x in _all_signals("S11", full):
        p = dict(params)
        assert x.valid() and x.target is None and x.max_hold == p["hold_h"]
        assert -x.side * x.tag["value"] >= p["thr"]         # fade: short after a weekend rally, long after a drop


def test_s09_needs_funding_and_ignores_missing_funding(full):
    s = BY_ID["S09"]
    assert s.signals(full.drop(columns=["funding_level"]), s.defaults) == []
    blank = full.copy()
    blank["funding_level"] = np.nan
    assert s.signals(blank, s.defaults) == []


def test_s09_funding_filter_only_removes_trades(full):
    """With funding pinned at the baseline every S05-style breakout passes; raising long funding removes longs."""
    s = BY_ID["S09"]
    calm = full.copy()
    calm["funding_level"] = _FUND_BASE
    hot = full.copy()
    hot["funding_level"] = 3 * _FUND_BASE
    p = dict(s.defaults, fund_k=1.0)
    base = s.signals(calm, p)
    assert base and {x.side for x in s.signals(hot, p)} <= {-1}
    assert {(x.i, x.side) for x in s.signals(hot, p)} <= {(x.i, x.side) for x in base}
