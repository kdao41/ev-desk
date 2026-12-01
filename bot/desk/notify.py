"""Delivery: every message is saved under reports/ and shown in the GitHub run summary.
With the TELEGRAM_BOT_TOKEN secret set, it also goes to Telegram once the chat is paired
(TELEGRAM_CHAT_ID secret, or one "pair <code>" message), and Kevin's "yes A-0001" replies come back."""
from __future__ import annotations

import hashlib
import html
import os

import requests

from .core import log_event, now_utc, paths, read_json, write_json

API = "https://api.telegram.org/bot{token}/{method}"


def pair_code(tok: str) -> str:
    """Kevin sends "pair <code>" to the bot once. The code comes from the secret token, so it never
    appears in this public repo, and only someone holding the token can know it."""
    return hashlib.sha256(tok.encode()).hexdigest()[:6]


def _key(tok: str) -> int:
    return int(hashlib.sha256((tok + "|chat").encode()).hexdigest()[:15], 16)


def _stored_chat(tok: str) -> str | None:
    """The paired chat ID is kept encrypted with a key derived from the token (the repo is public)."""
    enc = read_json(paths().state / "telegram.json", {}).get("chat_enc")
    return str(int(enc, 16) ^ _key(tok)) if enc else None


def _tg():
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and not chat:
        chat = _stored_chat(tok)
    return (tok, chat) if tok and chat else (None, None)


def telegram_status() -> str:
    tok = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not tok:
        return "not configured (reports/ only): add the TELEGRAM_BOT_TOKEN secret"
    if _tg()[1]:
        return "configured and paired"
    return f"token set, not paired yet: send the bot the message 'pair {pair_code(tok)}'"


def pair_if_needed() -> str | None:
    """With a token but no chat ID, adopt the private chat that sends the pairing message."""
    tok = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not tok or _tg()[1]:
        return None
    st_path = paths().state / "telegram.json"
    st = read_json(st_path, {"offset": 0})
    try:
        r = requests.get(API.format(token=tok, method="getUpdates"), timeout=20,
                         params={"offset": st.get("offset", 0), "timeout": 0})
        r.raise_for_status()
        updates = r.json().get("result", [])
    except Exception as e:  # noqa: BLE001
        log_event("error", f"telegram pairing poll failed: {e!r}")
        return None
    want = f"pair {pair_code(tok)}"
    found = None
    others: set[int] = set()
    for u in updates:
        st["offset"] = max(st.get("offset", 0), u["update_id"] + 1)
        msg = u.get("message") or {}
        chat = msg.get("chat", {})
        if chat.get("type") == "private" and chat.get("id", 0) > 0:
            if str(msg.get("text", "")).strip().lower() == want:
                found = int(chat["id"])
            else:
                others.add(int(chat["id"]))
    for cid in others - {found}:
        # say the bot is alive without revealing the code (anyone can message a bot)
        try:
            requests.post(API.format(token=tok, method="sendMessage"), timeout=20,
                          json={"chat_id": cid, "text": "EV Desk here. This chat isn't paired yet: send the exact "
                                                        "pairing message Claude gave you ('pair' plus 6 characters)."})
        except Exception:  # noqa: BLE001
            pass
    if found:
        st["chat_enc"] = format(found ^ _key(tok), "x")
        st["paired_at"] = now_utc().isoformat(timespec="seconds")
        log_event("telegram_paired", "chat paired (ID stored encrypted)")
    write_json(st_path, st)
    return str(found) if found else None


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
