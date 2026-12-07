"""Guard for the twice-weekly idea session (run before every push it makes).

The idea session may only ADD strategies and notes. It may not touch the gates, the engine, the
limits, the config or any existing strategy, because a researcher that can edit its own exam can
pass anything. Exit code 0 = safe to push; anything else = do not push.

    python bot/tools/idea_guard.py            # compares the working tree + commits with origin/main
"""
from __future__ import annotations

import subprocess
import sys

ALLOWED = {"bot/desk/strategies/library.py", "ideas.md", "learning.md"}
ALLOWED_PREFIX = ("bot/tests/test_ideas_",)
MAX_VARIANTS = 8
MAX_NEW = 3


def sh(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def main() -> int:
    sh("git", "fetch", "-q", "origin", "main")
    changed = [f for f in sh("git", "diff", "--name-only", "FETCH_HEAD").split() if f]
    changed += [f for f in sh("git", "ls-files", "--others", "--exclude-standard").split() if f]
    bad = [f for f in changed if f not in ALLOWED and not f.startswith(ALLOWED_PREFIX)]
    if bad:
        print("BLOCKED: the idea session may not change:", ", ".join(sorted(set(bad))))
        return 2
    removed = [l for l in sh("git", "diff", "-U0", "FETCH_HEAD", "--", "bot/desk/strategies/library.py").splitlines()
               if l.startswith("-") and not l.startswith("---") and l[1:].strip() not in ("]", "")]
    if removed:
        print("BLOCKED: existing strategy code was edited or removed (additions only):")
        print("\n".join(removed[:20]))
        return 3
    sys.path.insert(0, "bot")
    from desk.strategies.library import LIBRARY  # noqa: E402
    old = set(sh("git", "show", "FETCH_HEAD:bot/desk/strategies/library.py").split('id="')[1:])
    old_ids = {x.split('"')[0] for x in old}
    ids = [s.id for s in LIBRARY]
    if len(ids) != len(set(ids)):
        print("BLOCKED: duplicate strategy IDs")
        return 4
    new = [s for s in LIBRARY if s.id not in old_ids]
    if len(new) > MAX_NEW:
        print(f"BLOCKED: {len(new)} new strategies; at most {MAX_NEW} a session")
        return 5
    for s in new:
        n = len(s.variants())
        if n > MAX_VARIANTS:
            print(f"BLOCKED: {s.id} has {n} variants; at most {MAX_VARIANTS} (every variant raises the luck bar)")
            return 6
        for field in ("reason", "who_pays", "checkable", "kill_if"):
            if len(str(getattr(s, field, "")).strip()) < 20:
                print(f"BLOCKED: {s.id} needs a real '{field}'")
                return 7
    print(f"OK: {len(new)} new strateg{'y' if len(new) == 1 else 'ies'}: {', '.join(s.id for s in new) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
