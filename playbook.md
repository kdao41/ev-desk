# EV Desk playbook

**MODE: PAPER.** This lab studies markets with simulated money only. Real money is never part of it.
That decision is Kevin's, made separately, and it waits for 30+ paper trades that match the backtest.

## Mandate (one line)

We trade 13 crypto perpetuals (BTC, ETH and 11 large altcoins, Kevin's call on 2026-12-01) on paper with $10,000 of paper capital, we lose at most 1% per trade,
3% per UTC day and 15% from the high before everything stops, and we never use exchange keys, wallets,
real orders or real deposits.

## Setup answers (section 2)

Kevin chose "the standard" for every question on 2026-11-30. These are the values in force.
Changing any of them is a rule change: edit `bot/config.yaml` on GitHub (that edit is the approval).

| # | question | answer |
|---|---|---|
| 1 | Lab name, markets, data | EV Desk · BTC, ETH, SOL, XRP, DOGE, ADA, LINK, LTC, AVAX, DOT, BCH, ETC, ATOM perps · public data only (Hyperliquid, Binance archive, Coinbase) |
| 2 | Paper capital and limits | $10,000 · 1% risk per trade · −3% daily stop (UTC day) · −15% from the high stops everything |
| 3 | Time zone and brief | America/Chicago · morning brief 7:00 a.m. |
| 4 | Brief delivery | Telegram (every report is also saved under `reports/` and in the GitHub run summary) |
| 5 | Timeframes and max trades | intraday and swing on 1h–4h bars (plus one daily-bar system) · max 3 new paper trades per UTC day · no scalping |
| 6 | Setups per morning | up to 3 |
| 7 | Leverage and shorting | 1x · shorts allowed |
| 8 | Experience | experienced quant modeller (walk-forward, CLV, calibration, kill rules); explain crypto market structure, skip statistics basics |
| 9 | Where it runs | public GitHub repo, GitHub Actions: a self-restarting job that runs the desk at :07 every hour |
| 10 | Real-money venue, if ever | undecided · paper costs use Hyperliquid's real tier-0 schedule (0.045% taker, 0.015% maker); a Coinbase US profile is in the config to verify if that venue is ever chosen |

## Markets and data (section 5)

* **Traded on paper:** BTC, ETH perpetuals, priced from Hyperliquid's public API (read-only; no account).
* **Research history (4+ years, from 2020-01-01):** Binance USD-M perp archive files (klines, funding,
  open-interest metrics), checksummed. Binance's live futures API blocks US IPs; if the static archive is
  also blocked from GitHub's servers, the bot falls back to Coinbase hourly spot candles (2020+) and
  Hyperliquid funding history (2023+). Which path ran is logged in `data/sources.md`.
* **Research-only coins (never traded):** BNB (no Coinbase price to cross-check) plus delisted MATIC,
  LUNA and FTT on purpose. Every strategy is tuned and tested on all 17 coins, then judged coin by coin
  and on the 13 traded coins. Thinner coins get 1.5–3x the slippage, in backtests and paper fills alike.
* **Experimental (lab) account (Kevin, 2026-12-03):** killed strategies whose out-of-sample mean after costs was
  0R or better trade a separate $10,000 paper account exactly as tested (every signal, fixed 1% risk, same daily
  limit, trade cap, kill switch and correlation rule). Forward data only: never counts toward calibration, the
  scorecard or "ready", and a lab strategy reaches the main account only by passing every gate.
* **More coins, same risk:** positions that move together (correlation above 0.7) count as one 1% bet,
  so an altcoin trade in the same direction as an open BTC trade gets no extra room. Still at most
  3 trades a day and 3% open risk in total.
* **Rules:** real data only, every download logged with source and time · UTC everywhere · no lookahead
  (signals use closed bars only) · gaps, duplicates, zero-volume bars and bad prints are dropped and
  logged in `data/integrity.md` (an extreme candle with real volume behind it, like a crash, is kept: only
spikes with no volume behind them count as bad prints) · missing prices are never filled; the test waits ·
paid data, scraping
  or signal groups need Kevin first.

## Risk and safety rules (section 14)

1. Risk per trade never above 1% of the paper account (fractional Kelly, at most 25% of Kelly, below that cap).
2. Daily loss −3%: no new entries until the next UTC day.
3. Kill switch −15% from the paper high: everything is flattened at the next open and the bot waits for Kevin's "yes".
4. Leverage never above 1x. No martingale, no averaging down, no moving or removing a stop.
5. Every position has a stop from the bar it fills on.
6. Paper only: no exchange keys, no wallets, no real orders, no real deposits.
7. No invented numbers. Real data or blank; estimates are labelled.
8. Kevin's research only. Never other people's money, never signals for sale.
9. Ask Kevin first: any new market, rule change, strategy promotion, or anything touching real money.
10. Nothing here is financial advice.

Also enforced: positions that move together (correlation > 0.7, same direction) share one 1% risk budget;
total open risk stays under 3%; size halves in high-volatility regimes and after event releases.

## The four roles

The prompt's four Bots are stages of one program: **Scout** = `desk/scan.py` (scans at 8 a.m., 8 p.m.
and after any 3x move), **Quant** = `desk/quant.py` + `desk/gates.py` (backtests, walk-forward, gates),
**Skeptic** = the attack list at the end of `desk/gates.py`, **Builder** = `desk/paper.py` (the paper bot).
Backtests and paper trading share one fill engine (`desk/engine.py`), so paper fills follow the same
rules the backtest assumed.

## How a trade happens

1. An idea is written with a reason and a named losing side (Gate 1), then coded with exact entry,
   exit, stop and size rules (`bot/desk/strategies/`).
2. The overnight pipeline backtests it on 4+ years with fees, spread, slippage and funding, then runs
   the 7 gates and the Skeptic. Most ideas die; they go to `killed.md` with the gate they failed.
3. A survivor is ranked at 5:00 a.m. Under Kevin's standing yes (2026-12-01, `approvals.auto_promote_to_paper`)
   it goes straight to paper and Kevin gets a Telegram note with its backtest numbers; with the setting off
   he gets one approval message instead. A survivor in a family that already has a paper strategy
   shadow-tests as a challenger, and replacing the champion still asks first.
4. Once it's on paper, the hourly bot watches for that strategy's signal on the latest closed bar. A signal
   becomes a paper order only if the regime matches, the score is 8+ out of 10, EV is above +0.15R after
   costs from 50+ real analogs, no event blackout applies, and every risk limit has room.
5. The order goes live one bar later. Limits fill only when price trades through them. Stops fill at
   the next available price, which can be worse than the stop.

## The 7 gates (section 6) as coded, plus gate 8

| gate | test | pass bar |
|---|---|---|
| 1 Reason | who loses and why, a checkable prediction and a kill rule, written before any test | all four present and specific |
| 2 Costs | real maker/taker fees, slippage, funding — then doubled (funding income is not doubled) | OOS mean R > 0 at 2x costs |
| 3 Out of sample | walk-forward: tune on 12 months, test the next 3, roll 3 months | combined OOS R > 0 |
| 4 Robustness | neighbouring grid points; every coin in the pool (delisted included); the traded coins alone; bull / bear / chop phases; calendar years | ≥70% of neighbours positive; ≥60% of coins (20+ trades) positive; BTC/ETH positive on their own; no phase below −0.25R and at least half positive; at least half of years positive |
| 5 Luck check | 5,000 Monte Carlo shuffles of the trades the paper account would take (traded coins); deflated Sharpe counting every variant ever tried, against pure sampling noise | worst-5% drawdown ≤ 15% at 1% risk; deflated Sharpe probability ≥ 0.95 |
| 6 Baseline | 100 runs of random entries with the same exits; buy & hold; plain trend-following (S00) over the same span | beats the random runs' 90th percentile, buy & hold's annual Sharpe and S00's annual Sharpe |
| 7 Sample | out-of-sample trades | 100+ (50+ for slow daily systems), and 30+ on the traded coins |

**Skeptic** (after the gates): double fees, limit orders needing 3x the trade-through to fill (fills that
only just happen are the ones adverse selection makes worst), entries one bar late, walk-forward dates
shifted 1 and 2 months, parameters moved ±20%, best 5 trades removed. Any one failing kills the idea.

**Gate 8, permutation (after the Skeptic, added 2026-12-02):** Timothy Masters' test. Each coin's history
is shuffled bar by bar (bar shapes and gaps shuffled separately; same start, end and distribution of
moves, every time pattern destroyed) and the whole grid is re-tuned on it, 200 times: pass if p < 1%.
Then the first 12-month training window is kept, the rest shuffled, and the full walk-forward re-run,
200 times: pass if p < 1%. p = (shuffles at least as good as the real result + 1) / (shuffles + 1).
It runs in the idle minutes between hourly runs and stops as soon as the answer is clear. A strategy
waiting for it shows as "Final luck test"; only a pass makes it a survivor.

**Fills:** limit entries and take-profit targets fill only when price trades 3 bps through them and pay
the maker fee; market entries, stops and time exits pay the taker fee plus slippage.

**Budget:** at most 50 variants a day, every one logged in `backtests/registry.csv`.

## Scoring (section 7)

| part | points |
|---|---|
| Evidence 0–4 | passed everything · OOS trades ≥ 2x minimum · 70%+ of test windows positive · deflated Sharpe ≥ 0.99 |
| Fit 0–3 | today's regime is one it was built for · regime stable 3+ days · setup inside the 10th–90th percentile of tested setups |
| Trade quality 0–3 | reward:risk ≥ 2 · stop between 0.5 and 3 ATR · size ≤ 0.5% of 24h volume and spread ≤ 0.1% |

Only 8+ goes in the brief or gets traded. Below 8 stays on the watchlist.

## Regime filter and events (section 10)

Daily, per market, from closed UTC days: **trend** = price above a rising 50-day average (or below a
falling one: that's a downtrend, direction recorded); **range** = 50-day average flat (moved less than
2% over 10 days); **high volatility** = yesterday's range more than 1.75x its 30-day norm (size halves).

Event days (CPI 8:30 a.m. ET, FOMC statement 2:00 p.m. ET, dates only from the official BLS and Fed
calendars in `bot/events.yaml` and `calendar.md`): no new entries from 30 minutes before to 30 minutes
after; then wait 15 minutes, confirm the price on Hyperliquid and Coinbase agree within 0.3%, and
resume at half size for the rest of the UTC day. Two hours before a release, if a gap of 2x the stop
distance through every open stop would break the daily loss limit, positions are closed. Never trade
the headline.

## Rhythm (section 9, Central time)

| time | what |
|---|---|
| every hour (:07) | data refresh, paper fills/stops/targets/funding, health check, drift alarm, new paper orders |
| 5:00 a.m. | rank survivors, ask for promotions |
| 7:00 a.m. | morning brief + up to 3 tickets |
| 8:00 a.m., 8:00 p.m. (+ any 3x move) | scan |
| 3:00 p.m. | paper fills vs backtest assumptions |
| 6:00 p.m. | end of day (P&L, trades, alerts, lesson, tonight's plan) |
| 9:00 p.m. | research night: Quant + Skeptic within the budget |
| Sunday 6:00 p.m. | weekly calibration and profit report |
| 1st of month, 3:00 a.m. | re-run champions on fresh data; re-check event calendar |

Crypto runs 24/7, so the bot does too.

## Where this build differs from the prompt, and why

* **Hourly, not streaming.** The desk runs once an hour at :07 (Telegram is answered every minute in between). Resting stops, targets and limit
  orders are simulated against every closed bar, so nothing is missed between runs; but a *new* signal
  is only acted on if it's from the latest closed bar (a late run skips it rather than back-trading).
  The heartbeat bar is "newest closed bar under 2 hours old", not 2 minutes.
* **Ideas come from Kevin + Claude sessions**, not an unattended agent. The bot scans, tests, ranks
  and reports on its own; writing a new idea and coding it happens in a session, which keeps Gate 1 honest.
* **Approval is per strategy, not per trade, and new strategies are pre-approved.** Kevin gave a standing
  yes on 2026-12-01: anything that passes all 7 gates paper-trades automatically, each setup is sent as a
  ticket, and `pause: [Sxx]` in `bot/approvals.yaml` stops one. Kill-switch restarts, challenger swaps,
  new markets and rule changes still ask. Real money is never automatic.
* **Event blackouts apply to paper trading only.** Backtests don't skip historical CPI/FOMC windows
  (the past release dates aren't loaded); that's under 1% of hours.
* **Deflated Sharpe counts every variant ever tried across all strategies**, and measures them against
  sampling noise (about 1/trades per variant). Measuring against the spread between genuinely different
  ideas made the bar unreachable for any real edge, so that was changed on 2026-12-01.
* **Real money needs a longer record than the prompt's 30 trades.** This desk shows progress toward
  100+ closed paper trades over 90+ days. Two-week AI trading contests in 2025–26 showed how much short
  records are luck. The decision is still Kevin's, outside the bot.
* **S00, plain trend-following, is a yardstick.** It's the best-documented crypto effect under realistic
  costs. Every other idea has to beat its Sharpe over the same period, not just buy & hold.
* **Limit orders by default, with one exception.** Fades (S01) use limit orders that fill only when
  price trades through. Breakout, flush and trend entries use a market order at the next bar's open
  with slippage charged, because a limit there would only fill on the trades that fail.
* **Exchange minimum.** Hyperliquid's docs give tick and lot rules (5 significant figures, ≤ 6 − szDecimals
  decimals, size to szDecimals) but no minimum order value; the bot assumes $10 (`min_order_value_usd`).
* **Paper venue vs research venue.** Backtests use Binance (or Coinbase) prices; paper uses Hyperliquid.
  The afternoon drift check and the weekly report watch for the difference.

## Golden rules

* No reason, no test.
* No passing all 7 gates, no setup.
* No score of 8+, no brief.
* No stop in the simulator, no trade.
* No positive EV after costs, no trade.
* No analogs, no estimate.
* No calibration check, no promotion.
* Real money is never part of this prompt.
