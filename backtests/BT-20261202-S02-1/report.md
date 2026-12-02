# BT-20261202-S02-1 — S02 Liquidation flush reversal

Run 2026-12-02 06:50 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S02 Liquidation flush reversal: A one-hour candle of 3+ ATR on 3x normal volume that closes near its extreme is usually forced selling (liquidations, stop cascades), which…
Who pays: Liquidated and stopped-out traders who must sell (or buy) at any price.
Gates passed: 2/7  OOS trades: 374
After costs: -177.4R total, 174.4% worst-5% drawdown, -0.474R avg
KILL IT IF: Forward 24h returns after flushes match random entries, or continuation beats reversal.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.474R at 1x costs, -0.719R at 2.0x (avg cost 0.242R/trade: fees 0.116, slippage 0.127, funding -0.002; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -177.4R over 374 trades; 0/14 test windows positive |
| 4. Robustness | NO | neighbours positive 0% (3 tested); coins positive 0% of 11 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) -0.485R over 343 trades; phases {"bull": -0.538, "bear": 0.118, "chop": -0.485}; years {"2023": -0.344, "2024": -0.503, "2025": -0.529, "2026": -0.462}; by coin {"AVAX": -0.705, "BCH": -0.45, "BNB": -0.284, "BTC": -0.482, "DOGE": -0.144, "ETC": -0.373, "ETH": -0.627, "LINK": -0.573, "LTC": -0.29, "SOL": -0.45, "XRP": -0.175} |
| 5. Luck check | NO | worst-5% shuffled drawdown 174.4% of account on the traded coins (limit 15%); deflated Sharpe probability 0.000 after 44 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.474R vs random-entry 90th pct -0.213R; annual Sharpe -2.10 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 374 out-of-sample trades (need 100); 343 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S02-d3233e22 | -4.12 | 24 | -0.47 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S02-d3233e22 | -2.47 | 21 | -15.02 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S02-d3233e22 | -3.23 | 11 | -7.47 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S02-d3233e22 | -4.45 | 25 | -26.25 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S02-acc8a4e5 | -3.49 | 28 | -7.90 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S02-f39e2519 | -3.81 | 21 | -1.15 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S02-f39e2519 | -2.8 | 20 | -16.13 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S02-f39e2519 | -3.59 | 29 | -6.39 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S02-acc8a4e5 | -2.42 | 31 | -9.48 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S02-f39e2519 | -2.47 | 17 | -19.31 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S02-31879849 | -3.87 | 42 | -26.02 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S02-86bf09c0 | -3.97 | 68 | -22.40 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S02-d3233e22 | -2.87 | 19 | -5.76 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S02-d3233e22 | -2.78 | 18 | -13.68 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LINK | S | 2023-07-20 09:00 | 2023-07-20 10:00 | 8.104 | 8.18697 | 7.93807 | 2023-07-20 10:00 | 8.18697 | stop | 0 | -1.00 | 0.226 | -1.23 |
| XRP | L | 2024-04-13 20:00 | 2024-04-13 21:00 | 0.4311 | 0.4033 | 0.486401 | 2024-04-14 05:00 | 0.486401 | target | 8 | +1.99 | 0.015 | +1.97 |
| BCH | S | 2024-05-17 07:00 | 2024-05-17 08:00 | 469.86 | 472.593 | 464.364 | 2024-05-17 09:00 | 472.593 | stop | 1 | -1.00 | 0.397 | -1.40 |
| LINK | S | 2024-05-27 15:00 | 2024-05-27 16:00 | 18.033 | 18.1339 | 17.8312 | 2024-05-27 16:00 | 18.1339 | stop | 0 | -1.00 | 0.412 | -1.41 |
| ETC | L | 2024-07-05 02:00 | 2024-07-05 03:00 | 18.895 | 18.4086 | 19.6271 | 2024-07-05 04:00 | 18.4086 | stop | 1 | -1.00 | 0.088 | -1.09 |
| LINK | S | 2025-01-15 13:00 | 2025-01-15 14:00 | 21.256 | 21.4004 | 21.0418 | 2025-01-15 14:00 | 21.4004 | stop | 0 | -1.00 | 0.340 | -1.34 |
| BCH | L | 2025-04-06 18:00 | 2025-04-06 19:00 | 276.07 | 272.846 | 280.856 | 2025-04-06 19:00 | 272.846 | stop | 0 | -1.00 | 0.195 | -1.20 |
| DOGE | L | 2025-06-05 16:00 | 2025-06-05 17:00 | 0.18093 | 0.178658 | 0.184313 | 2025-06-05 18:00 | 0.178658 | stop | 1 | -1.00 | 0.182 | -1.18 |
| AVAX | L | 2025-06-13 00:00 | 2025-06-13 01:00 | 19.178 | 18.8263 | 19.7056 | 2025-06-13 01:00 | 18.8263 | stop | 0 | -1.00 | 0.124 | -1.12 |
| BNB | L | 2025-06-22 13:00 | 2025-06-22 14:00 | 616.16 | 611.902 | 622.523 | 2025-06-22 14:00 | 611.902 | stop | 0 | -1.00 | 0.281 | -1.28 |
| DOT | S | 2025-08-22 14:00 | 2025-08-22 15:00 | 3.926 | 3.98009 | 3.84736 | 2025-08-22 15:00 | 3.98009 | stop | 0 | -1.00 | 0.168 | -1.17 |
| SOL | S | 2025-10-21 14:00 | 2025-10-21 15:00 | 192.64 | 193.708 | 191.037 | 2025-10-21 15:00 | 193.708 | stop | 0 | -1.00 | 0.353 | -1.35 |
| SOL | S | 2026-01-11 14:00 | 2026-01-11 15:00 | 139.16 | 139.692 | 138.095 | 2026-01-11 16:00 | 139.692 | stop | 1 | -1.00 | 0.499 | -1.50 |
| BCH | L | 2026-01-29 15:00 | 2026-01-29 16:00 | 552.27 | 546.01 | 564.85 | 2026-01-30 01:00 | 546.01 | stop | 9 | -1.00 | 0.198 | -1.20 |
| XRP | S | 2026-04-07 22:00 | 2026-04-07 23:00 | 1.3729 | 1.37857 | 1.36125 | 2026-04-07 23:00 | 1.37857 | stop | 0 | -1.00 | 0.473 | -1.47 |
| XRP | S | 2026-05-14 18:00 | 2026-05-14 19:00 | 1.5353 | 1.55125 | 1.50341 | 2026-05-14 20:00 | 1.50341 | target | 1 | +2.00 | 0.086 | +1.91 |
| SOL | L | 2026-05-23 07:00 | 2026-05-23 08:00 | 82.19 | 81.0623 | 84.4453 | 2026-05-23 15:00 | 84.4453 | target | 7 | +2.00 | 0.066 | +1.93 |
| DOGE | L | 2026-06-25 13:00 | 2026-06-25 14:00 | 0.0717 | 0.071029 | 0.073042 | 2026-06-25 15:00 | 0.073042 | target | 1 | +2.00 | 0.107 | +1.89 |
| BTC | S | 2026-08-19 14:00 | 2026-08-19 15:00 | 65895.5 | 66056.4 | 65574 | 2026-08-19 15:00 | 66056.4 | stop | 0 | -1.00 | 0.656 | -1.66 |
| DOT | L | 2026-10-29 20:00 | 2026-10-29 21:00 | 0.9106 | 0.881817 | 0.968466 | 2026-10-30 00:00 | 0.881817 | stop | 3 | -1.00 | 0.070 | -1.07 |
