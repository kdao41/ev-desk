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
