# BT-20261204-S06-1 — S06 Open-interest divergence

Run 2026-12-04 03:07 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S06 Open-interest divergence: A big 24h move while open interest falls is positions closing, not new conviction; once the forced closing ends, price tends to give back…
Who pays: Shorts forced to cover in a squeeze (or longs liquidated in a dump) at bad prices.
Gates passed: 2/7  OOS trades: 376
After costs: -4.6R total, 32.1% worst-5% drawdown, -0.012R avg
KILL IT IF: Reversal rates are the same whether OI fell or rose during the move.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.012R at 1x costs, -0.068R at 2.0x (avg cost 0.053R/trade: fees 0.027, slippage 0.025, funding +0.001; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -4.6R over 376 trades; 8/14 test windows positive |
| 4. Robustness | NO | neighbours positive 0% (3 tested); coins positive 67% of 6 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.003R over 319 trades; phases {"bull": 0.137, "bear": 0.041, "chop": -0.101}; years {"2023": -0.155, "2024": 0.055, "2025": 0.132, "2026": -0.114}; by coin {"BNB": -0.099, "BTC": 0.001, "DOGE": -0.059, "ETH": 0.082, "SOL": 0.012, "XRP": 0.013} |
| 5. Luck check | NO | worst-5% shuffled drawdown 32.1% of account on the 180 trades the account would take (limit 15%); deflated Sharpe probability 0.053 after 76 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.012R vs random-entry 90th pct -0.036R; annual Sharpe -0.08 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 376 out-of-sample trades (need 100); 319 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S06-5bf30667 | 0.06 | 57 | -12.48 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S06-2958b08e | 0.02 | 47 | -3.67 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S06-2958b08e | 0.14 | 40 | +4.67 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S06-bb031048 | 0.18 | 23 | +0.27 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S06-37c136ce | 0.65 | 52 | -7.15 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S06-bb031048 | 1.01 | 36 | +10.56 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S06-bb031048 | 1.73 | 17 | +10.60 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S06-bb031048 | 2.01 | 13 | -6.05 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S06-2958b08e | 1.67 | 25 | +0.26 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S06-2958b08e | 1.6 | 14 | +4.32 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S06-2958b08e | 1.58 | 17 | +0.96 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S06-2958b08e | 0.22 | 18 | -5.68 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S06-2958b08e | -0.01 | 13 | -2.01 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S06-2958b08e | -0.27 | 4 | +0.79 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SOL | S | 2023-07-13 18:00 | 2023-07-13 19:00 | 25.492 | 26.916 | 23.356 | 2023-07-14 00:00 | 26.916 | stop | 5 | -1.00 | 0.034 | -1.03 |
| BTC | L | 2023-10-03 13:00 | 2023-10-03 14:00 | 27533.4 | 27186.8 | 28053.3 | 2023-10-03 20:00 | 27186.8 | stop | 6 | -1.00 | 0.128 | -1.13 |
| XRP | L | 2023-11-09 18:00 | 2023-11-09 19:00 | 0.6526 | 0.619165 | 0.702752 | 2023-11-11 19:00 | 0.6749 | time | 48 | +0.67 | 0.055 | +0.61 |
| DOGE | L | 2023-11-19 01:00 | 2023-11-19 02:00 | 0.07823 | 0.0749471 | 0.0831543 | 2023-11-21 02:00 | 0.07696 | time | 48 | -0.39 | 0.058 | -0.44 |
| SOL | L | 2023-12-26 17:00 | 2023-12-26 18:00 | 106.643 | 99.3661 | 117.528 | 2023-12-28 13:00 | 99.3661 | stop | 43 | -1.00 | 0.066 | -1.07 |
| BNB | S | 2024-02-29 00:00 | 2024-02-29 01:00 | 416.1 | 428.163 | 398.031 | 2024-02-29 22:00 | 398.031 | target | 21 | +1.50 | -0.011 | +1.51 |
| XRP | L | 2024-03-05 19:00 | 2024-03-05 20:00 | 0.568 | 0.528739 | 0.626141 | 2024-03-07 03:00 | 0.626141 | target | 31 | +1.48 | 0.030 | +1.45 |
| ETH | L | 2024-03-05 20:00 | 2024-03-05 21:00 | 3388.7 | 3204.69 | 3664.74 | 2024-03-06 05:00 | 3664.74 | target | 8 | +1.50 | 0.019 | +1.48 |
| DOGE | L | 2024-06-07 19:00 | 2024-06-07 20:00 | 0.14825 | 0.142476 | 0.159768 | 2024-06-09 20:00 | 0.14703 | time | 48 | -0.21 | 0.059 | -0.27 |
| SOL | S | 2024-08-06 03:00 | 2024-08-06 04:00 | 138.533 | 149.127 | 117.348 | 2024-08-06 22:00 | 149.127 | stop | 18 | -1.00 | 0.027 | -1.03 |
| XRP | L | 2024-09-16 01:00 | 2024-09-16 02:00 | 0.5623 | 0.552656 | 0.581888 | 2024-09-16 19:00 | 0.581888 | target | 17 | +2.03 | 0.058 | +1.97 |
| DOGE | L | 2024-09-30 22:00 | 2024-09-30 23:00 | 0.11586 | 0.112744 | 0.122061 | 2024-10-01 14:00 | 0.112744 | stop | 15 | -1.00 | 0.086 | -1.09 |
| DOGE | S | 2024-11-10 10:00 | 2024-11-10 11:00 | 0.23988 | 0.250316 | 0.219039 | 2024-11-10 16:00 | 0.250316 | stop | 5 | -1.00 | 0.045 | -1.05 |
| BNB | L | 2024-11-15 07:00 | 2024-11-15 08:00 | 615.67 | 597.307 | 652.365 | 2024-11-17 08:00 | 643.06 | time | 48 | +1.49 | 0.064 | +1.43 |
| SOL | S | 2026-02-07 00:00 | 2026-02-07 01:00 | 86.51 | 91.0567 | 79.69 | 2026-02-09 01:00 | 86.35 | time | 48 | +0.04 | 0.059 | -0.02 |
| DOGE | L | 2026-05-07 02:00 | 2026-05-07 03:00 | 0.11055 | 0.108295 | 0.113957 | 2026-05-07 13:00 | 0.108295 | stop | 10 | -1.00 | 0.108 | -1.11 |
| DOGE | L | 2026-05-07 15:00 | 2026-05-07 16:00 | 0.10793 | 0.105408 | 0.111712 | 2026-05-09 16:00 | 0.10882 | time | 48 | +0.35 | 0.078 | +0.28 |
| BNB | L | 2026-05-16 10:00 | 2026-05-16 11:00 | 654.42 | 645.069 | 668.446 | 2026-05-17 23:00 | 645.069 | stop | 36 | -1.00 | 0.138 | -1.14 |
| XRP | S | 2026-08-20 20:00 | 2026-08-20 21:00 | 1.2435 | 1.30017 | 1.1585 | 2026-08-21 01:00 | 1.30017 | stop | 4 | -1.00 | 0.042 | -1.04 |
| DOGE | L | 2026-09-10 12:00 | 2026-09-10 13:00 | 0.08372 | 0.0816814 | 0.0867528 | 2026-09-11 13:00 | 0.0867528 | target | 24 | +1.49 | 0.043 | +1.44 |
