"""Offline end-to-end dry run of the hourly bot with every network call replaced by SYNTHETIC data.
It checks the machinery (scheduling, backfill path, research night, approvals, paper orders, reports)
runs without errors. Nothing it prints is a result: the prices are invented.

    python tests/dry_run.py /tmp/desk_dry
"""
from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/desk_dry")
shutil.rmtree(ROOT, ignore_errors=True)
(ROOT / "bot").mkdir(parents=True)
for f in ("config.yaml", "events.yaml"):
    shutil.copy(HERE / f, ROOT / "bot" / f)
for f in ("learning.md",):
    (ROOT / f).write_text("# Learning\n")
os.environ["DESK_ROOT"] = str(ROOT)
os.environ["DESK_NO_SEND"] = "1"

from tests.fixtures import synthetic_frame  # noqa: E402

SERIES = {}
_cfg = yaml.safe_load((HERE / "config.yaml").read_text())
_PX = {"BTC": 9000, "ETH": 150, "SOL": 2, "XRP": 0.2, "DOGE": 0.002, "LTC": 40}
for k, c in enumerate(list(_cfg["universe"]) + list(_cfg.get("research_coins", []))):
    SERIES[c["symbol"]] = synthetic_frame(hours=24 * 365 * 7, seed=100 + k, start="2020-01-01",
                                          price=_PX.get(c["symbol"], 10.0))


def _now():
    return pd.Timestamp(os.environ["DESK_NOW"])


def fake_candles(coin, start, end=None, interval="1h"):
    s = SERIES[coin]
    end = pd.Timestamp(end) if end is not None else _now()
    out = s[(s.index >= pd.Timestamp(start)) & (s.index + pd.Timedelta(hours=1) <= min(end, _now()))]
    return out[["open", "high", "low", "close", "volume"]].iloc[-5000:]


def fake_funding(coin, start, end=None):
    s = SERIES[coin]
    out = s[(s.index >= pd.Timestamp(start)) & (s.index <= _now())]
    return pd.DataFrame({"rate": out["funding"], "premium": 0.0, "interval_h": 1, "source": "SYNTHETIC"}, index=out.index)


def fake_snapshot(coins):
    rows = {}
    t = _now().floor("1min")
    for c in coins:
        s = SERIES[c]
        last = s[s.index <= _now()].iloc[-1]
        rows[c] = pd.DataFrame([{"open_interest": last["oi"], "mark": last["close"], "mid": last["close"],
                                 "oracle": last["close"], "funding": last["funding"], "day_ntl_volume": 5e9,
                                 "premium": 0.0, "impact_bid": last["close"] * 0.9999,
                                 "impact_ask": last["close"] * 1.0001}], index=[t])
    return pd.concat(rows), {c: {"name": c, "szDecimals": 5 if c == "BTC" else 4, "maxLeverage": 50} for c in coins}


def fake_cb_candles(product, start, end=None):
    sym = product.split("-")[0]
    return fake_candles(sym, start, end).iloc[:] if sym in SERIES else pd.DataFrame()


def fake_cb_candles_full(product, start, end=None):
    sym = product.split("-")[0]
    if sym not in SERIES:
        return pd.DataFrame()
    s = SERIES[sym]
    end = pd.Timestamp(end) if end is not None else _now()
    return s[(s.index >= pd.Timestamp(start)) & (s.index < end)][["open", "high", "low", "close", "volume"]]


import desk.data.binance_archive as bn  # noqa: E402
import desk.data.coinbase as cb  # noqa: E402
import desk.data.hyperliquid as hl  # noqa: E402

hl.candles, hl.funding_history, hl.snapshot = fake_candles, fake_funding, fake_snapshot
hl.meta_and_ctx = lambda: ({"BTC": {}, "ETH": {}}, {})
cb.candles_1h = fake_cb_candles_full
cb.ticker = lambda product: float(SERIES[product.split("-")[0]]["close"][SERIES[product.split("-")[0]].index <= _now()].iloc[-1])
bn.probe = lambda: (False, "SYNTHETIC: archive not used in dry run")

from desk import book  # noqa: E402
from desk.cli import run  # noqa: E402
from desk.core import load_config, paths, read_json  # noqa: E402

cfg = load_config()
cfg["research"]["time_budget_minutes"] = 6

t = datetime(2026, 11, 30, 3, 7, tzinfo=timezone.utc)     # Sun 21:07 Central: research night due
os.environ["DESK_NOW"] = t.isoformat()
run(cfg)
print("night:", read_json(paths().state / "night.json", {}))
print("statuses:", {k: v["status"] for k, v in book.strategies_state().items()})

# Force a strategy onto paper with mechanics-only stats so the order path gets exercised.
st = book.strategies_state()
st["S04"] = {**st.get("S04", {}), "status": "paper", "params": {"ema": 20, "stop_atr": 1.5, "target_r": 2.0},
             "ev_stats": {"n": 400, "wins": 230, "avg_win_r": 1.8, "avg_loss_r": 1.0, "avg_cost_r": 0.05,
                          "base_rate": 0.45, "mean_net_r": 0.3, "fit_p10": -5, "fit_p90": 5, "drift_floor_r": -12,
                          "trades_per_month": 8, "mc_dd95_pct": 0.1},
             "gates_summary": {"window_share_positive": 0.8, "dsr": 0.995}, "passed_all": True,
             "backtest_id": "BT-SYNTHETIC-MECHANICS-ONLY"}
book.save_strategies(st)
cfg["research"]["time_budget_minutes"] = 0  # skip further research in the loop
for h in range(1, int(os.environ.get("DRY_HOURS", "72"))):
    os.environ["DESK_NOW"] = (t + timedelta(hours=h)).isoformat()
    run(cfg)
acct = read_json(paths().state / "paper.json", {})
print("paper trades:", len(acct.get("trades", [])), "open:", len(acct.get("positions", [])),
      "orders:", len(acct.get("orders", [])), "equity:", round(acct.get("equity", 0), 2))
print("reports:", sorted(str(p.relative_to(ROOT)) for p in (ROOT / "reports").rglob("*.md")))
print("errors logged:", sum(1 for f in (ROOT / "bot" / "logs").glob("events-*.csv")
                            for line in open(f) if ",error," in line))
