# Learning

Lessons, current rules and reviews (section 13). One change at a time, named in the log.
No verdict on anything under 30 trades: a handful of trades is noise.

## Current rules

See `playbook.md` (mandate, limits, gates, scoring) and `bot/config.yaml` (every number).

## Change log

| date | change | why | who approved |
|---|---|---|---|
| 2026-11-30 | Lab created with the default setup answers | Kevin chose "the standard" for all setup questions | Kevin |
| 2026-12-01 | First research night on real data (Binance archive, 2020–2026, 8 coins): S01–S04 all killed at Gate 2; S02 flush reversal −0.54R/trade, fees alone 0.165R/trade | Short-horizon setups with tight stops lose to costs | — (result, not a change) |
| 2026-12-01 | Fees split by order type at Hyperliquid's real tier 0 (taker 0.045%, maker 0.015%); limits must trade 3 bps through | The prompt says "use my real tier"; flat 0.05% overcharged limit orders 3x | Kevin ("do what makes it most realistic") |
| 2026-12-01 | Data cleaner keeps extreme candles with real volume; candles re-downloaded | v1 deleted real crash bars (e.g. 2020-03-13), the very events S02 trades | Kevin |
| 2026-12-01 | Research pool widened to 17 coins incl. delisted MATIC/LUNA/FTT; robustness judged coin by coin and on BTC/ETH alone | 2 coins gave too few trades for honest statistics | Kevin |
| 2026-12-01 | Standing yes: strategies that pass all 7 gates go straight to paper (`approvals.auto_promote_to_paper: true`); Telegram note instead of a yes/no question; `pause:` list in approvals.yaml | Paper money only; saves a round trip | Kevin |
| 2026-12-01 | Bot keeps itself running: ~4.5-hour Actions stretches that run the desk at :07 hourly, answer Telegram every minute, then start the next stretch; cron kept as backup | GitHub's cron never fired for the new repo (0 scheduled runs in 10 hours) | Claude (fix) |
| 2026-12-01 | Traded coins: BTC+ETH → 13 (adds SOL, XRP, DOGE, ADA, LINK, LTC, AVAX, DOT, BCH, ETC, ATOM); BNB stays research-only (no Coinbase cross-check); per-coin slippage now applied to paper fills too | More setups to choose from; correlated trades still count as one bet | Kevin |
| 2026-12-02 | Gate 5 drawdown counts only the trades the account would take (one bet per direction at a time, 3 a day, 3 open); test budget resets per research night (noon to noon) | With 13 coins the drawdown check summed every coin's trades; a manual run after midnight had used the Dec 1 night's budget | Claude (fix) |
| 2026-12-02 | Gate 8: permutation tests (in-sample re-tune on 200 shuffled histories, p<1%; walk-forward on 200 shuffles after the first window, p<1%) | Checks the whole tuning process against pattern-free data, the failure mode most likely to fool a 17-coin grid search | Kevin |
| 2026-12-02 | Added S07 (4-hour squeeze breakout) and S08 (daily trend pullback), slow versions of S03/S04 | Dec 2 results: hourly ideas paid 0.15-0.24R a trade in costs, the daily yardstick 0.015R; S03 had ~+0.09R before costs. Cost check only (no returns looked at): S07 0.080R, S08 0.030R a trade. Adds 16 variants to the multiple-testing count | Kevin |
| 2026-12-03 | Open-interest history downloaded for SOL, XRP, DOGE, BNB too (10 min an hour); S06 needs it on 5+ coins | Since the 13-coin change S06 needed OI on non-traded coins that never had it, so it was deferred every night | Claude (fix) |
| 2026-12-03 | Experimental (lab) paper account: killed strategies with out-of-sample net >= 0R/trade (now S00, S01, S07) trade a separate $10,000 paper account as tested: every signal, fixed 1% risk, same limits; labelled LAB everywhere | Kevin wants live forward data instead of empty tables. Replay of the last 12 months through the account rules: ~110 trades (~2 a week), -0.18R/trade, about -20R (would have tripped the -15% kill switch); expect losses | Kevin |
| 2026-12-07 | Lab risky mode: its own limits (8 trades a day, 8% open risk, correlation rule off, -5% daily stop, -30% kill switch; still 1% a trade) and min out-of-sample R lowered to -0.02 (adds S05, S06). Idea-session guard (bot/tools/idea_guard.py) | Kevin wants results. Replay: ~8 trades a week; whole out-of-sample +0.021R/trade (+30R) with a 48R worst drawdown; last 12 months -0.057R/trade (-23R) | Kevin |
| 2026-12-07 | Multi-market trend (M01): 12-month time-series momentum on 10 ETFs (US/intl/EM stocks, long and 7-10y Treasuries, gold, oil, agriculture, dollar, REITs), volatility-sized to 12%/yr, up to 2x gross, weekly rebalance, fills at the next close, 3 bps per turnover + 5%/yr financing above 1x; own $10,000 paper account | Crypto coins move together, so S00's trend edge was one bet; trend is documented across 58 unrelated futures markets (Moskowitz, Ooi & Pedersen 2012). Textbook settings, no tuning: one trial | Kevin |
| 2026-12-07 | ETF prices from Tiingo's API with a free key (secret TIINGO_API_KEY); Stooq as fallback; honest User-Agent | Yahoo answered HTTP 429 and Stooq refused connections from GitHub's servers. Getting around a site's blocks with browser-like headers is not acceptable, so the account waits for an authorized source | Claude (fix) |
| 2026-12-07 | Added S09 (funding-filtered daily breakout), S10 (volatility-scaled weekly trend) and S11 (weekend thin-book reversion), 8 variants each | Idea session: S09 fixes S05's funding cost, S10 fixes S00's whipsaw, S11 codes idea 14. Cost check only (no returns looked at), average over each grid: S09 0.028R, S10 0.042R, S11 0.012R a trade. Adds 24 variants to the multiple-testing count. Cross-sectional and BTC-leads-altcoins ideas wait: a strategy only sees one coin's frame | Claude (scheduled idea session) |
| 2026-12-10 | Added S12 (open-interest build in a flat range, codes idea 11) and S13 (carry-gated weekly trend, fixes S10's funding cost), 8 variants each | Idea session. Cost check only (no returns looked at), average over each grid: S12 0.009R, S13 0.028R a trade (S10's grid: 0.042R). Adds 16 variants to the multiple-testing count. The out-of-sample span starts 2023-07 (FTT's history starts in 2022), so a daily carry-crash short (slow S01) and a daily squeeze breakout (slow S07) were dropped before coding: no coin reached the 20 trades Gate 4 needs. Noticed, not changed: live Hyperliquid funding files hold no rates since 2026-09, so paper and lab trades are charged no funding and funding-based strategies (S01, S09, S12, S13) cannot signal on paper | Claude (scheduled idea session) |
| 2026-12-01 | S00 plain trend-following added as the yardstick in Gate 6; Skeptic attacks marginal limit fills | Most-documented crypto effect is the fair bar | Kevin |
| 2026-12-01 | Luck check variance = sampling noise across all variants tried | Cross-idea spread made the bar unreachable | Kevin |
| 2026-12-01 | Readiness bar shown: 100+ paper trades and 90+ days | AI trading contests showed short records are noise | Kevin |

## Reviews

Daily reviews (best and worst trade, paper versus expected R, one lesson) and weekly reviews are
appended below by the bot.

### Daily review 2026-12-01

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-02

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-03

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-04

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-05

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-06

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Weekly review 2026-12-07

```
WEEK Nov 30-Dec 07, 2026  |  MODE: PAPER
Paper P&L: +0.00 R   Predicted EV: +0.00 R   Gap: +0.00 R
Paper P&L without the best trade: +0.00 R
Trades: 0   Brier score: -   (last week -)
CALIBRATION   predicted -> realized (n)   [all closed paper trades]
  40-50%: - (0)    50-60%: - (0)
  60-70%: - (0)    70%+:   - (0)
Closing check: price moved our way - of trades at 4h, - at 24h
Costs paid: 0.00 R (fees 0.00, slippage 0.00, funding +0.00)
Best trade: [-]   Worst trade: [-]   Max drawdown: 0.0%
Paper bankroll in R since start: +0.00 R over 0 trades. Longest stretch below the previous high: 0h
By strategy: -
Real-money readiness (paper record): 0/100 trades, 0/90 days. Real money stays your separate decision.
Verdict: no verdict: 0 closed paper trades, need 30
Action: keep
Decision needed: none

SCOREBOARD (paper vs backtest)
S00 killed: paper no trades (0 trades) vs backtest - | this week: research→killed
S01 killed: paper no trades (0 trades) vs backtest - | this week: research→killed; killed→killed
S02 killed: paper no trades (0 trades) vs backtest - | this week: research→killed; killed→killed
S03 killed: paper no trades (0 trades) vs backtest - | this week: research→killed; killed→killed
S04 killed: paper no trades (0 trades) vs backtest - | this week: research→killed; killed→killed
S05 killed: paper no trades (0 trades) vs backtest - | this week: research→killed
S06 killed: paper no trades (0 trades) vs backtest - | this week: research→killed
S07 killed: paper no trades (0 trades) vs backtest - | this week: research→killed
S08 killed: paper no trades (0 trades) vs backtest - | this week: research→killed
```

### Daily review 2026-12-07

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-08

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-09

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-10

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)

### Daily review 2026-12-11

- No closed paper trades.
- Lesson: No trade is a valid result: nothing cleared score 8+ and +0.15R after costs. (auto)
