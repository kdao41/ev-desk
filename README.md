# EV Desk — +EV calibration desk (paper only)

A paper-trading research lab for BTC and ETH perpetuals, built from the "+EV Calibration Desk" setup
prompt. It downloads real market data, tests ideas against seven gates, sends Kevin only the paper
setups that still look positive after costs, and checks every week whether its probabilities were honest.

**MODE: PAPER.** No exchange keys, no wallets, no real orders. Real money is not part of this repo.

## Turn it on (about 10 minutes)

1. **Repo.** This should be a **private** repo. GitHub Free includes 2,000 Actions minutes a month for
   private repos; the bot is sized to use roughly 1,500–1,800 (hourly runs plus a 20-minute research
   night). Public repos have no minute cap, but your research would be public.
2. **Telegram (for the brief, tickets, alerts and your "yes" replies).**
   * In Telegram, message **@BotFather** → `/newbot` → copy the token.
   * Send your new bot any message, then open
     `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser and copy `"chat":{"id": ...}`.
   * In the repo: **Settings → Secrets and variables → Actions → New repository secret**:
     `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
   * Skip this and everything still lands in `reports/` and each run's summary page.
3. **Start.** Actions tab → **desk** → **Run workflow** with command `selftest` to check every data
   source, then run it once with no inputs. After that it runs itself every hour at :07.

The first few runs download 4+ years of history (resumable; about an hour of wall-clock). You get a
message when it's done, with the source used and the integrity results. The first research night
then runs at 9:00 p.m. Central.

## Talking to it

| you want to | do this |
|---|---|
| approve a promotion or restart after the kill switch | reply `yes A-0001` in Telegram (or `no A-0001`) — or add the ID under `approve:` in `bot/approvals.yaml` |
| see status now | send `status` to the bot (answered on the next hourly run) |
| change a rule or limit | edit `bot/config.yaml` on GitHub; log it in `learning.md` (one change at a time) |
| stop everything | Actions → desk → `···` → **Disable workflow** |
| force a task now | Run workflow with `task` = `scan`, `research`, `morning_brief`, `weekly`, … |

## What's where (section 15)

```
playbook.md     mandate, setup answers, limits, gates, rules, and where this build differs from the prompt
calendar.md     CPI / FOMC events in UTC and Central (from bot/events.yaml, official calendars only)
scan.md         latest scan: extremes + candidate cards from real analogs
ideas.md        24 hypotheses, each with the side that pays
killed.md       the graveyard, with the gate each idea failed
shortlist.md    scored survivors
strategies/     one card per strategy, with its backtest IDs and status history
backtests/      one folder per run (report, 20 trades to read by hand, OOS trades, equity plot) + registry.csv of every variant
trades.csv      every paper trade (the exact section-13 columns)
learning.md     lessons, change log, daily and weekly reviews
data/           clean/ (CSV partitions, UTC), sources.md (every download), integrity.md
reports/        morning/, tickets/, eod/, weekly/, alerts/, scan/, afternoon/
bot/            code (desk/), config.yaml, events.yaml, approvals.yaml, state/, logs/, tests/
```

## Tests

`cd bot && python -m pytest -q tests` checks the fill rules (limits only fill when traded through,
stops gap at the open, stop wins inside a bar), cost and funding maths, exchange rounding, sizing,
correlated-risk caps, the kill switch, the daily loss limit, a crash-and-restart replay, the missing-stop
alarm, walk-forward windows, and that no feature or signal looks ahead. `python tests/dry_run.py`
runs the whole hourly bot offline on **synthetic** prices (machinery check only; never results).

Nothing here is financial advice.
