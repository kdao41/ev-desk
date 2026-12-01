"""Strategy interface. Gate 1 (Reason) is enforced here: no reason, no test."""
from __future__ import annotations

import hashlib
import itertools
import json
from dataclasses import dataclass, field

import pandas as pd

from ..engine import Signal


@dataclass
class Strategy:
    id: str
    name: str
    family: str
    reason: str            # why the edge should exist
    who_pays: str          # the named losing side
    checkable: str         # a prediction that can be checked in data
    kill_if: str           # what proves it wrong
    regimes: tuple         # regimes it was built for: trend / range / volatile
    style: str             # "intraday" or "slow_swing" (sets the Gate 7 sample bar)
    needs: tuple = ()      # extra data columns: "funding_level", "oi"
    grid: dict = field(default_factory=dict)
    defaults: dict = field(default_factory=dict)
    fit_feature: str = ""  # feature used to check today's setup is inside the tested range
    timeframe: str = "1h"

    def gate1_ok(self) -> tuple[bool, str]:
        missing = [k for k in ("reason", "who_pays", "checkable", "kill_if")
                   if len(getattr(self, k).strip()) < 20]
        if missing:
            return False, f"missing or vague: {', '.join(missing)}"
        return True, "reason, losing side, checkable prediction and kill rule written before testing"

    def variants(self) -> list[dict]:
        keys = sorted(self.grid)
        return [dict(zip(keys, vals)) for vals in itertools.product(*(self.grid[k] for k in keys))]

    def has_data(self, df: pd.DataFrame) -> bool:
        for col in self.needs:
            if col not in df or df[col].notna().sum() < 24 * 200:
                return False
        return True

    def signals(self, df: pd.DataFrame, params: dict) -> list[Signal]:  # pragma: no cover
        raise NotImplementedError

    def in_regime(self, label: str) -> bool:
        return label in self.regimes


def variant_id(strategy_id: str, params: dict) -> str:
    blob = json.dumps({"s": strategy_id, "p": params}, sort_keys=True)
    return strategy_id + "-" + hashlib.sha1(blob.encode()).hexdigest()[:8]


def shift_params(params: dict, factor: float) -> dict:
    """Move every numeric parameter by a factor (Skeptic: parameters moved 20%)."""
    out = {}
    for k, v in params.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            out[k] = v
        elif isinstance(v, int):
            out[k] = max(1, int(round(v * factor)))
        else:
            out[k] = round(v * factor, 6)
    return out


def neighbours(grid: dict, params: dict) -> list[dict]:
    """Grid points one step away in one parameter (Gate 4: no cliff, neighbours also work)."""
    out = []
    for k, vals in grid.items():
        vals = list(vals)
        if params.get(k) not in vals:
            continue
        i = vals.index(params[k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                p = dict(params)
                p[k] = vals[j]
                out.append(p)
    return out
