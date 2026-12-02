import numpy as np
import pandas as pd

from desk.permutation import _limits, _state, permute_bars


def _frame(n=500, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.01, n)))       # trending: has a pattern to destroy
    o = np.r_[100, c[:-1]] * np.exp(rng.normal(0, 0.001, n))
    h = np.maximum(o, c) * (1 + rng.uniform(0, 0.005, n))
    lo = np.minimum(o, c) * (1 - rng.uniform(0, 0.005, n))
    idx = pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC")
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c, "volume": rng.uniform(1, 2, n),
                         "funding": rng.normal(0, 1e-5, n)}, index=idx)


def test_shuffle_keeps_endpoints_and_bar_shapes_but_not_order():
    df = _frame()
    p = permute_bars(df, np.random.default_rng(7))
    assert np.isclose(p["close"].iloc[0], df["close"].iloc[0])
    assert np.isclose(p["close"].iloc[-1], df["close"].iloc[-1])          # same start and end
    assert (p["high"] >= p[["open", "close"]].max(axis=1) - 1e-9).all()    # bars still valid
    assert (p["low"] <= p[["open", "close"]].min(axis=1) + 1e-9).all()
    r0, r1 = np.diff(np.log(df["close"])), np.diff(np.log(p["close"]))
    assert not np.allclose(r0, r1)                                         # order destroyed
    assert sorted(np.round(df["volume"], 9)) == sorted(np.round(p["volume"], 9))   # same values, moved


def test_shuffle_leaves_the_first_training_window_alone():
    df = _frame()
    p = permute_bars(df, np.random.default_rng(3), keep=200)
    pd.testing.assert_frame_equal(p.iloc[:200], df.iloc[:200])
    assert not np.allclose(p["close"].iloc[200:], df["close"].iloc[200:])


def test_pass_rules_and_early_stop():
    pc = {"in_sample_runs": 200, "in_sample_p": 0.01, "walk_forward_runs": 100, "walk_forward_p": 0.05}
    assert _limits(pc) == (1, 4)          # 2/201 < 1% ; 5/101 < 5%
    job = {"real_is": 3.0, "real_wf": 0.10, "is": [3.5, 1.0], "wf": []}
    assert _state(job, pc) == "run_is"    # one shuffle beat it: still allowed
    job["is"].append(3.1)
    assert _state(job, pc) == "fail_is"   # two beat it: can't reach p < 1%, stop now
    job = {"real_is": 3.0, "real_wf": 0.10, "is": [0.0] * 200, "wf": [0.2] * 5}
    assert _state(job, pc) == "fail_wf"
    job["wf"] = [0.0] * 100
    assert _state(job, pc) == "pass"
