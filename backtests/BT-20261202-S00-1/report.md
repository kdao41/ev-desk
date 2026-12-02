# BT-20261202-S00-1 — S00 Plain trend-following (yardstick)

Run 2026-12-02 06:48 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S00 Plain trend-following (yardstick): Time-series momentum is the most documented effect in crypto under realistic costs; this is the simplest version, used as the bar every…
Who pays: Slow money and late rebalancers who buy after rises and sell after falls.
Gates passed: 5/7  OOS trades: 1960
After costs: +46.5R total, 31.0% worst-5% drawdown, +0.024R avg
KILL IT IF: Net Sharpe out of sample is no better than buy and hold, or it only works on one coin.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | yes | OOS mean +0.024R at 1x costs, +0.005R at 2.0x (avg cost 0.015R/trade: fees 0.006, slippage 0.005, funding +0.005; venue hyperliquid) |
| 3. Out of sample | yes | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS +46.5R over 1960 trades; 9/14 test windows positive |
| 4. Robustness | yes | neighbours positive 100% (2 tested); coins positive 73% of 15 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.026R over 1771 trades; phases {"bull": 0.105, "bear": 0.014, "chop": -0.017}; years {"2023": 0.059, "2024": 0.04, "2025": -0.017, "2026": 0.019}; by coin {"ADA": 0.023, "ATOM": 0.049, "AVAX": 0.024, "BCH": 0.01, "BNB": -0.007, "BTC": 0.097, "DOGE": 0.013, "DOT": -0.018, "ETC": -0.057, "ETH": 0.066, "LINK": 0.015, "LTC": -0.006, "MATIC": 0.029, "SOL": 0.061, "XRP": 0.063} |
| 5. Luck check | NO | worst-5% shuffled drawdown 31.0% of account on the traded coins (limit 15%); deflated Sharpe probability 0.000 after 44 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean +0.024R vs random-entry 90th pct +0.099R; annual Sharpe 0.55 vs buy & hold 0.41 |
| 7. Sample | yes | 1960 out-of-sample trades (need 50); 1771 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S00-9d0f1702 | -0.31 | 233 | +4.24 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S00-9d0f1702 | 0.07 | 234 | +23.47 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S00-a6013980 | 1.76 | 134 | +21.19 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S00-a6013980 | 3.07 | 132 | +0.35 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S00-a6013980 | 3.11 | 131 | -48.43 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S00-89c2b4bc | 1.84 | 121 | +47.75 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S00-89c2b4bc | 3.1 | 120 | +15.44 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S00-89c2b4bc | 3.5 | 116 | -27.63 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S00-89c2b4bc | 1.86 | 126 | -2.38 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S00-4db5ee1e | 2.09 | 218 | +4.91 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S00-a6013980 | 1.42 | 120 | -7.71 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S00-a6013980 | 0.79 | 117 | +8.66 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S00-89c2b4bc | 1.53 | 129 | +18.95 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S00-89c2b4bc | 2.76 | 29 | -12.27 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ATOM | S | 2023-09-10 23:00 | 2023-09-11 00:00 | 6.656 | 7.47389 | – | 2023-09-16 00:00 | 6.961 | time | 120 | -0.37 | 0.023 | -0.40 |
| LINK | L | 2023-10-21 23:00 | 2023-10-22 00:00 | 8.911 | 7.87035 | – | 2023-10-27 00:00 | 10.87 | time | 120 | +1.88 | 0.030 | +1.85 |
| LINK | S | 2023-12-02 23:00 | 2023-12-03 00:00 | 15.998 | 19.2098 | – | 2023-12-08 00:00 | 15.715 | time | 120 | +0.09 | -0.002 | +0.09 |
| ETH | L | 2024-07-25 23:00 | 2024-07-26 00:00 | 3173.67 | 2730.9 | – | 2024-08-04 17:00 | 2730.9 | stop | 233 | -1.00 | 0.026 | -1.03 |
| ETC | L | 2024-10-19 23:00 | 2024-10-20 00:00 | 19.884 | 17.6108 | – | 2024-10-25 23:00 | 17.6108 | stop | 143 | -1.00 | 0.033 | -1.03 |
| ETH | L | 2024-11-03 23:00 | 2024-11-04 00:00 | 2457.3 | 2131.18 | – | 2024-11-14 00:00 | 3181.99 | time | 240 | +2.22 | 0.056 | +2.17 |
| BNB | L | 2025-01-07 23:00 | 2025-01-08 00:00 | 697.16 | 606.891 | – | 2025-01-18 00:00 | 723.08 | time | 240 | +0.29 | -0.007 | +0.29 |
| XRP | L | 2025-01-23 23:00 | 2025-01-24 00:00 | 3.1186 | 2.37474 | – | 2025-02-03 00:00 | 2.37474 | stop | 240 | -1.00 | 0.015 | -1.01 |
| ATOM | S | 2025-02-03 23:00 | 2025-02-04 00:00 | 4.921 | 6.5792 | – | 2025-02-14 00:00 | 4.987 | time | 240 | -0.04 | 0.016 | -0.06 |
| LTC | S | 2025-03-19 23:00 | 2025-03-20 00:00 | 94.05 | 120.317 | – | 2025-03-30 00:00 | 85.36 | time | 240 | +0.33 | 0.002 | +0.33 |
| BCH | L | 2025-05-30 23:00 | 2025-05-31 00:00 | 398.1 | 329.452 | – | 2025-06-10 00:00 | 426.63 | time | 240 | +0.42 | 0.005 | +0.41 |
| BNB | L | 2025-09-19 23:00 | 2025-09-20 00:00 | 984.48 | 901.32 | – | 2025-09-30 00:00 | 1028.4 | time | 240 | +0.53 | 0.025 | +0.50 |
| LINK | S | 2025-11-09 23:00 | 2025-11-10 00:00 | 15.92 | 20.2816 | – | 2025-11-15 00:00 | 13.998 | time | 120 | +0.44 | 0.005 | +0.44 |
| DOT | S | 2025-11-13 23:00 | 2025-11-14 00:00 | 2.851 | 3.72498 | – | 2025-11-19 00:00 | 2.748 | time | 120 | +0.12 | 0.004 | +0.11 |
| BCH | S | 2026-01-28 23:00 | 2026-01-29 00:00 | 590.87 | 666.342 | – | 2026-02-08 00:00 | 523.83 | time | 240 | +0.89 | 0.011 | +0.88 |
| DOGE | S | 2026-04-06 23:00 | 2026-04-07 00:00 | 0.09053 | 0.103636 | – | 2026-04-17 00:00 | 0.09888 | time | 240 | -0.64 | 0.007 | -0.64 |
| XRP | S | 2026-07-14 23:00 | 2026-07-15 00:00 | 1.1112 | 1.2441 | – | 2026-07-25 00:00 | 1.0931 | time | 240 | +0.14 | 0.009 | +0.13 |
| BCH | L | 2026-08-18 23:00 | 2026-08-19 00:00 | 203.52 | 182.065 | – | 2026-08-29 00:00 | 246.05 | time | 240 | +1.98 | 0.057 | +1.93 |
| DOGE | L | 2026-09-11 23:00 | 2026-09-12 00:00 | 0.08426 | 0.0693474 | – | 2026-09-22 00:00 | 0.09944 | time | 240 | +1.02 | 0.022 | +1.00 |
| LINK | L | 2026-10-05 23:00 | 2026-10-06 00:00 | 13.848 | 11.3823 | – | 2026-10-16 00:00 | 12.484 | time | 240 | -0.55 | 0.014 | -0.57 |
