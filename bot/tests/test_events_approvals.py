import os
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from desk.core import load_config


@pytest.fixture()
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    (tmp_path / "bot" / "state").mkdir(parents=True)
    here = os.path.dirname(os.path.dirname(__file__))
    shutil.copy(os.path.join(here, "config.yaml"), tmp_path / "bot" / "config.yaml")
    shutil.copy(os.path.join(here, "events.yaml"), tmp_path / "bot" / "events.yaml")
    return tmp_path


def test_cpi_blackout_then_half_size(root):
    from desk import events
    cfg = load_config()
    ev = events.load_events()
    cpi = next(e for e in ev if e.name.startswith("CPI (Nov 2026"))
    assert cpi.when == datetime(2026, 12, 10, 13, 30, tzinfo=timezone.utc)  # 8:30 a.m. ET in winter
    assert events.status_at(cpi.when - timedelta(minutes=31), cfg, ev)["state"] == "clear"
    assert events.status_at(cpi.when - timedelta(minutes=29), cfg, ev)["state"] == "blackout"
    assert events.status_at(cpi.when + timedelta(minutes=44), cfg, ev)["state"] == "blackout"  # 30 + 15 wait
    assert events.status_at(cpi.when + timedelta(minutes=46), cfg, ev)["state"] == "half_size"
    assert events.bar_overlaps_blackout(datetime(2026, 12, 10, 13, 0, tzinfo=timezone.utc), cfg, ev)
    assert not events.bar_overlaps_blackout(datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc), cfg, ev)


def test_fomc_time_converts_with_daylight_saving(root):
    from desk import events
    ev = events.load_events()
    june = next(e for e in ev if e.when.date().isoformat() == "2027-06-09")
    assert june.when.hour == 18                     # 2:00 p.m. EDT = 18:00 UTC


def test_approval_round_trip(root):
    from desk import book
    a = book.request_approval("promote", "S04", "Promote S04", "impact")
    assert a["id"] == "A-0001"
    assert book.request_approval("promote", "S04", "Promote S04", "impact") is None  # no duplicate asks
    assert book.parse_reply("yes A-0001") == (True, "A-0001")
    assert book.parse_reply(" No a-0001 ") == (False, "A-0001")
    assert book.parse_reply("yes please") is None
    assert book.decide("A-0001", True, "test")["status"] == "approved"
    assert book.decide("A-0001", True, "test") is None                              # decided once only


def test_manual_approval_file(root):
    from desk import book
    (root / "bot" / "approvals.yaml").write_text("approve: [a-0002]\nreject: []\n")
    assert book.manual_decisions() == [(True, "A-0002")]


def test_mode_must_be_paper(root):
    p = root / "bot" / "config.yaml"
    p.write_text(p.read_text().replace("mode: PAPER", "mode: LIVE"))
    with pytest.raises(SystemExit):
        load_config()


def _survivor(sid="S05"):
    from desk import book
    book.save_strategies({sid: {"status": "survivor", "params": {"n": 55}, "backtest_id": "BT-TEST",
                                "ev_stats": {"n": 200, "wins": 90, "base_rate": 0.45, "avg_win_r": 1.8,
                                             "avg_loss_r": 1.0, "avg_cost_r": 0.02, "mean_net_r": 0.12,
                                             "mc_dd95_pct": 0.08, "trades_per_month": 4.0}}})


def test_standing_yes_promotes_a_survivor_straight_to_paper(root):
    from desk import book, research
    from desk.core import ensure_dirs
    ensure_dirs()
    cfg = load_config()
    assert cfg["approvals"]["auto_promote_to_paper"] is True
    _survivor()
    research.rank(cfg, {"BTC": "bull", "ETH": "bull"})
    assert book.get("S05")["status"] == "paper"
    assert book.approvals() == []                                   # no yes/no question was needed
    notes = book.unsent_auto_promotions()
    assert len(notes) == 1 and "S05" in notes[0]["text"] and "pause" in notes[0]["text"]
    assert book.unsent_auto_promotions() == []                      # each note goes out once


def test_without_standing_yes_a_survivor_still_waits_for_kevin(root):
    from desk import book, research
    from desk.core import ensure_dirs
    ensure_dirs()
    cfg = load_config()
    cfg["approvals"]["auto_promote_to_paper"] = False
    _survivor()
    research.rank(cfg, {"BTC": "bull", "ETH": "bull"})
    assert book.get("S05")["status"] == "approval_pending"
    assert book.approvals()[0]["status"] == "pending"
    cfg["approvals"]["auto_promote_to_paper"] = True                # turning it on approves the old ask
    research.rank(cfg, {"BTC": "bull", "ETH": "bull"})
    assert book.get("S05")["status"] == "paper"
    assert book.approvals()[0]["status"] == "approved"


def test_pause_list_stops_a_paper_strategy(root):
    from desk import book
    _survivor()
    book.set_status("S05", "paper")
    (root / "bot" / "approvals.yaml").write_text("approve: []\nreject: []\npause: [s05]\n")
    assert book.manual_pauses() == ["S05"]
