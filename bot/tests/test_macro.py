import numpy as np
import pandas as pd
import pytest

from desk.core import load_config


@pytest.fixture()
def root(tmp_path, monkeypatch):
    import os
    import shutil
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    monkeypatch.setenv("DESK_NO_SEND", "1")
    (tmp_path / "bot" / "state").mkdir(parents=True)
    here = os.path.dirname(os.path.dirname(__file__))
    shutil.copy(os.path.join(here, "config.yaml"), tmp_path / "bot" / "config.yaml")
    return tmp_path


def _prices(n=900, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2020-01-01", periods=n)
    drift = {"SPY": 0.0006, "TLT": -0.0004, "GLD": 0.0002, "USO": -0.0008}
    vol = {"SPY": 0.012, "TLT": 0.008, "GLD": 0.010, "USO": 0.025}
    return pd.DataFrame({m: 100 * np.exp(np.cumsum(rng.normal(drift[m], vol[m], n))) for m in drift}, index=idx)


def test_weights_use_no_future_data_and_follow_the_trend():
    from desk.macro import target_weights
    mc = load_config()["macro"]
    px = _prices()
    w = target_weights(px, mc)
    w_cut = target_weights(px.iloc[:700], mc)
    pd.testing.assert_frame_equal(w.iloc[:700], w_cut)                 # adding later days changes nothing earlier
    last = w.iloc[-1]
    year = np.sign(px.iloc[-1] / px.iloc[-1 - mc["lookback_days"]] - 1)
    assert (np.sign(last) == year).all()                               # long what rose over the year, short what fell
    assert abs(last["TLT"]) > abs(last["USO"])                          # calmer market gets more weight
    assert w.abs().sum(axis=1).max() <= mc["max_gross"] + 1e-9


def test_backtest_fills_a_day_late_and_charges_costs():
    from desk.macro import backtest
    mc = load_config()["macro"]
    px = _prices()
    bt = backtest(px, mc)
    bt2 = backtest(px, mc, cost_mult=2.0)
    assert (bt2["ret"] <= bt["ret"] + 1e-12).all()                     # double costs never help
    assert bt["turnover"].gt(0).sum() <= len(bt) / 5 + 5                 # trades at most once a week
    # a price jump on the day after a decision is not earned by that decision
    reb = bt.index[bt["turnover"] > 0][3]
    px2 = px.copy()
    px2.loc[reb:, "SPY"] *= 1.5                                          # jump on the fill day itself
    bt3 = backtest(px2, mc)
    assert abs(bt3.loc[:reb, "ret"].iloc[:-1].sum() - bt.loc[:reb, "ret"].iloc[:-1].sum()) < 1e-12


def test_paper_account_starts_then_rebalances_weekly(root):
    from desk.macro import MacroAccount
    cfg = load_config()
    px = _prices()
    a = MacroAccount(cfg)
    a.step(px.iloc[:600])
    assert a.s["pending"] and a.s["equity"] == cfg["macro"]["capital"]   # first portfolio waits for the next close
    a.step(px.iloc[:615])
    assert a.s["weights"] and a.s["rebalances"]
    assert a.messages and "not validated" in a.messages[0]
    eq = a.s["equity"]
    a.step(px.iloc[:615])                                                # same data again: nothing changes
    assert a.s["equity"] == eq
