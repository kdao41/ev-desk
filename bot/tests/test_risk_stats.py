import math

import numpy as np
import pandas as pd
import pytest

from desk import stats
from desk.risk import open_risk_check, round_price, round_size_down, size_order

CFG = {"account": {"risk_per_trade": 0.01, "max_leverage": 1.0, "min_order_value_usd": 10, "max_open_risk": 0.03,
                   "correlation_threshold": 0.7, "kelly_fraction": 0.25},
       "events": {"post_event_size": 0.5}}


def test_hyperliquid_price_rules():
    assert round_price(91234.56, 5) == 91235              # 5 significant figures -> integer
    assert round_price(3456.789, 4) == 3456.8             # 5 sf
    assert round_price(0.1234567, 0) == 0.12346           # 5 sf, <= 6 decimals
    assert round_price(0.001234567, 2) == 0.0012          # capped at 6 - szDecimals = 4 decimals
    assert round_price(3456.71, 4, "up") == 3456.8
    assert round_price(3456.79, 4, "down") == 3456.7


def test_size_rounding_down():
    assert round_size_down(0.123456, 5) == 0.12345


def test_size_from_stop_and_leverage_cap():
    size, risk, note = size_order(CFG, 10000, 100.0, 98.0, 0.01, 3)
    assert size == 50 and risk == pytest.approx(100)
    size, risk, note = size_order(CFG, 10000, 100.0, 99.9, 0.01, 3)
    assert size == 100 and "leverage" in note           # 1x cap binds before 1% risk


def test_correlated_positions_count_as_one_bet():
    corr = pd.DataFrame([[1, 0.9], [0.9, 1]], index=["BTC", "ETH"], columns=["BTC", "ETH"])
    book = [{"symbol": "BTC", "side": 1, "risk_usd": 100.0}]
    allowed, why = open_risk_check(CFG, 10000, "ETH", 1, 100.0, book, corr)
    assert allowed == 0.0                                 # same direction, 0.9 corr: cluster full
    allowed, _ = open_risk_check(CFG, 10000, "ETH", -1, 100.0, book, corr)
    assert allowed == 100.0                               # opposite side is not the same bet


def test_dsr_drops_with_more_trials():
    rng = np.random.default_rng(0)
    r = rng.normal(0.1, 1.0, 400)
    a = stats.deflated_sharpe(r, 1, 0.0)["dsr"]
    b = stats.deflated_sharpe(r, 100, 0.01)["dsr"]
    assert a > b


def test_expected_max_sharpe_grows_with_trials():
    assert stats.expected_max_sharpe(10, 0.01) < stats.expected_max_sharpe(1000, 0.01)


def test_kelly_and_shrink():
    assert stats.kelly_r(0.5, 2.0, 1.0) == pytest.approx(0.25)   # p/L - (1-p)/W
    assert stats.kelly_r(0.3, 1.0, 1.0) == 0.0
    assert stats.shrink_rate(10, 12, 0.5, 50) == pytest.approx((10 + 25) / 62)


def test_drawdown():
    assert stats.max_drawdown(np.array([1, -2, -1, 3])) == 3
