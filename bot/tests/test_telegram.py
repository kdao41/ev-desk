import json
import os
import shutil

import pytest


@pytest.fixture()
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    (tmp_path / "bot" / "state").mkdir(parents=True)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:TESTTOKEN")
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    return tmp_path


class Resp:
    def __init__(self, payload):
        self.payload = payload
        self.status_code = 200

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


def test_pairing_only_accepts_the_code_from_a_private_chat(root, monkeypatch):
    from desk import notify
    code = notify.pair_code("123:TESTTOKEN")
    updates = {"result": [
        {"update_id": 1, "message": {"chat": {"id": 555, "type": "private"}, "text": "hello"}},
        {"update_id": 2, "message": {"chat": {"id": -9, "type": "group"}, "text": f"pair {code}"}},
        {"update_id": 3, "message": {"chat": {"id": 777001, "type": "private"}, "text": f" Pair {code.upper()} "}},
    ]}
    monkeypatch.setattr(notify.requests, "get", lambda *a, **k: Resp(updates))
    assert notify.telegram_status().startswith("token set, not paired")
    assert notify.pair_if_needed() == "777001"
    st = json.loads((root / "bot" / "state" / "telegram.json").read_text())
    assert "777001" not in json.dumps(st)            # stored encrypted: the repo is public
    assert st["offset"] == 4
    assert notify._tg() == ("123:TESTTOKEN", "777001")
    assert notify.telegram_status() == "configured and paired"
    assert notify.pair_if_needed() is None            # already paired: never re-pairs


def test_chat_id_secret_wins(root, monkeypatch):
    from desk import notify
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    assert notify._tg() == ("123:TESTTOKEN", "42")
