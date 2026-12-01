"""Paths, config, time helpers, JSON state and the event log shared by every module."""
from __future__ import annotations

import csv
import json
import os
import traceback
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

BOT_DIR = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get("DESK_ROOT", BOT_DIR.parent)).resolve()

UTC = timezone.utc


@dataclass
class Paths:
    root: Path

    @property
    def bot(self) -> Path: return self.root / "bot"
    @property
    def state(self) -> Path: return self.root / "bot" / "state"
    @property
    def logs(self) -> Path: return self.root / "bot" / "logs"
    @property
    def data(self) -> Path: return self.root / "data"
    @property
    def raw(self) -> Path: return self.root / "data" / "raw"
    @property
    def clean(self) -> Path: return self.root / "data" / "clean"
    @property
    def backtests(self) -> Path: return self.root / "backtests"
    @property
    def strategies(self) -> Path: return self.root / "strategies"
    @property
    def reports(self) -> Path: return self.root / "reports"
    @property
    def trades_csv(self) -> Path: return self.root / "trades.csv"


def paths() -> Paths:
    return Paths(Path(os.environ.get("DESK_ROOT", ROOT)).resolve())


def ensure_dirs() -> None:
    p = paths()
    for d in (p.state, p.logs, p.raw, p.clean, p.backtests, p.strategies, p.reports):
        d.mkdir(parents=True, exist_ok=True)


def load_config(path: Path | None = None) -> dict:
    p = path or (paths().bot / "config.yaml")
    with open(p) as f:
        cfg = yaml.safe_load(f)
    if str(cfg.get("mode", "")).upper() != "PAPER":
        raise SystemExit("MODE must be PAPER. Real money is never part of this bot.")
    return cfg


def now_utc() -> datetime:
    override = os.environ.get("DESK_NOW")  # used by tests and dry runs
    if override:
        return datetime.fromisoformat(override).astimezone(UTC)
    return datetime.now(UTC)


def local_tz(cfg: dict) -> ZoneInfo:
    return ZoneInfo(cfg.get("timezone", "America/Chicago"))


def to_local(ts: datetime, cfg: dict) -> datetime:
    return ts.astimezone(local_tz(cfg))


def fmt_both(ts: datetime, cfg: dict) -> str:
    loc = to_local(ts, cfg)
    return f"{ts.astimezone(UTC):%Y-%m-%d %H:%M} UTC / {loc:%a %b %d %I:%M %p %Z}"


def ms(ts: datetime) -> int:
    return int(ts.timestamp() * 1000)


def from_ms(x: int | float) -> datetime:
    x = float(x)
    if x > 1e14:  # microseconds (Binance spot files from 2025 onward)
        x = x / 1000.0
    return datetime.fromtimestamp(x / 1000.0, UTC)


def floor_hour(ts: datetime) -> datetime:
    return ts.replace(minute=0, second=0, microsecond=0)


def read_json(path: Path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=str)
    os.replace(tmp, path)  # atomic: a crash never leaves half a state file


def append_csv(path: Path, row: dict, fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)


EVENT_FIELDS = ["time_utc", "mode", "kind", "symbol", "strategy", "ref", "detail"]


def log_event(kind: str, detail: str = "", symbol: str = "", strategy: str = "", ref: str = "") -> None:
    """Every order, fill, cancel and error goes here (section 8, rule 8)."""
    t = now_utc()
    p = paths().logs / f"events-{t:%Y-%m}.csv"
    append_csv(p, {"time_utc": t.isoformat(timespec="seconds"), "mode": "PAPER", "kind": kind,
                   "symbol": symbol, "strategy": strategy, "ref": ref, "detail": detail}, EVENT_FIELDS)


def log_line(msg: str) -> None:
    t = now_utc()
    p = paths().logs / f"run-{t:%Y-%m-%d}.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    first = not p.exists()
    with open(p, "a") as f:
        if first:
            f.write("MODE: PAPER\n")  # section 8, rule 1: the first log line shows the mode
        f.write(f"{t.isoformat(timespec='seconds')} {msg}\n")


def log_exception(where: str, exc: BaseException) -> str:
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))[-1500:]
    log_line(f"ERROR in {where}: {exc!r}\n{tb}")
    log_event("error", f"{where}: {exc!r}")
    return f"{where}: {exc!r}"


def utc_day(ts: datetime) -> str:
    return ts.astimezone(UTC).strftime("%Y-%m-%d")


def month_add(ts: datetime, months: int) -> datetime:
    y = ts.year + (ts.month - 1 + months) // 12
    m = (ts.month - 1 + months) % 12 + 1
    return ts.replace(year=y, month=m, day=1)


def hours_between(a: datetime, b: datetime) -> float:
    return (b - a) / timedelta(hours=1)
