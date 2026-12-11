# BT-20261211-S12-1 — S12 Open-interest build in a flat range

Run 2026-12-11 03:07 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S12 Open-interest build in a flat range: Codes idea 11 now that daily open-interest history exists (BTC, ETH, SOL, XRP, DOGE, BNB from 2021-12)
Who pays: The crowded side that funding reveals: longs paying a premium to build positions in a flat market (or shorts paying to press one), whose stops and liquidations are clustered just outside the range and fill against them when it breaks.
Gates passed: 2/7  OOS trades: 150
After costs: -0.4R total, 13.6% worst-5% drawdown, -0.003R avg
KILL IT IF: Net of doubled costs it does no better than random entries with the same exits, or the move after a build goes with the paying side as often as against it, or the result comes from one coin or one year.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.003R at 1x costs, -0.028R at 2.0x (avg cost 0.014R/trade: fees 0.009, slippage 0.007, funding -0.002; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -0.4R over 150 trades; 5/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive 40% of 5 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.015R over 129 trades; phases {"bull": -0.219, "bear": -0.022, "chop": 0.109}; years {"2023": 0.018, "2024": -0.011, "2025": -0.093, "2026": 0.185}; by coin {"BNB": -0.11, "BTC": -0.062, "DOGE": -0.002, "SOL": 0.083, "XRP": 0.076} |
| 5. Luck check | NO | worst-5% shuffled drawdown 13.6% of account on the 56 trades the account would take (limit 15%); deflated Sharpe probability 0.104 after 108 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.003R vs random-entry 90th pct +0.021R; annual Sharpe -0.02 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 150 out-of-sample trades (need 50); 129 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S12-834fa73a | 2.01 | 8 | -1.06 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S12-834fa73a | 1.66 | 3 | +1.26 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S12-834fa73a | 1.29 | 4 | +1.98 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S12-6149b7d1 | 1.11 | 21 | +2.19 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S12-6149b7d1 | 1.53 | 16 | -3.55 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S12-6149b7d1 | 1.23 | 11 | -1.18 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S12-681120f0 | 1.14 | 17 | -4.26 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S12-681120f0 | 0.1 | 21 | -1.98 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S12-834fa73a | -0.25 | 6 | +6.43 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S12-834fa73a | 1.21 | 14 | -5.59 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S12-834fa73a | 0.69 | 11 | -1.85 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S12-834fa73a | 0.72 | 9 | -1.07 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S12-834fa73a | -0.29 | 5 | +10.21 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S12-681120f0 | 0.82 | 4 | -1.92 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETH | L | 2023-09-13 23:00 | 2023-09-14 00:00 | 1606.69 | 1503.78 | – | 2023-09-28 00:00 | 1602.69 | time | 336 | -0.04 | 0.038 | -0.08 |
| ETH | S | 2024-03-27 23:00 | 2024-03-28 00:00 | 3504.99 | 3973.27 | – | 2024-04-11 00:00 | 3536.13 | time | 336 | -0.07 | -0.057 | -0.01 |
| BNB | S | 2024-04-01 23:00 | 2024-04-02 00:00 | 576.41 | 644.083 | – | 2024-04-16 00:00 | 546.72 | time | 336 | +0.44 | 0.073 | +0.37 |
| BNB | L | 2024-06-01 23:00 | 2024-06-02 00:00 | 602.4 | 564.935 | – | 2024-06-16 00:00 | 605.2 | time | 336 | +0.07 | 0.066 | +0.01 |
| SOL | S | 2024-06-05 23:00 | 2024-06-06 00:00 | 173.667 | 191.723 | – | 2024-06-20 00:00 | 135.199 | time | 336 | +2.13 | -0.022 | +2.15 |
| DOGE | L | 2024-06-28 23:00 | 2024-06-29 00:00 | 0.12301 | 0.106188 | – | 2024-07-04 13:00 | 0.106188 | stop | 133 | -1.00 | 0.023 | -1.02 |
| SOL | L | 2024-08-27 23:00 | 2024-08-28 00:00 | 146.733 | 127.406 | – | 2024-09-02 04:00 | 127.406 | stop | 124 | -1.00 | 0.011 | -1.01 |
| DOGE | L | 2024-09-07 23:00 | 2024-09-08 00:00 | 0.09534 | 0.0824839 | – | 2024-09-22 00:00 | 0.10937 | time | 336 | +1.09 | 0.029 | +1.06 |
| ETH | L | 2024-09-30 23:00 | 2024-10-01 00:00 | 2601.49 | 2382.04 | – | 2024-10-02 19:00 | 2382.04 | stop | 43 | -1.00 | 0.023 | -1.02 |
| BNB | S | 2024-11-14 23:00 | 2024-11-15 00:00 | 622.64 | 678.358 | – | 2024-11-23 14:00 | 678.358 | stop | 206 | -1.00 | -0.011 | -0.99 |
| BNB | L | 2025-01-26 23:00 | 2025-01-27 00:00 | 666.64 | 617.874 | – | 2025-02-02 18:00 | 617.874 | stop | 162 | -1.00 | 0.025 | -1.02 |
| XRP | L | 2025-03-18 23:00 | 2025-03-19 00:00 | 2.2836 | 1.85972 | – | 2025-03-26 00:00 | 2.4539 | time | 168 | +0.40 | 0.009 | +0.39 |
| BNB | L | 2025-03-23 23:00 | 2025-03-24 00:00 | 623.25 | 562.892 | – | 2025-03-31 00:00 | 596.48 | time | 168 | -0.44 | -0.020 | -0.42 |
| SOL | L | 2025-05-27 23:00 | 2025-05-28 00:00 | 176.64 | 157.657 | – | 2025-05-30 16:00 | 157.657 | stop | 64 | -1.00 | 0.015 | -1.01 |
| XRP | L | 2025-06-08 23:00 | 2025-06-09 00:00 | 2.2658 | 2.05607 | – | 2025-06-16 00:00 | 2.1653 | time | 168 | -0.48 | 0.023 | -0.50 |
| BTC | L | 2025-06-30 23:00 | 2025-07-01 00:00 | 107087 | 101706 | – | 2025-07-08 00:00 | 108240 | time | 168 | +0.21 | 0.039 | +0.18 |
| ETH | L | 2025-07-06 23:00 | 2025-07-07 00:00 | 2569.14 | 2314.76 | – | 2025-07-21 00:00 | 3746.13 | time | 336 | +4.63 | 0.058 | +4.57 |
| DOGE | L | 2025-12-30 23:00 | 2025-12-31 00:00 | 0.12326 | 0.109383 | – | 2026-01-14 00:00 | 0.14823 | time | 336 | +1.80 | 0.038 | +1.76 |
| SOL | L | 2026-03-29 23:00 | 2026-03-30 00:00 | 81.34 | 71.479 | – | 2026-04-13 00:00 | 82.1 | time | 336 | +0.08 | 0.007 | +0.07 |
| DOGE | L | 2026-07-02 23:00 | 2026-07-03 00:00 | 0.07415 | 0.0663721 | – | 2026-07-17 00:00 | 0.0727 | time | 336 | -0.19 | 0.041 | -0.23 |
