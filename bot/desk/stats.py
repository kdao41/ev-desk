"""Statistics used by the gates, the EV cards and calibration (sections 4, 6 and 12)."""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

N01 = NormalDist()
EULER_GAMMA = 0.5772156649015329


def sharpe_per_trade(r: np.ndarray) -> float:
    r = np.asarray(r, float)
    if len(r) < 2 or np.std(r, ddof=1) == 0:
        return 0.0
    return float(np.mean(r) / np.std(r, ddof=1))


def t_stat(r: np.ndarray) -> float:
    r = np.asarray(r, float)
    return sharpe_per_trade(r) * math.sqrt(len(r)) if len(r) > 1 else 0.0


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    """Expected best Sharpe among n_trials unskilled variants (Bailey & Lopez de Prado, 2014)."""
    if n_trials < 2 or var_sr <= 0:
        return 0.0
    a = N01.inv_cdf(1.0 - 1.0 / n_trials)
    b = N01.inv_cdf(1.0 - 1.0 / (n_trials * math.e))
    return math.sqrt(var_sr) * ((1 - EULER_GAMMA) * a + EULER_GAMMA * b)


def deflated_sharpe(r: np.ndarray, n_trials: int, var_sr: float) -> dict:
    """Probability the true Sharpe beats the best you'd expect from luck after n_trials variants."""
    r = np.asarray(r, float)
    T = len(r)
    sr = sharpe_per_trade(r)
    sr0 = expected_max_sharpe(n_trials, var_sr)
    if T < 3:
        return {"sr": sr, "sr0": sr0, "dsr": 0.0, "n_trials": n_trials}
    x = r - r.mean()
    sd = x.std()
    skew = float((x ** 3).mean() / sd ** 3) if sd > 0 else 0.0
    kurt = float((x ** 4).mean() / sd ** 4) if sd > 0 else 3.0
    denom = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr ** 2
    denom = math.sqrt(max(denom, 1e-12))
    z = (sr - sr0) * math.sqrt(T - 1) / denom
    return {"sr": sr, "sr0": sr0, "dsr": N01.cdf(z), "n_trials": n_trials,
            "skew": skew, "kurtosis": kurt}


def max_drawdown(r: np.ndarray) -> float:
    """Largest peak-to-trough fall of the cumulative R curve (in R, positive number)."""
    if len(r) == 0:
        return 0.0
    eq = np.concatenate([[0.0], np.cumsum(r)])
    return float(np.max(np.maximum.accumulate(eq) - eq))


def mc_drawdowns(r: np.ndarray, runs: int, seed: int = 7) -> np.ndarray:
    """Shuffle the trade order many times; the drawdown of each shuffle (in R)."""
    rng = np.random.default_rng(seed)
    r = np.asarray(r, float)
    out = np.empty(runs)
    for k in range(runs):
        out[k] = max_drawdown(rng.permutation(r))
    return out


def bootstrap_sums(r: np.ndarray, window: int, runs: int = 5000, seed: int = 11) -> np.ndarray:
    """Sums of `window` trades drawn from the backtest (drift alarm reference)."""
    rng = np.random.default_rng(seed)
    r = np.asarray(r, float)
    if len(r) == 0:
        return np.array([0.0])
    return rng.choice(r, size=(runs, window), replace=True).sum(axis=1)


def shrink_rate(wins: int, n: int, base_rate: float, prior_n: float) -> float:
    """Pull a small-sample win rate toward the base rate. 70% from 12 cases is not 70%."""
    return (wins + prior_n * base_rate) / (n + prior_n)


def kelly_r(p: float, avg_win_r: float, avg_loss_r: float) -> float:
    """Kelly fraction of capital for a bet that wins avg_win_r and loses avg_loss_r (in R)."""
    if avg_win_r <= 0 or avg_loss_r <= 0:
        return 0.0
    b = avg_win_r / avg_loss_r
    f = (p * b - (1 - p)) / b
    # Kelly here is a fraction of capital risked per R of loss
    return max(0.0, f / avg_loss_r)


def brier(pred: np.ndarray, outcome: np.ndarray) -> float:
    pred, outcome = np.asarray(pred, float), np.asarray(outcome, float)
    return float(np.mean((pred - outcome) ** 2)) if len(pred) else float("nan")


def annual_sharpe(daily: np.ndarray) -> float:
    daily = np.asarray(daily, float)
    if len(daily) < 2 or np.std(daily, ddof=1) == 0:
        return 0.0
    return float(np.mean(daily) / np.std(daily, ddof=1) * math.sqrt(365))
