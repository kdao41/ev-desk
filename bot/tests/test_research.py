from datetime import datetime, timezone

import numpy as np
import pandas as pd

from desk.core import load_config
from desk.features import add_features
from desk.quant import make_windows
from tests.fixtures import synthetic_frame


def test_walk_forward_windows_do_not_overlap_tests():
    s = datetime(2020, 1, 15, tzinfo=timezone.utc)
    e = datetime(2024, 6, 1, tzinfo=timezone.utc)
    w = make_windows(s, e, 12, 3)
    for (tr0, tr1, te0, te1) in w:
        assert tr1 == te0 and tr0 < tr1 < te1          # tune on 12 months, test the next 3
    for a, b in zip(w, w[1:]):
        assert a[3] == b[2]                            # test windows tile, never overlap


def test_features_have_no_lookahead():
    cfg = load_config()
    full = synthetic_frame(hours=24 * 200)
    cut = full.iloc[: 24 * 150]
    f_full = add_features(full, cfg)
    f_cut = add_features(cut, cfg)
    t = cut.index[-1]
    for col in ["atr", "funding_z", "vol_ratio", "regime", "trend_dir", "atr_d", "ret24_z"]:
        a, b = f_full.loc[t, col], f_cut.loc[t, col]
        assert (a == b) or (isinstance(a, float) and np.isclose(a, b, equal_nan=True)), col


def test_strategy_signals_have_no_lookahead():
    from desk.strategies.library import LIBRARY
    cfg = load_config()
    full = add_features(synthetic_frame(hours=24 * 300, seed=3), cfg)
    cut_n = 24 * 240
    cut = add_features(synthetic_frame(hours=24 * 300, seed=3).iloc[:cut_n], cfg)
    for s in LIBRARY:
        a = {(x.i, x.side) for x in s.signals(full, s.defaults) if x.i < cut_n}
        b = {(x.i, x.side) for x in s.signals(cut, s.defaults)}
        assert a == b, s.id


def test_gate1_rejects_vague_ideas():
    from desk.strategies.base import Strategy
    s = Strategy(id="X", name="x", family="x", reason="it goes up", who_pays="", checkable="", kill_if="",
                 regimes=("range",), style="intraday")
    ok, why = s.gate1_ok()
    assert not ok and "who_pays" in why


def test_scheduler_runs_each_task_once_per_slot():
    from desk.cli import due_tasks
    cfg = load_config()
    now = datetime(2026, 12, 1, 13, 10, tzinfo=timezone.utc)    # 07:10 Central
    due = due_tasks(cfg, {"last": {}}, now)
    assert "morning_brief" in due and "rank" in due and "eod" not in due
    last = {k: now.isoformat() for k in due}
    assert due_tasks(cfg, {"last": last}, now) == []


def test_cleaner_keeps_real_crashes_and_drops_thin_spikes():
    from desk.data.integrity import clean_candles
    idx = pd.date_range("2024-01-01", periods=400, freq="1h", tz="UTC")
    rng = np.random.default_rng(0)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.002, 400)))
    df = pd.DataFrame({"open": c, "high": c * 1.002, "low": c * 0.998, "close": c, "volume": 1000.0}, index=idx)
    # bar 200: a real crash and bounce on 20x volume; bar 300: a spike and revert on thin volume
    for i, vol in ((200, 20000.0), (300, 500.0)):
        df.iloc[i, df.columns.get_loc("close")] = c[i] * 0.85
        df.iloc[i, df.columns.get_loc("low")] = c[i] * 0.84
        df.iloc[i, df.columns.get_loc("volume")] = vol
    cleaned, rep = clean_candles(df, "TEST", "unit")
    assert idx[200] in cleaned.index          # real volume behind it: kept
    assert idx[300] not in cleaned.index      # no volume behind it: bad print
    assert rep["extremes_kept_high_volume"] >= 1


def test_test_budget_resets_per_research_night(tmp_path, monkeypatch):
    # 40 variants run by hand at 00:17 Chicago on Dec 1 must not eat the 9 p.m. Dec 1 research night
    import pandas as pd
    from desk import gates
    monkeypatch.setattr(gates, "read_registry", lambda: pd.DataFrame({
        "time_utc": ["2026-12-01T06:17:28+00:00"] * 40, "date_local": ["2026-12-01"] * 40}))
    cfg = {"timezone": "America/Chicago"}
    monkeypatch.setattr(gates, "now_utc", lambda: pd.Timestamp("2026-12-02T03:07:00Z").to_pydatetime())
    assert gates.variants_used_today(cfg) == 0
    monkeypatch.setattr(gates, "now_utc", lambda: pd.Timestamp("2026-12-01T07:00:00Z").to_pydatetime())
    assert gates.variants_used_today(cfg) == 40      # same night, an hour later


def test_account_view_takes_one_bet_per_direction_and_caps_the_day():
    import pandas as pd
    from desk.quant import account_view
    t = pd.DataFrame({
        "symbol": ["BTC", "SOL", "ETH", "XRP", "ADA", "DOT"],
        "side": [1, 1, -1, -1, 1, 1],
        "entry_time": pd.to_datetime(["2026-01-01 01:00", "2026-01-01 02:00", "2026-01-01 03:00",
                                      "2026-01-01 04:00", "2026-01-01 09:00", "2026-01-01 10:00"], utc=True),
        "exit_time": pd.to_datetime(["2026-01-01 08:00", "2026-01-01 05:00", "2026-01-01 05:00",
                                     "2026-01-01 06:00", "2026-01-01 12:00", "2026-01-01 13:00"], utc=True),
        "r": [1.0, 1.0, -1.0, -1.0, 2.0, 2.0]})
    kept = account_view(t, max_per_day=3, max_open=3)
    # SOL skipped (long BTC open), XRP skipped (short ETH open), DOT skipped (3 entries already that day)
    assert list(kept["symbol"]) == ["BTC", "ETH", "ADA"]


def test_slow_versions_signal_only_at_their_bar_closes():
    from desk.core import load_config
    from desk.features import add_features
    from desk.strategies.library import BY_ID
    from tests.fixtures import synthetic_frame
    cfg = load_config()
    df = add_features(synthetic_frame(hours=24 * 400, seed=5, start="2024-01-01", price=100), cfg)
    s7 = [s for v in BY_ID["S07"].variants() for s in BY_ID["S07"].signals(df, v)]
    s8 = [s for v in BY_ID["S08"].variants() for s in BY_ID["S08"].signals(df, v)]
    assert s7 and s8
    assert all(df.index[s.i].hour % 4 == 3 for s in s7)     # closes of 4-hour bars only
    assert all(df.index[s.i].hour == 23 for s in s8)        # closes of daily bars only
    # stops are wider than the hourly versions', so costs are a smaller share of each trade
    h7 = sum(abs(s.entry - s.stop) for s in s7) / len(s7)
    s3 = [s for v in BY_ID["S03"].variants() for s in BY_ID["S03"].signals(df, v)]
    assert h7 > 1.5 * sum(abs(s.entry - s.stop) for s in s3) / len(s3)
