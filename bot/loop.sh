#!/usr/bin/env bash
# Keeps the desk on its hourly clock without relying on GitHub's cron, which can skip brand-new
# repos for days. One GitHub Actions job runs this for a few hours:
#   - the full desk run at :07 past every hour (bars close on the hour), state committed after each
#   - every minute in between: answer Telegram (pairing, 'status', yes/no, pauses) - no trading
#   - a change to .github/run-now starts the full run early
# then the workflow starts the next stretch. Disable the "desk" workflow to stop everything.
set -u
cd "$(git rev-parse --show-toplevel)"
END=$(( $(date +%s) + ${LOOP_MINUTES:-270} * 60 ))

save() {
  git add -A
  git diff --cached --quiet && return 0
  git commit -q -m "desk: $(date -u +%Y-%m-%dT%H:%MZ) [paper]"
  for i in 1 2 3; do
    # this run's fresh state wins any conflict on the bot's own files
    git pull --rebase -X theirs -q origin main && git push -q origin HEAD:main && return 0
    git rebase --abort 2>/dev/null || true
    sleep 5
  done
  echo "push failed after 3 tries"
  return 1
}

update() {  # pick up code or config changes pushed since the last run
  git pull --rebase -X theirs -q origin main || git rebase --abort 2>/dev/null || true
}

runnow() { git rev-parse "$1:.github/run-now" 2>/dev/null; }
LAST_RUNNOW=$(runnow HEAD)   # run-now as of the last full run

desk_run() {
  update
  LAST_RUNNOW=$(runnow HEAD)
  (cd bot && python -m desk run "$@") || echo "desk run exited with an error (logged in bot/logs)"
  save
}

if [ "${FIRST_RUN:-now}" = "now" ]; then
  desk_run ${TASK:-}
fi

while :; do
  now=$(date +%s)
  next=$(( now - now % 3600 + 420 ))                 # this hour's :07 UTC ...
  [ "$next" -le "$now" ] && next=$(( next + 3600 ))  # ... or the next one
  [ "$next" -gt "$END" ] && break
  while [ "$(date +%s)" -lt "$next" ]; do
    sleep 60
    (cd bot && timeout 120 python -m desk listen) || true
    save || true
    # Gate 8 permutation work (only when a strategy is waiting for it), in chunks that end before :05
    left=$(( next - $(date +%s) - 150 ))
    if [ "$left" -gt 120 ] && [ -f bot/state/permutation_jobs.json ] && grep -q '"pending"' bot/state/permutation_jobs.json; then
      chunk=$(( left < 420 ? left : 420 ))
      (cd bot && timeout $(( chunk + 300 )) python -m desk deep "$chunk") || true
      save || true
    fi
    if git fetch -q origin main 2>/dev/null && [ "$(runnow FETCH_HEAD)" != "$LAST_RUNNOW" ]; then
      echo "run-now changed: running early"
      break
    fi
  done
  desk_run
done
echo "stretch finished at $(date -u +%H:%MZ); the workflow starts the next one"
