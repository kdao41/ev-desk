# EV Desk — +EV calibration desk (paper only)

A paper-trading research lab for 13 crypto perpetuals (BTC, ETH, SOL, XRP, DOGE, ADA, LINK, LTC, AVAX,
DOT, BCH, ETC, ATOM), built from the "+EV Calibration Desk" setup
prompt. It downloads real market data, tests ideas against seven gates, sends Kevin only the paper
setups that still look positive after costs, and checks every week whether its probabilities were honest.

**MODE: PAPER.** No exchange keys, no wallets, no real orders. Real money is not part of this repo.

## Turn it on (about 10 minutes)

1. **Repo.** This must be a **public** repo. The bot keeps one GitHub Actions job running around the
   clock (see "How it stays on" below); public repos have no minute cap, while a private repo would use
   up GitHub Free's 2,000 minutes in about two days. Your research and paper results are public.
2. **Telegram (for the brief, tickets, alerts and your "yes" replies).**
   * Create a bot with **@BotFather** (`/newbot`) and copy its token.
   * In the repo: **Settings → Secrets and variables → Actions → New repository secret**, name
     `TELEGRAM_BOT_TOKEN`, value = the token. Never put the token in a file: the repo is public.
   * Send your bot one message: `pair <code>`. The code is the first 6 characters of the token's
     SHA-256 (the selftest run prints the exact message to send). Within a minute the bot pairs that chat
     and confirms in Telegram. The chat ID is stored encrypted with the token, so it isn't public.
     (Setting a `TELEGRAM_CHAT_ID` secret instead also works.)
   * Skip this and everything still lands in `reports/` and each run's summary page.
3. **Start.** Actions tab → **desk** → **Run workflow** with command `selftest` to check every data
   source, then run it once with no inputs. After that it keeps itself running.

**How it stays on.** GitHub's hourly cron never fired for this new repo, so each run is a ~4.5-hour
stretch (`bot/loop.sh`): the full desk run at :07 past every hour, Telegram answered every minute in
between, then it starts the next stretch itself. The cron stays as a backup. To stop everything,
disable the **desk** workflow (Actions tab → desk → ⋯ → Disable workflow).

The first few runs download 4+ years of history (resumable; about an hour of wall-clock). You get a
message when it's done, with the source used and the integrity results. The first research night
then runs at 9:00 p.m. Central.

## Dashboard

A live page of everything the bot is doing: paper equity and drawdown against the kill switch, R per
trade, the four desks (Scout, Quant, Skeptic, Builder), every strategy against the 7 gates, each
coin's regime and funding, open positions and orders, calibration, the latest brief, decisions waiting for
you, the event calendar, alerts and bot health. The bot rewrites `docs/data.json` at the end of every
hourly run; the page (`docs/index.html`) refreshes itself every 5 minutes.

To publish it (GitHub Pages needs a public repo on the free plan):
1. **Settings → General → Danger Zone → Change visibility → Public.**
2. **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch `main`, folder
   `/docs` → Save.**

It appears at `https://<your-username>.github.io/ev-desk/` within a few minutes. Anyone with the link
can see the paper results; no secrets are ever written to it.

## Talking to it

| you want to | do this |
|---|---|
| approve a restart after the kill switch, or a challenger swap | reply `yes A-0001` in Telegram (or `no A-0001`) — or add the ID under `approve:` in `bot/approvals.yaml` |
| new strategies | nothing to do: a strategy that passes all 7 gates starts paper trading on its own (your standing yes, `approvals.auto_promote_to_paper` in `bot/config.yaml`) and Telegram tells you |
| experimental (lab) account | strategies that broke even after costs but failed a gate paper-trade a separate $10,000 account, every signal at 1% risk with its own looser limits (`lab: account:`), tickets marked `[LAB, not validated]`; turn off with `lab: enabled: false` in `bot/config.yaml` |
| multi-market trend prices | free key from tiingo.com (sign up, then Account → API → Token), saved as the repository secret `TIINGO_API_KEY` (Settings → Secrets and variables → Actions → New repository secret). Without it the trend account waits. |
| stop a paper strategy | tell Claude, or add it under `pause:` in `bot/approvals.yaml` (e.g. `pause: [S05]`) |
| see status now | send `status` to the bot (answered within a minute) |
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
