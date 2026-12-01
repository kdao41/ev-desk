"""Night 5 on purpose: test the stop, the kill switch and a crash restart."""
import json
import os
import shutil

import numpy as np
import pandas as pd
import pytest

from desk.core import load_config, paths


@pytest.fixture()
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    (tmp_path / "bot" / "state").mkdir(parents=True)
    here = os.path.dirname(os.path.dirname(__file__))
    shutil.copy(os.path.join(here, "config.yaml"), tmp_path / "bot" / "config.yaml")
    (tmp_path / "bot" / "events.yaml").write_text("events: []\n")
    return tmp_path


def frame(rows, start="2025-03-03"):
    idx = pd.date_range(start, periods=len(rows), freq="1h", tz="UTC")
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)
    df["volume"], df["funding"] = 1000.0, 0.0
    return df


def order(acct, sym, side, kind, price, stop, target, active, size, max_hold=50):
    acct.s["orders"].append({"order_id": f"O-{len(acct.s['orders'])}", "strategy": "TEST", "symbol": sym, "side": side,
                             "kind": kind, "price": price, "stop": stop, "target": target, "max_hold": max_hold,
                             "size": size, "risk_usd": size * abs(price - stop), "active_from": active.isoformat(),
                             "expires": active.isoformat(), "signal_time": active.isoformat(), "score": 9,
                             "regime": "range", "backtest_id": "BT-TEST", "expected_r": 0.2, "p": 0.55, "ev": 0.2})


def test_stop_fills_and_mode_logged(root):
    from desk.paper import PaperAccount
    cfg = load_config()
    a = PaperAccount(cfg)
    df = frame([[100, 101, 99, 100]] * 2 + [[100, 101, 99.5, 100], [93, 94, 90, 91]])
    a.s["last_bar"]["BTC"] = df.index[0].isoformat()
    order(a, "BTC", 1, "market", 100, 95.0, 120.0, df.index[2], 10)
    a.process({"BTC": df}, events=[])
    t = a.s["trades"][0]
    assert t["exit_reason"] == "stop_gap" and t["exit_price"] == 93   # gapped below the stop: filled at the open
    assert t["mode"] == "PAPER"
    a.save()
    hdr = open(paths().trades_csv).readline().strip().split(",")
    assert hdr[:4] == ["trade_id", "strategy", "mode", "market"]


def test_kill_switch_stops_everything_and_asks(root):
    from desk.paper import PaperAccount
    from desk import book
    cfg = load_config()
    a = PaperAccount(cfg)
    df = frame([[100, 101, 99, 100]] * 2 + [[100, 101, 99.5, 100], [100, 100, 80.5, 81], [81, 82, 80, 81], [81, 82, 80, 81]])
    a.s["last_bar"]["BTC"] = df.index[0].isoformat()
    order(a, "BTC", 1, "market", 100, 80.0, 150.0, df.index[2], 90)   # deliberately oversized to trip it
    a.process({"BTC": df}, events=[])
    assert a.s["halted"]
    assert not a.s["positions"], "flattened at the next open"
    assert any(x["kind"] == "reset_halt" and x["status"] == "pending" for x in book.approvals())
    assert any("KILL SWITCH" in m for m in a.alerts)


def test_daily_loss_limit_blocks_new_entries(root):
    from desk.paper import PaperAccount
    cfg = load_config()
    a = PaperAccount(cfg)
    df = frame([[100, 101, 99, 100]] * 2 + [[100, 101, 99.5, 100], [100, 100, 95.5, 96]] + [[96, 97, 95, 96]] * 3)
    a.s["last_bar"]["BTC"] = df.index[0].isoformat()
    order(a, "BTC", 1, "market", 100, 92.0, 150.0, df.index[2], 100)
    order(a, "BTC", 1, "market", 96, 90.0, 150.0, df.index[5], 10)
    a.process({"BTC": df}, events=[])
    assert a.s["day_blocked"]
    assert len(a.s["trades"]) == 1                        # the second order was cancelled


def test_crash_restart_gives_same_result(root, tmp_path):
    from desk.paper import PaperAccount
    cfg = load_config()
    rng = np.random.default_rng(4)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 60)))
    rows = [[c[i - 1] if i else c[0], max(c[i - 1] if i else c[0], c[i]) * 1.004,
             min(c[i - 1] if i else c[0], c[i]) * 0.996, c[i]] for i in range(60)]
    df = frame(rows)

    def setup():
        a = PaperAccount(cfg)
        a.s["last_bar"]["BTC"] = df.index[0].isoformat()
        order(a, "BTC", 1, "market", c[1], c[1] * 0.97, c[1] * 1.05, df.index[2], 5, max_hold=30)
        return a

    one = setup()
    one.process({"BTC": df}, events=[])
    straight = json.dumps(one.s["trades"], sort_keys=True)
    for f in (paths().state).glob("paper*.json"):
        f.unlink()
    two = setup()
    two.process({"BTC": df.iloc[:20]}, events=[])
    two.save()                                             # crash here
    three = PaperAccount(cfg)                              # restart from saved state
    three.process({"BTC": df}, events=[])
    assert json.dumps(three.s["trades"], sort_keys=True) == straight


def test_missing_stop_is_closed_and_alerted(root):
    from desk.paper import PaperAccount
    cfg = load_config()
    a = PaperAccount(cfg)
    df = frame([[100, 101, 99, 100]] * 4)
    a.s["last_bar"]["BTC"] = df.index[0].isoformat()
    a.s["positions"].append({"trade_id": "P-X", "strategy": "T", "symbol": "BTC", "side": 1, "entry_bar": df.index[0].isoformat(),
                             "entry_px": 100, "size": 1, "stop": float("nan"), "target": None, "max_hold": 9,
                             "bars_held": 0, "fees": 0, "slippage": 0, "funding": 0, "risk_usd": 1})
    a.s["trades"].append({"trade_id": "P-X", "strategy": "T", "market": "BTC"})
    a.process({"BTC": df}, events=[])
    assert not a.s["positions"] and any("MISSING STOP" in m for m in a.alerts)


def test_thinner_coins_pay_wider_slippage_on_paper(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    (tmp_path / "bot" / "state").mkdir(parents=True)
    import os, shutil
    shutil.copy(os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml"), tmp_path / "bot" / "config.yaml")
    from desk.core import load_config
    from desk.paper import PaperAccount
    cfg = load_config()
    acct = PaperAccount(cfg, quiet=True)
    assert acct._costs("DOGE").slip_stop == 2 * acct._costs("BTC").slip_stop
    assert acct._costs("DOGE").fee_taker == acct._costs("BTC").fee_taker      # same venue fees


def test_morning_brief_header_stays_short_with_many_coins():
    from datetime import datetime, timezone
    from desk import reports
    from desk.core import load_config
    cfg = load_config()
    regimes = {c["symbol"]: ("trend↓" if i % 3 else "chop") for i, c in enumerate(cfg["universe"])}
    text = reports.morning(cfg, datetime(2026, 12, 2, 13, tzinfo=timezone.utc), regimes, {}, [], [], [], "",
                           "Paper equity 10,000.00", "")
    head = text.splitlines()[0]
    assert "BTC" in head and "ETH" in head and "others:" in head and "SOL" not in head
