import numpy as np
import pandas as pd
import pytest

from desk.engine import Costs, Signal, check_exit, r_with_cost_multiple, simulate, try_fill

C0 = Costs(fee=0.0, slip_market=0.0, slip_stop=0.0, include_funding=True)


def bars(rows, start="2024-01-01"):
    idx = pd.date_range(start, periods=len(rows), freq="1h", tz="UTC")
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)
    df["volume"] = 1.0
    df["funding"] = 0.0
    return df


def test_limit_needs_to_trade_through():
    assert try_fill(1, "limit", 100.0, 95.0, 101, 102, 100.0, C0) is None        # touch only: no fill
    assert try_fill(1, "limit", 100.0, 95.0, 101, 102, 99.9, C0) == (100.0, 0.0)  # through: fill at limit
    assert try_fill(-1, "limit", 100.0, 105.0, 99, 100.0, 98, C0) is None
    assert try_fill(-1, "limit", 100.0, 105.0, 99, 100.1, 98, C0) == (100.0, 0.0)


def test_open_beyond_stop_invalidates():
    assert try_fill(1, "market", 0, 95.0, 94.0, 96, 93, C0) == "invalid"


def test_stop_gap_fills_at_open_which_is_worse():
    ex = check_exit(1, 95.0, 110.0, 90.0, 91, 89, 90, False, 3, 50, C0)
    assert ex[0] == 90.0 and ex[2] == "stop_gap"


def test_stop_wins_when_both_inside_one_bar():
    ex = check_exit(1, 95.0, 110.0, 100, 111, 94, 105, False, 3, 50, C0)
    assert ex[2] == "stop"


def test_fill_bar_can_stop_but_not_target():
    assert check_exit(1, 95.0, 110.0, 100, 111, 99, 105, True, 0, 50, C0) is None
    assert check_exit(1, 95.0, 110.0, 100, 101, 94, 96, True, 0, 50, C0)[2] == "stop"


def test_one_bar_delay_and_r_math():
    df = bars([[100, 101, 99, 100], [100, 101, 99, 100], [100, 111, 99.5, 110], [110, 112, 109, 111]])
    sig = Signal(0, 1, "market", 100.0, 95.0, 110.0, 50)
    t = simulate(df, [sig], C0, delay=1)
    assert t.loc[0, "entry_time"] == df.index[1]           # never on the signal bar
    assert t.loc[0, "exit_reason"] == "target" and t.loc[0, "exit_time"] == df.index[2]
    assert t.loc[0, "r"] == pytest.approx(2.0)


def test_costs_and_funding_in_r():
    df = bars([[100, 101, 99, 100]] * 3 + [[100, 111, 99.5, 110]])
    df["funding"] = [0, 0, 0.001, 0.001]
    costs = Costs(fee=0.0005, slip_market=0.0002, slip_stop=0.0005, include_funding=True)
    t = simulate(df, [Signal(0, 1, "market", 100.0, 95.0, 110.0, 50)], costs)
    row = t.iloc[0]
    assert row["fee_r"] == pytest.approx(0.0005 * (100 + 110) / 5)
    assert row["slip_r"] == pytest.approx(100 * 0.0002 / 5)
    assert row["funding_r"] == pytest.approx((0.001 * 100 + 0.001 * 100) / 5)  # two funding stamps held
    assert row["r"] == pytest.approx(2.0 - row["cost_r"])
    r2 = r_with_cost_multiple(t, 2.0).iloc[0]
    assert r2 == pytest.approx(2.0 - 2 * row["cost_r"])


def test_funding_income_not_doubled():
    t = pd.DataFrame({"r_gross": [1.0], "fee_r": [0.1], "slip_r": [0.0], "funding_r": [-0.2]})
    assert r_with_cost_multiple(t, 2.0).iloc[0] == pytest.approx(1.0 - 0.2 + 0.2)


def test_missing_bars_are_skipped_not_filled():
    df = bars([[100, 101, 99, 100], [np.nan] * 4, [100, 101, 94, 95]])
    t = simulate(df, [Signal(0, 1, "market", 100.0, 96.0, 120.0, 50)], C0)
    assert t.empty or t.iloc[0]["entry_time"] == df.index[2]
