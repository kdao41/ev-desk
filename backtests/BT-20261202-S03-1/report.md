# BT-20261202-S03-1 — S03 Volatility squeeze breakout

Run 2026-12-02 06:51 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S03 Volatility squeeze breakout: Long low-volatility ranges collect short-volatility positions and tight stops just outside the range; a break triggers those stops and…
Who pays: Range sellers and short-volatility positions stopped out when the range breaks.
Gates passed: 2/7  OOS trades: 2217
After costs: -144.0R total, 216.2% worst-5% drawdown, -0.065R avg
KILL IT IF: Squeeze breakouts fail back into the range as often as non-squeeze breakouts.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.065R at 1x costs, -0.222R at 2.0x (avg cost 0.152R/trade: fees 0.070, slippage 0.079, funding +0.003; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -144.0R over 2217 trades; 6/14 test windows positive |
| 4. Robustness | NO | neighbours positive 0% (3 tested); coins positive 40% of 15 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) -0.072R over 2000 trades; phases {"bull": -0.059, "bear": -0.243, "chop": -0.051}; years {"2023": -0.152, "2024": 0.028, "2025": -0.066, "2026": -0.124}; by coin {"ADA": -0.207, "ATOM": -0.076, "AVAX": 0.003, "BCH": -0.37, "BNB": 0.006, "BTC": 0.08, "DOGE": -0.069, "DOT": -0.275, "ETC": 0.051, "ETH": -0.081, "LINK": 0.102, "LTC": -0.123, "MATIC": -0.0, "SOL": 0.083, "XRP": -0.056} |
| 5. Luck check | NO | worst-5% shuffled drawdown 216.2% of account on the traded coins (limit 15%); deflated Sharpe probability 0.000 after 44 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.065R vs random-entry 90th pct -0.033R; annual Sharpe -0.59 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 2217 out-of-sample trades (need 100); 2000 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S03-a1514da5 | -0.25 | 199 | -59.41 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S03-a1514da5 | -0.89 | 91 | +15.18 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S03-a1514da5 | -1.88 | 191 | -14.56 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S03-a1514da5 | -2.27 | 222 | +45.17 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S03-a1514da5 | -0.29 | 190 | +17.87 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S03-bbd494c8 | 1.4 | 119 | -28.33 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S03-bbd494c8 | 0.57 | 99 | +64.96 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S03-bbd494c8 | 2.45 | 177 | -58.07 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S03-c3a9ca86 | 0.58 | 162 | -44.35 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S03-de8cfb88 | -0.44 | 68 | +3.99 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S03-de8cfb88 | 0.48 | 182 | +37.10 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S03-de8cfb88 | -0.65 | 299 | -62.22 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S03-de8cfb88 | -0.7 | 167 | -53.05 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S03-bbd494c8 | 0.44 | 51 | -8.30 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETH | L | 2023-07-25 13:00 | 2023-07-25 14:00 | 1864 | 1850.16 | 1905.53 | 2023-07-26 09:00 | 1850.16 | stop | 19 | -1.00 | 0.246 | -1.25 |
| DOT | S | 2023-08-09 17:00 | 2023-08-09 18:00 | 5.012 | 5.06974 | 4.83877 | 2023-08-12 18:00 | 5.027 | time | 72 | -0.26 | 0.096 | -0.36 |
| BCH | L | 2024-02-05 10:00 | 2024-02-05 11:00 | 237.43 | 234.973 | 244.801 | 2024-02-05 15:00 | 234.973 | stop | 4 | -1.00 | 0.221 | -1.22 |
| DOT | S | 2024-07-21 18:00 | 2024-07-21 19:00 | 6.196 | 6.32083 | 5.82151 | 2024-07-21 20:00 | 6.32083 | stop | 1 | -1.00 | 0.116 | -1.12 |
| BNB | S | 2024-09-06 15:00 | 2024-09-06 16:00 | 492.42 | 502.841 | 461.238 | 2024-09-08 07:00 | 502.841 | stop | 39 | -1.00 | 0.093 | -1.09 |
| SOL | L | 2024-10-06 12:00 | 2024-10-06 13:00 | 144.456 | 142.565 | 150.129 | 2024-10-07 01:00 | 150.129 | target | 12 | +3.00 | 0.075 | +2.93 |
| XRP | L | 2025-02-11 04:00 | 2025-02-11 05:00 | 2.4766 | 2.41521 | 2.66116 | 2025-02-11 18:00 | 2.41521 | stop | 13 | -1.00 | 0.084 | -1.08 |
| LINK | S | 2025-04-29 20:00 | 2025-04-29 21:00 | 14.758 | 15.089 | 13.7649 | 2025-05-02 21:00 | 14.614 | time | 72 | +0.44 | 0.066 | +0.37 |
| SOL | S | 2025-06-14 16:00 | 2025-06-14 17:00 | 143.32 | 145.984 | 135.328 | 2025-06-15 02:00 | 145.984 | stop | 9 | -1.00 | 0.108 | -1.11 |
| DOGE | S | 2025-06-20 04:00 | 2025-06-20 05:00 | 0.16741 | 0.170209 | 0.159054 | 2025-06-20 07:00 | 0.170209 | stop | 2 | -1.00 | 0.139 | -1.14 |
| ETC | L | 2025-06-28 22:00 | 2025-06-28 23:00 | 16.287 | 16.1097 | 16.815 | 2025-06-29 22:00 | 16.815 | target | 23 | +2.98 | 0.100 | +2.88 |
| DOT | L | 2025-08-04 00:00 | 2025-08-04 01:00 | 3.658 | 3.6084 | 3.80679 | 2025-08-04 02:00 | 3.6084 | stop | 1 | -1.00 | 0.168 | -1.17 |
| AVAX | L | 2025-08-30 15:00 | 2025-08-30 16:00 | 23.914 | 23.5334 | 25.0599 | 2025-08-31 23:00 | 23.5334 | stop | 31 | -1.00 | 0.161 | -1.16 |
| XRP | L | 2025-09-17 22:00 | 2025-09-17 23:00 | 3.086 | 3.04216 | 3.21793 | 2025-09-19 04:00 | 3.04216 | stop | 29 | -1.00 | 0.164 | -1.16 |
| XRP | S | 2026-01-16 15:00 | 2026-01-16 16:00 | 2.031 | 2.05347 | 1.96359 | 2026-01-16 19:00 | 2.05347 | stop | 3 | -1.00 | 0.177 | -1.18 |
| SOL | S | 2026-01-25 19:00 | 2026-01-25 20:00 | 117.87 | 119.671 | 112.426 | 2026-01-26 00:00 | 119.671 | stop | 4 | -1.00 | 0.142 | -1.14 |
| AVAX | L | 2026-04-05 23:00 | 2026-04-06 00:00 | 9.065 | 8.95815 | 9.38556 | 2026-04-06 01:00 | 9.38556 | target | 1 | +3.00 | 0.085 | +2.91 |
| BCH | S | 2026-05-02 10:00 | 2026-05-02 11:00 | 447.94 | 450.701 | 439.697 | 2026-05-04 10:00 | 439.697 | target | 47 | +2.99 | 0.128 | +2.86 |
| ETH | S | 2026-05-27 21:00 | 2026-05-27 22:00 | 2020.09 | 2045.43 | 1944.07 | 2026-05-29 15:00 | 2045.43 | stop | 41 | -1.00 | 0.110 | -1.11 |
| AVAX | L | 2026-08-19 15:00 | 2026-08-19 16:00 | 6.558 | 6.45969 | 6.85294 | 2026-08-19 21:00 | 6.85294 | target | 5 | +3.00 | 0.067 | +2.93 |
