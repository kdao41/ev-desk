# BT-20261208-S10-1 — S10 Volatility-scaled weekly trend

Run 2026-12-08 03:08 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S10 Volatility-scaled weekly trend: Time-series momentum is documented across asset classes at 3-12 month horizons (Moskowitz, Ooi & Pedersen 2012)
Who pays: Investors who under-react to news and add only after a trend is long established, and valuation-minded sellers who fade long uptrends (or buyers who catch long downtrends) early.
Gates passed: 3/7  OOS trades: 483
After costs: +9.7R total, 10.7% worst-5% drawdown, +0.020R avg
KILL IT IF: Out of sample it does not beat S00's annual Sharpe or buy and hold net of costs, its worst-5% drawdown is not smaller than S00's 31%, or it works on BTC/ETH only.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean +0.020R at 1x costs, -0.012R at 2.0x (avg cost 0.025R/trade: fees 0.005, slippage 0.005, funding +0.015; venue hyperliquid) |
| 3. Out of sample | yes | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS +9.7R over 483 trades; 6/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive 50% of 14 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.020R over 434 trades; phases {"bull": 0.154, "bear": -0.027, "chop": -0.047}; years {"2023": -0.001, "2024": 0.256, "2025": -0.215, "2026": -0.03}; by coin {"ADA": 0.041, "ATOM": -0.137, "AVAX": -0.099, "BCH": 0.122, "BNB": 0.131, "BTC": 0.236, "DOGE": -0.044, "DOT": -0.026, "ETC": 0.003, "ETH": -0.044, "LINK": -0.018, "LTC": 0.063, "SOL": 0.185, "XRP": -0.007} |
| 5. Luck check | NO | worst-5% shuffled drawdown 10.7% of account on the 62 trades the account would take (limit 15%); deflated Sharpe probability 0.059 after 92 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean +0.020R vs random-entry 90th pct +0.135R; annual Sharpe 0.12 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 483 out-of-sample trades (need 50); 434 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S10-225cc504 | -0.43 | 32 | +4.51 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S10-dd3d2b1f | 0.7 | 49 | -4.61 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S10-0908dd3c | 0.28 | 42 | +19.27 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S10-0908dd3c | 1.76 | 33 | +4.44 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S10-0908dd3c | 2.25 | 42 | -10.85 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S10-0908dd3c | 1.54 | 46 | +28.81 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S10-fc5f9c8c | 2.55 | 38 | -6.77 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S10-fc5f9c8c | 1.45 | 35 | -21.17 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S10-f86ad671 | 0.1 | 24 | -2.58 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S10-fc5f9c8c | 0.58 | 37 | +1.74 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S10-8e783df7 | -2.11 | 36 | +17.94 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S10-8e783df7 | 0.74 | 20 | -2.87 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S10-0908dd3c | 1.6 | 47 | -16.13 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S10-dd3d2b1f | 1.17 | 2 | -2.05 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AVAX | S | 2023-09-24 23:00 | 2023-09-25 00:00 | 8.774 | 10.2338 | – | 2023-10-04 22:00 | 10.2338 | stop | 238 | -1.00 | 0.002 | -1.00 |
| ADA | S | 2023-10-01 23:00 | 2023-10-02 00:00 | 0.2658 | 0.288483 | – | 2023-10-24 02:00 | 0.288483 | stop | 530 | -1.00 | -0.001 | -1.00 |
| ETH | L | 2023-12-03 23:00 | 2023-12-04 00:00 | 2193.25 | 1957.95 | – | 2023-12-31 22:00 | 2275.69 | time | 670 | +0.35 | 0.181 | +0.17 |
| DOT | L | 2023-12-10 23:00 | 2023-12-11 00:00 | 7.352 | 6.16777 | – | 2023-12-11 02:00 | 6.16777 | stop | 2 | -1.00 | 0.013 | -1.01 |
| BNB | L | 2024-01-21 23:00 | 2024-01-22 00:00 | 318.41 | 262.414 | – | 2024-02-18 22:00 | 353.21 | time | 670 | +0.62 | -0.079 | +0.70 |
| LTC | L | 2024-03-03 23:00 | 2024-03-04 00:00 | 90.81 | 73.9453 | – | 2024-03-05 19:00 | 73.9453 | stop | 43 | -1.00 | 0.030 | -1.03 |
| BNB | L | 2024-03-17 23:00 | 2024-03-18 00:00 | 571.5 | 405.513 | – | 2024-04-14 22:00 | 565.79 | time | 670 | -0.03 | 0.011 | -0.05 |
| SOL | L | 2024-07-28 23:00 | 2024-07-29 00:00 | 184.808 | 142.314 | – | 2024-08-03 17:00 | 142.314 | stop | 137 | -1.00 | 0.013 | -1.01 |
| AVAX | S | 2024-09-01 23:00 | 2024-09-02 00:00 | 21.396 | 28.0322 | – | 2024-09-20 04:00 | 28.0322 | stop | 436 | -1.00 | 0.016 | -1.02 |
| SOL | L | 2024-12-01 23:00 | 2024-12-02 00:00 | 237.06 | 177.741 | – | 2024-12-20 10:00 | 177.741 | stop | 442 | -1.00 | 0.043 | -1.04 |
| LINK | L | 2025-01-19 23:00 | 2025-01-20 00:00 | 24.338 | 18.4498 | – | 2025-02-03 01:00 | 18.4498 | stop | 337 | -1.00 | 0.021 | -1.02 |
| SOL | L | 2025-02-02 23:00 | 2025-02-03 00:00 | 203.42 | 143.283 | – | 2025-02-24 22:00 | 143.283 | stop | 526 | -1.00 | -0.004 | -1.00 |
| ETH | S | 2025-04-06 23:00 | 2025-04-07 00:00 | 1579.98 | 1918.75 | – | 2025-05-04 22:00 | 1816.93 | time | 670 | -0.70 | -0.001 | -0.70 |
| SOL | S | 2025-04-06 23:00 | 2025-04-07 00:00 | 105.84 | 135.196 | – | 2025-04-14 02:00 | 135.196 | stop | 170 | -1.00 | 0.007 | -1.01 |
| XRP | S | 2025-04-20 23:00 | 2025-04-21 00:00 | 2.0776 | 2.50444 | – | 2025-05-12 12:00 | 2.50444 | stop | 516 | -1.00 | -0.006 | -0.99 |
| BCH | S | 2025-04-20 23:00 | 2025-04-21 00:00 | 335.95 | 404.717 | – | 2025-05-08 01:00 | 404.717 | stop | 409 | -1.00 | 0.058 | -1.06 |
| LTC | S | 2025-11-23 23:00 | 2025-11-24 00:00 | 83.04 | 107.488 | – | 2025-12-21 22:00 | 76.56 | time | 670 | +0.27 | 0.000 | +0.26 |
| SOL | S | 2026-03-01 23:00 | 2026-03-02 00:00 | 83.55 | 110.158 | – | 2026-03-29 22:00 | 80.85 | time | 670 | +0.10 | 0.019 | +0.08 |
| BNB | L | 2026-09-06 23:00 | 2026-09-07 00:00 | 753.48 | 658.593 | – | 2026-10-04 22:00 | 795.96 | time | 670 | +0.45 | 0.035 | +0.41 |
| XRP | L | 2026-09-06 23:00 | 2026-09-07 00:00 | 1.423 | 1.10141 | – | 2026-10-04 22:00 | 1.5184 | time | 670 | +0.30 | 0.021 | +0.28 |
