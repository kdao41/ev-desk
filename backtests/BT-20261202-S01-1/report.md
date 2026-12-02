# BT-20261202-S01-1 — S01 Crowded-funding fade

Run 2026-12-02 06:49 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S01 Crowded-funding fade: When perp funding is far above its 30-day norm while price sits at a 24h extreme, late leveraged traders are paying to hold a crowded…
Who pays: Late leveraged longs (or shorts) paying extreme funding who get squeezed out on reversal.
Gates passed: 3/7  OOS trades: 492
After costs: +2.7R total, 36.1% worst-5% drawdown, +0.005R avg
KILL IT IF: Win rate after extreme funding is no better than the random-entry base rate with the same exits.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean +0.005R at 1x costs, -0.049R at 2.0x (avg cost 0.042R/trade: fees 0.026, slippage 0.027, funding -0.010; venue hyperliquid) |
| 3. Out of sample | yes | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS +2.7R over 492 trades; 7/14 test windows positive |
| 4. Robustness | NO | neighbours positive 67% (3 tested); coins positive 50% of 14 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.038R over 432 trades; phases {"bull": -0.003, "bear": -0.53, "chop": 0.031}; years {"2023": -0.165, "2024": 0.203, "2025": -0.041, "2026": -0.105}; by coin {"ADA": 0.116, "ATOM": -0.077, "AVAX": 0.107, "BCH": -0.064, "BNB": -0.302, "BTC": -0.134, "DOGE": 0.268, "DOT": 0.272, "ETC": -0.253, "ETH": -0.047, "LINK": 0.199, "LTC": 0.168, "SOL": 0.309, "XRP": -0.231} |
| 5. Luck check | NO | worst-5% shuffled drawdown 36.1% of account on the traded coins (limit 15%); deflated Sharpe probability 0.015 after 44 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean +0.005R vs random-entry 90th pct -0.067R; annual Sharpe 0.04 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 492 out-of-sample trades (need 100); 432 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S01-a2b44836 | 2.13 | 35 | -17.81 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S01-305eb199 | 0.75 | 30 | +7.09 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S01-a2b44836 | 1.57 | 90 | +15.90 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S01-305eb199 | 2.81 | 33 | +15.51 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S01-305eb199 | 2.3 | 12 | -3.64 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S01-2c90e456 | 3.01 | 29 | +5.50 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S01-305eb199 | 3.06 | 37 | -6.89 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S01-305eb199 | 1.15 | 23 | -7.84 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S01-39614504 | -0.32 | 29 | +9.33 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S01-2e350c93 | 0.8 | 32 | +0.39 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S01-39614504 | 0.53 | 34 | -14.66 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S01-2e350c93 | 0.21 | 84 | -7.58 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S01-39614504 | 0.62 | 22 | +9.71 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S01-305eb199 | 0.91 | 2 | -2.31 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DOGE | L | 2023-09-10 00:00 | 2023-09-10 01:00 | 0.0631854 | 0.0626389 | 0.064005 | 2023-09-10 04:00 | 0.0626389 | stop | 3 | -1.00 | 0.184 | -1.18 |
| BCH | L | 2024-01-08 00:00 | 2024-01-08 02:00 | 227.702 | 220.719 | 238.176 | 2024-01-08 03:00 | 220.719 | stop | 1 | -1.00 | 0.051 | -1.05 |
| MATIC | S | 2024-02-18 09:00 | 2024-02-18 11:00 | 0.949493 | 0.973419 | 0.913603 | 2024-02-18 17:00 | 0.973419 | stop | 6 | -1.00 | 0.052 | -1.05 |
| ADA | S | 2024-02-26 16:00 | 2024-02-26 17:00 | 0.612101 | 0.630107 | 0.585091 | 2024-02-27 02:00 | 0.630107 | stop | 9 | -1.00 | 0.035 | -1.03 |
| DOGE | S | 2024-06-03 08:00 | 2024-06-03 10:00 | 0.162239 | 0.164276 | 0.158167 | 2024-06-03 22:00 | 0.158167 | target | 12 | +2.00 | 0.016 | +1.98 |
| SOL | S | 2024-06-05 15:00 | 2024-06-05 16:00 | 175.291 | 177.53 | 170.814 | 2024-06-06 19:00 | 170.814 | target | 27 | +2.00 | -0.021 | +2.02 |
| LTC | S | 2024-06-06 10:00 | 2024-06-06 11:00 | 85.6369 | 86.2183 | 84.4741 | 2024-06-06 20:00 | 84.4741 | target | 9 | +2.00 | 0.023 | +1.98 |
| LINK | L | 2024-06-18 01:00 | 2024-06-18 02:00 | 13.3694 | 12.9221 | 14.2641 | 2024-06-19 02:00 | 14.2641 | target | 24 | +2.00 | 0.006 | +1.99 |
| DOGE | L | 2024-08-28 00:00 | 2024-08-28 01:00 | 0.0980445 | 0.0958514 | 0.102431 | 2024-08-29 15:00 | 0.102431 | target | 38 | +2.00 | 0.011 | +1.99 |
| XRP | S | 2024-11-10 10:00 | 2024-11-10 12:00 | 0.588461 | 0.604074 | 0.565042 | 2024-11-10 12:00 | 0.604074 | stop | 0 | -1.00 | 0.052 | -1.05 |
| DOT | L | 2025-01-08 16:00 | 2025-01-08 17:00 | 6.66304 | 6.45927 | 7.07057 | 2025-01-08 17:00 | 6.45927 | stop | 0 | -1.00 | 0.051 | -1.05 |
| BNB | L | 2025-02-24 03:00 | 2025-02-24 04:00 | 643.37 | 637.132 | 655.847 | 2025-02-24 04:00 | 637.132 | stop | 0 | -1.00 | 0.138 | -1.14 |
| BTC | S | 2025-10-01 21:00 | 2025-10-01 22:00 | 117646 | 119069 | 114798 | 2025-10-02 00:00 | 119069 | stop | 2 | -1.00 | 0.085 | -1.09 |
| LINK | L | 2025-10-06 00:00 | 2025-10-06 01:00 | 21.5192 | 20.901 | 22.7555 | 2025-10-06 14:00 | 22.7555 | target | 13 | +2.00 | 0.012 | +1.99 |
| AVAX | L | 2025-10-12 00:00 | 2025-10-12 02:00 | 20.7052 | 18.8368 | 24.4419 | 2025-10-14 02:00 | 23.348 | time | 48 | +1.41 | -0.012 | +1.43 |
| ATOM | L | 2026-01-15 01:00 | 2026-01-15 02:00 | 2.56958 | 2.49536 | 2.71802 | 2026-01-15 14:00 | 2.49536 | stop | 12 | -1.00 | 0.050 | -1.05 |
| SOL | L | 2026-01-30 01:00 | 2026-01-30 02:00 | 114.751 | 110.762 | 122.73 | 2026-01-31 14:00 | 110.762 | stop | 36 | -1.00 | 0.028 | -1.03 |
| BCH | L | 2026-05-24 20:00 | 2026-05-24 21:00 | 347.376 | 340.839 | 360.45 | 2026-05-24 21:00 | 340.839 | stop | 0 | -1.00 | 0.084 | -1.08 |
| ETC | L | 2026-06-05 13:00 | 2026-06-05 14:00 | 6.76853 | 6.40384 | 7.49791 | 2026-06-07 14:00 | 7.011 | time | 48 | +0.66 | 0.016 | +0.65 |
| BNB | S | 2026-08-21 07:00 | 2026-08-21 08:00 | 671.834 | 685.977 | 643.549 | 2026-08-21 08:00 | 685.977 | stop | 0 | -1.00 | 0.065 | -1.07 |
