# BT-20261202-S07-1 — S07 4-hour squeeze breakout

Run 2026-12-02 07:40 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S07 4-hour squeeze breakout: S03 showed about +0.09R a trade before costs on hourly bars, but costs took 0.15R
Who pays: Range sellers and short-volatility positions stopped out when a multi-day range breaks.
Gates passed: 3/7  OOS trades: 562
After costs: +3.1R total, 21.5% worst-5% drawdown, +0.005R avg
KILL IT IF: Net of costs it does no better than random entries with the same exits, or costs still eat more than half of the gross edge.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean +0.005R at 1x costs, -0.079R at 2.0x (avg cost 0.079R/trade: fees 0.036, slippage 0.039, funding +0.004; venue hyperliquid) |
| 3. Out of sample | yes | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS +3.1R over 562 trades; 7/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive 36% of 14 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.002R over 507 trades; phases {"bull": 0.119, "bear": -0.111, "chop": -0.027}; years {"2023": -0.339, "2024": 0.148, "2025": 0.187, "2026": -0.234}; by coin {"ADA": -0.004, "ATOM": -0.013, "AVAX": -0.183, "BCH": -0.067, "BNB": -0.131, "BTC": -0.158, "DOGE": 0.278, "DOT": 0.478, "ETC": -0.253, "ETH": -0.241, "LINK": 0.157, "LTC": -0.242, "SOL": 0.221, "XRP": 0.21} |
| 5. Luck check | NO | worst-5% shuffled drawdown 21.5% of account on the 204 trades the account would take (limit 15%); deflated Sharpe probability 0.070 after 60 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean +0.005R vs random-entry 90th pct +0.057R; annual Sharpe 0.03 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 562 out-of-sample trades (need 100); 507 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S07-a6e83cbd | 0.33 | 42 | -18.80 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S07-d4cedb9e | 0.94 | 15 | -0.51 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S07-8eb24d03 | 0.22 | 22 | +20.62 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S07-8eb24d03 | 1.06 | 39 | -6.04 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S07-d4cedb9e | 0.67 | 31 | +6.33 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S07-a62bf8dd | 2.12 | 55 | +0.90 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S07-a62bf8dd | 1.75 | 40 | +26.75 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S07-857ca10f | 2.76 | 80 | +5.09 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S07-857ca10f | 2.58 | 57 | +9.24 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S07-857ca10f | 1.99 | 23 | -3.63 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S07-857ca10f | 2.22 | 42 | -2.76 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S07-857ca10f | 0.38 | 86 | -33.70 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S07-8eb24d03 | -0.05 | 21 | +6.62 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S07-8eb24d03 | 0.24 | 9 | -7.05 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ADA | L | 2023-10-16 07:00 | 2023-10-16 08:00 | 0.2518 | 0.247086 | 0.261229 | 2023-10-17 13:00 | 0.247086 | stop | 29 | -1.00 | 0.116 | -1.12 |
| LTC | L | 2024-04-24 07:00 | 2024-04-24 08:00 | 86.86 | 83.4446 | 97.0661 | 2024-04-24 21:00 | 83.4446 | stop | 13 | -1.00 | 0.060 | -1.06 |
| SOL | S | 2024-06-02 19:00 | 2024-06-02 20:00 | 163.2 | 168.716 | 146.651 | 2024-06-04 16:00 | 168.716 | stop | 44 | -1.00 | 0.035 | -1.04 |
| SOL | S | 2024-10-17 19:00 | 2024-10-17 20:00 | 149.34 | 154.515 | 133.776 | 2024-10-18 14:00 | 154.515 | stop | 18 | -1.00 | 0.054 | -1.05 |
| ATOM | S | 2024-10-17 19:00 | 2024-10-17 20:00 | 4.268 | 4.40354 | 3.86139 | 2024-10-19 02:00 | 4.40354 | stop | 30 | -1.00 | 0.068 | -1.07 |
| DOGE | S | 2025-01-13 11:00 | 2025-01-13 12:00 | 0.31517 | 0.327103 | 0.27945 | 2025-01-13 15:00 | 0.327103 | stop | 3 | -1.00 | 0.062 | -1.06 |
| SOL | S | 2025-02-12 15:00 | 2025-02-12 16:00 | 191.91 | 199.247 | 169.899 | 2025-02-14 09:00 | 199.247 | stop | 41 | -1.00 | 0.054 | -1.05 |
| XRP | L | 2025-04-27 19:00 | 2025-04-27 20:00 | 2.2834 | 2.22487 | 2.40076 | 2025-04-28 01:00 | 2.22487 | stop | 5 | -1.00 | 0.079 | -1.08 |
| ATOM | L | 2025-06-09 19:00 | 2025-06-09 20:00 | 4.373 | 4.29654 | 4.52893 | 2025-06-10 11:00 | 4.52893 | target | 15 | +2.04 | 0.069 | +1.97 |
| ADA | L | 2025-09-08 11:00 | 2025-09-08 12:00 | 0.8525 | 0.836179 | 0.884843 | 2025-09-09 07:00 | 0.884843 | target | 19 | +1.98 | 0.063 | +1.92 |
| BTC | S | 2025-09-22 07:00 | 2025-09-22 08:00 | 112454 | 113411 | 110542 | 2025-09-22 14:00 | 113411 | stop | 6 | -1.00 | 0.189 | -1.19 |
| AVAX | L | 2026-01-13 15:00 | 2026-01-13 16:00 | 14.364 | 13.8739 | 15.3441 | 2026-01-15 15:00 | 13.8739 | stop | 47 | -1.00 | 0.079 | -1.08 |
| LINK | S | 2026-01-25 19:00 | 2026-01-25 20:00 | 11.428 | 11.6735 | 10.9371 | 2026-01-26 01:00 | 11.6735 | stop | 5 | -1.00 | 0.108 | -1.11 |
| ETH | L | 2026-04-05 23:00 | 2026-04-06 00:00 | 2109.36 | 2075.29 | 2177.46 | 2026-04-07 12:00 | 2075.29 | stop | 36 | -1.00 | 0.099 | -1.10 |
| AVAX | L | 2026-04-22 03:00 | 2026-04-22 04:00 | 9.557 | 9.2735 | 10.124 | 2026-04-23 00:00 | 9.2735 | stop | 20 | -1.00 | 0.082 | -1.08 |
| LTC | L | 2026-04-24 15:00 | 2026-04-24 16:00 | 56.55 | 55.6332 | 58.4136 | 2026-04-27 05:00 | 55.6332 | stop | 61 | -1.00 | 0.144 | -1.14 |
| ETH | S | 2026-05-07 15:00 | 2026-05-07 16:00 | 2293.47 | 2345.9 | 2188.58 | 2026-05-10 15:00 | 2345.9 | stop | 71 | -1.00 | 0.057 | -1.06 |
| ETH | S | 2026-05-22 19:00 | 2026-05-22 20:00 | 2064.6 | 2108.57 | 1976.67 | 2026-05-23 20:00 | 2108.57 | stop | 24 | -1.00 | 0.068 | -1.07 |
| BCH | L | 2026-07-21 03:00 | 2026-07-21 04:00 | 223.42 | 215.381 | 247.496 | 2026-07-23 07:00 | 215.381 | stop | 51 | -1.00 | 0.069 | -1.07 |
| AVAX | L | 2026-08-19 15:00 | 2026-08-19 16:00 | 6.558 | 6.30068 | 7.32996 | 2026-08-21 00:00 | 7.32996 | target | 32 | +3.00 | 0.037 | +2.96 |
