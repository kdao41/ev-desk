"""Delivery: every message is saved under reports/ and shown in the GitHub run summary.
If TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set, it also goes to Telegram, and Kevin's
"yes A-0001" replies come back the same way."""
from __future__ import annotations

import html
import os

import requests

from .core import log_event, now_utc, paths, read_json, write_json

API = "https://api.telegram.org/bot{token}/{method}"


def _tg():
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    return (tok, chat) if tok and chat else (None, None)


def save_report(kind: str, text: str) -> None:
    t = now_utc()
    d = paths().reports / kind
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{t:%Y-%m-%d}.md", "a") as f:
        f.write(f"\n<!-- {t.isoformat(timespec='minutes')} -->\n```\n{text}\n```\n")
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a") as f:
            f.write(f"### {kind}\n```\n{text}\n```\n")


def send(kind: str, text: str) -> None:
    if "MODE: PAPER" not in text:
        text = text.rstrip() + "\nMODE: PAPER"  # every report shows the mode
    save_report(kind, text)
    tok, chat = _tg()
    if not tok or os.environ.get("DESK_NO_SEND"):
        return
    for i in range(0, len(text), 3800):
        chunk = text[i:i + 3800]
        try:
            r = requests.post(API.format(token=tok, method="sendMessage"), timeout=20,
                              json={"chat_id": chat, "text": f"<pre>{html.escape(chunk)}</pre>",
                                    "parse_mode": "HTML", "disable_web_page_preview": True})
            if r.status_code != 200:
                r2 = requests.post(API.format(token=tok, method="sendMessage"), timeout=20,
                                   json={"chat_id": chat, "text": chunk})
                r2.raise_for_status()
        except Exception as e:  # noqa: BLE001
            log_event("error", f"telegram send failed: {e!r}")


def poll_replies() -> list[str]:
    """New text messages from Kevin's chat since the last poll."""
    tok, chat = _tg()
    if not tok:
        return []
    st_path = paths().state / "telegram.json"
    st = read_json(st_path, {"offset": 0})
    try:
        r = requests.get(API.format(token=tok, method="getUpdates"), timeout=20,
                         params={"offset": st["offset"], "timeout": 0})
        r.raise_for_status()
        updates = r.json().get("result", [])
    except Exception as e:  # noqa: BLE001
        log_event("error", f"telegram poll failed: {e!r}")
        return []
    texts = []
    for u in updates:
        st["offset"] = max(st["offset"], u["update_id"] + 1)
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id")) == str(chat) and msg.get("text"):
            texts.append(msg["text"])
    write_json(st_path, st)
    return texts
