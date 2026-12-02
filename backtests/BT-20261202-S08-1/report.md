# BT-20261202-S08-1 — S08 Daily trend pullback

Run 2026-12-02 07:40 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S08 Daily trend pullback: S04's buy-the-dip-in-a-trend idea on daily bars instead of hourly: fewer, larger trades, so costs are a small share of each one (the daily…
Who pays: Counter-trend traders fading strength, and slow capital that adds to the trend late.
Gates passed: 2/7  OOS trades: 405
After costs: -26.2R total, 16.0% worst-5% drawdown, -0.065R avg
KILL IT IF: Pullback days do no better than random days inside the same trend regime, net of costs.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.065R at 1x costs, -0.102R at 2.0x (avg cost 0.030R/trade: fees 0.009, slippage 0.009, funding +0.012; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -26.2R over 405 trades; 5/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive 21% of 14 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) -0.093R over 364 trades; phases {"bull": -0.211, "bear": -0.212, "chop": 0.126}; years {"2023": 0.056, "2024": -0.14, "2025": -0.027, "2026": -0.112}; by coin {"ADA": -0.009, "ATOM": -0.025, "AVAX": 0.245, "BCH": -0.162, "BNB": 0.123, "BTC": -0.622, "DOGE": -0.05, "DOT": -0.061, "ETC": 0.024, "ETH": -0.091, "LINK": -0.224, "LTC": -0.223, "SOL": -0.029, "XRP": -0.043} |
| 5. Luck check | NO | worst-5% shuffled drawdown 16.0% of account on the 80 trades the account would take (limit 15%); deflated Sharpe probability 0.007 after 68 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.065R vs random-entry 90th pct +0.232R; annual Sharpe -0.44 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 405 out-of-sample trades (need 50); 364 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S08-f06c5123 | -1.73 | 33 | -15.06 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S08-6842f66d | -1.7 | 35 | +18.85 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S08-6842f66d | 0.37 | 42 | -9.11 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S08-6842f66d | 0.81 | 36 | -1.66 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S08-6842f66d | 0.2 | 34 | +0.48 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S08-dd0757ac | 1.08 | 20 | -8.25 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S08-71ce0d6c | 0.86 | 15 | +7.14 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S08-f06c5123 | 2.48 | 31 | -21.62 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S08-f06c5123 | 1.29 | 44 | -0.85 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S08-f06c5123 | 0.87 | 45 | +11.68 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S08-e1de7d86 | 1.4 | 34 | -12.28 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S08-dd0757ac | 0.61 | 10 | -7.36 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S08-dd0757ac | 1.27 | 14 | +17.69 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S08-dd0757ac | 2.96 | 12 | -5.87 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BNB | S | 2023-07-16 23:00 | 2023-07-17 00:00 | 241.9 | 257.545 | 195.005 | 2023-08-06 00:00 | 243.96 | time | 480 | -0.13 | 0.008 | -0.14 |
| ETH | S | 2023-09-27 23:00 | 2023-09-28 00:00 | 1597.89 | 1658.92 | 1414.79 | 2023-09-28 16:00 | 1658.92 | stop | 16 | -1.00 | 0.041 | -1.04 |
| ETC | L | 2023-12-13 23:00 | 2023-12-14 00:00 | 20.752 | 17.397 | 30.8089 | 2024-01-03 00:00 | 22.028 | time | 480 | +0.38 | 0.134 | +0.25 |
| BNB | L | 2024-01-27 23:00 | 2024-01-28 00:00 | 305.68 | 271.856 | 407.153 | 2024-02-17 00:00 | 362.03 | time | 480 | +1.67 | -0.101 | +1.77 |
| LTC | L | 2024-03-05 23:00 | 2024-03-06 00:00 | 81.96 | 70.0007 | 117.838 | 2024-03-26 00:00 | 90.6 | time | 480 | +0.72 | 0.159 | +0.56 |
| BNB | L | 2024-03-05 23:00 | 2024-03-06 00:00 | 394.19 | 355.844 | 509.229 | 2024-03-10 08:00 | 509.229 | target | 104 | +3.00 | 0.007 | +2.99 |
| SOL | S | 2024-07-11 23:00 | 2024-07-12 00:00 | 135.702 | 161.522 | 58.2433 | 2024-07-16 16:00 | 161.522 | stop | 112 | -1.00 | 0.009 | -1.01 |
| BNB | S | 2024-09-10 23:00 | 2024-09-11 00:00 | 517.23 | 576.905 | 338.166 | 2024-09-20 05:00 | 576.905 | stop | 221 | -1.00 | 0.029 | -1.03 |
| DOGE | L | 2024-12-18 23:00 | 2024-12-19 00:00 | 0.35809 | 0.303558 | 0.467125 | 2024-12-19 18:00 | 0.303558 | stop | 18 | -1.00 | 0.014 | -1.01 |
| BCH | L | 2025-06-07 23:00 | 2025-06-08 00:00 | 409.05 | 377.356 | 504.133 | 2025-06-26 06:00 | 504.133 | target | 438 | +3.00 | -0.013 | +3.01 |
| AVAX | L | 2025-09-29 23:00 | 2025-09-30 00:00 | 30.393 | 26.8697 | 40.9669 | 2025-10-10 15:00 | 26.8697 | stop | 255 | -1.00 | 0.025 | -1.02 |
| ETC | S | 2025-10-10 23:00 | 2025-10-11 00:00 | 14.307 | 15.6916 | 10.1531 | 2025-10-12 12:00 | 15.6916 | stop | 36 | -1.00 | 0.036 | -1.04 |
| BNB | L | 2025-10-23 23:00 | 2025-10-24 00:00 | 1125.61 | 992.354 | 1525.38 | 2025-11-03 15:00 | 992.354 | stop | 255 | -1.00 | -0.001 | -1.00 |
| ADA | S | 2025-10-27 23:00 | 2025-10-28 00:00 | 0.6666 | 0.748322 | 0.421834 | 2025-11-17 00:00 | 0.4915 | time | 480 | +2.14 | 0.001 | +2.14 |
| ETH | S | 2025-12-05 23:00 | 2025-12-06 00:00 | 3020.38 | 3309.65 | 2152.56 | 2025-12-09 16:00 | 3309.65 | stop | 88 | -1.00 | 0.014 | -1.01 |
| SOL | S | 2026-03-06 23:00 | 2026-03-07 00:00 | 84.65 | 94.7363 | 64.4474 | 2026-03-16 13:00 | 94.7363 | stop | 229 | -1.00 | 0.025 | -1.03 |
| BNB | S | 2026-03-19 23:00 | 2026-03-20 00:00 | 638.83 | 677.057 | 562.346 | 2026-04-09 00:00 | 599.87 | time | 480 | +1.02 | 0.023 | +1.00 |
| ATOM | S | 2026-04-10 23:00 | 2026-04-11 00:00 | 1.805 | 1.91883 | 1.57435 | 2026-04-24 00:00 | 1.91883 | stop | 312 | -1.00 | 0.050 | -1.05 |
| ATOM | L | 2026-05-29 23:00 | 2026-05-30 00:00 | 2.013 | 1.83212 | 2.37477 | 2026-06-02 14:00 | 1.83212 | stop | 86 | -1.00 | 0.011 | -1.01 |
| XRP | L | 2026-09-15 23:00 | 2026-09-16 00:00 | 1.2825 | 1.16694 | 1.51392 | 2026-09-21 18:00 | 1.51392 | target | 138 | +2.00 | 0.022 | +1.98 |
