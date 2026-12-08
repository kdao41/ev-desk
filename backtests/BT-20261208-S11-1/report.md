# BT-20261208-S11-1 — S11 Weekend thin-book reversion

Run 2026-12-08 03:09 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S11 Weekend thin-book reversion: On weekends CME is closed, bank rails that move dollars on and off exchanges are shut and institutional market makers run smaller books, so…
Who pays: Momentum chasers and leveraged retail traders who push price on thin weekend order books and pay for that liquidity when deeper weekday books (and CME/ETF arbitrage) return.
Gates passed: 2/7  OOS trades: 273
After costs: -0.2R total, 6.2% worst-5% drawdown, -0.001R avg
KILL IT IF: Net of costs it does no better than random entries with the same exits, or big midweek two-day moves revert just as much (then it is plain short-term reversal, not a weekend effect).
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.001R at 1x costs, -0.017R at 2.0x (avg cost 0.014R/trade: fees 0.009, slippage 0.007, funding -0.002; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -0.2R over 273 trades; 6/13 test windows positive |
| 4. Robustness | NO | neighbours positive 0% (3 tested); coins positive 50% of 6 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.003R over 244 trades; phases {"bull": -0.071, "bear": -0.038, "chop": 0.05}; years {"2023": -0.105, "2024": -0.287, "2025": 0.067, "2026": 0.083}; by coin {"ATOM": -0.016, "AVAX": 0.054, "BCH": 0.072, "BNB": 0.001, "DOT": -0.068, "ETH": -0.031} |
| 5. Luck check | NO | worst-5% shuffled drawdown 6.2% of account on the 79 trades the account would take (limit 15%); deflated Sharpe probability 0.060 after 100 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.001R vs random-entry 90th pct -0.019R; annual Sharpe -0.01 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 273 out-of-sample trades (need 50); 244 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S11-29e15d22 | -1.85 | 5 | -0.09 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S11-29e15d22 | -1.82 | 40 | -4.63 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S11-5a502de6 | -1.23 | 6 | -0.73 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S11-5a502de6 | -0.29 | 0 | +0.00 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S11-f9c352d8 | -0.35 | 10 | -3.14 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S11-5a502de6 | -0.99 | 18 | -5.89 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S11-070d75bb | -2.18 | 44 | +3.29 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S11-070d75bb | -1.34 | 38 | +2.51 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S11-070d75bb | -1.05 | 21 | +0.91 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S11-070d75bb | 0.09 | 9 | +0.80 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S11-070d75bb | 1.45 | 23 | +2.34 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S11-070d75bb | 2.4 | 37 | +6.09 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S11-c67d809f | 3.61 | 19 | -1.01 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S11-c67d809f | 3.12 | 3 | -0.60 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AVAX | L | 2023-09-10 23:00 | 2023-09-11 00:00 | 9.457 | 8.85263 | – | 2023-09-11 16:00 | 9.24 | time | 16 | -0.36 | 0.023 | -0.38 |
| ATOM | S | 2023-10-01 23:00 | 2023-10-02 00:00 | 7.563 | 7.96142 | – | 2023-10-02 16:00 | 7.321 | time | 16 | +0.61 | 0.030 | +0.58 |
| SOL | S | 2023-10-01 23:00 | 2023-10-02 00:00 | 23.873 | 25.2693 | – | 2023-10-02 16:00 | 24.065 | time | 16 | -0.14 | 0.025 | -0.16 |
| SOL | S | 2023-10-22 23:00 | 2023-10-23 00:00 | 29.03 | 31.4312 | – | 2023-10-23 16:00 | 29.57 | time | 16 | -0.22 | 0.018 | -0.24 |
| ETH | S | 2023-12-03 23:00 | 2023-12-04 00:00 | 2193.25 | 2310.88 | – | 2023-12-04 16:00 | 2226.34 | time | 16 | -0.28 | 0.021 | -0.30 |
| MATIC | L | 2024-08-04 23:00 | 2024-08-05 00:00 | 0.4212 | 0.349013 | – | 2024-08-05 06:00 | 0.349013 | stop | 6 | -1.00 | 0.012 | -1.01 |
| ETC | S | 2024-11-17 23:00 | 2024-11-18 00:00 | 25.829 | 30.1415 | – | 2024-11-19 16:00 | 26.161 | time | 40 | -0.08 | 0.007 | -0.08 |
| BTC | L | 2025-02-02 23:00 | 2025-02-03 00:00 | 97664.5 | 87448.2 | – | 2025-02-04 16:00 | 99020.5 | time | 40 | +0.13 | 0.015 | +0.12 |
| BNB | L | 2025-02-02 23:00 | 2025-02-03 00:00 | 617.69 | 555.747 | – | 2025-02-03 01:00 | 555.747 | stop | 1 | -1.00 | 0.018 | -1.02 |
| BTC | L | 2025-03-09 23:00 | 2025-03-10 00:00 | 80690.7 | 68725.4 | – | 2025-03-11 16:00 | 81349.9 | time | 40 | +0.06 | 0.010 | +0.04 |
| BCH | L | 2025-05-04 23:00 | 2025-05-05 00:00 | 355.64 | 301.279 | – | 2025-05-06 16:00 | 353.29 | time | 40 | -0.04 | -0.003 | -0.04 |
| DOGE | S | 2025-05-11 23:00 | 2025-05-12 00:00 | 0.23173 | 0.267041 | – | 2025-05-13 16:00 | 0.23639 | time | 40 | -0.13 | 0.009 | -0.14 |
| LTC | S | 2025-07-20 23:00 | 2025-07-21 00:00 | 116.63 | 130.861 | – | 2025-07-22 16:00 | 116.1 | time | 40 | +0.04 | 0.010 | +0.03 |
| BCH | S | 2025-07-27 23:00 | 2025-07-28 00:00 | 589.95 | 660.308 | – | 2025-07-29 16:00 | 566.82 | time | 40 | +0.33 | 0.010 | +0.32 |
| DOGE | L | 2026-02-01 23:00 | 2026-02-02 00:00 | 0.10421 | 0.0842257 | – | 2026-02-03 16:00 | 0.10639 | time | 40 | +0.11 | 0.008 | +0.10 |
| ETC | S | 2026-04-05 23:00 | 2026-04-06 00:00 | 8.727 | 9.83954 | – | 2026-04-07 16:00 | 8.367 | time | 40 | +0.32 | 0.012 | +0.31 |
| SOL | L | 2026-05-17 23:00 | 2026-05-18 00:00 | 85.18 | 76.0754 | – | 2026-05-19 16:00 | 84.79 | time | 40 | -0.04 | 0.013 | -0.06 |
| LTC | S | 2026-06-14 23:00 | 2026-06-15 00:00 | 45.36 | 50.4183 | – | 2026-06-16 16:00 | 44.96 | time | 40 | +0.08 | 0.013 | +0.07 |
| DOT | S | 2026-09-06 23:00 | 2026-09-07 00:00 | 0.9783 | 1.05107 | – | 2026-09-07 13:00 | 1.05107 | stop | 13 | -1.00 | 0.031 | -1.03 |
| BNB | S | 2026-10-04 23:00 | 2026-10-05 00:00 | 795.85 | 831.041 | – | 2026-10-06 16:00 | 783.17 | time | 40 | +0.36 | 0.026 | +0.33 |
