"""Synthetic test data. FOR TESTING THE MACHINERY ONLY: these prices are invented, so nothing
computed from them is ever a result, and the bot never reads them outside tests."""
from __future__ import annotations

import numpy as np
import pandas as pd


def synthetic_frame(hours: int = 24 * 365 * 3, seed: int = 1, start: str = "2021-01-01",
                    price: float = 30000.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=hours, freq="1h", tz="UTC")
    vol = np.where(rng.random(hours) < 0.5, 0.004, 0.008)
    vol = pd.Series(vol).rolling(500, min_periods=1).mean().to_numpy()
    drift = np.sin(np.arange(hours) / 2000.0) * 0.0002
    r = drift + vol * rng.standard_t(4, hours) / np.sqrt(2)
    close = price * np.exp(np.cumsum(r))
    open_ = np.concatenate([[price], close[:-1]])
    wig = np.abs(rng.normal(0, vol, hours)) * close
    high = np.maximum(open_, close) + wig
    low = np.minimum(open_, close) - np.abs(rng.normal(0, vol, hours)) * close
    volume = rng.lognormal(10, 0.5, hours) * (1 + 20 * np.abs(r))
    df = pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=idx)
    fl = 0.00001 + 0.00003 * np.tanh(pd.Series(r).rolling(48, min_periods=1).sum().to_numpy() * 20)
    df["funding"] = fl
    df["funding_level"] = fl
    oi = 1e5 * np.exp(np.cumsum(rng.normal(0, 0.002, hours)))
    df["oi"] = oi
    df["oi_chg1"] = df["oi"] / df["oi"].shift(1) - 1
    return df
