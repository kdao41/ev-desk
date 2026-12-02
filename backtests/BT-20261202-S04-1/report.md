# BT-20261202-S04-1 — S04 Trend pullback continuation

Run 2026-12-02 07:38 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S04 Trend pullback continuation: In a confirmed daily trend, dips to the hourly moving average are bought (or rallies sold) by slower money that under-reacts to the trend
Who pays: Counter-trend traders fading strength, and slow capital that adjusts late.
Gates passed: 2/7  OOS trades: 3661
After costs: -328.6R total, 96.8% worst-5% drawdown, -0.090R avg
KILL IT IF: Pullback entries do no better than random entries inside the same trend regime.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.090R at 1x costs, -0.174R at 2.0x (avg cost 0.080R/trade: fees 0.034, slippage 0.039, funding +0.008; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -328.6R over 3661 trades; 5/14 test windows positive |
| 4. Robustness | NO | neighbours positive 0% (3 tested); coins positive 13% of 15 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) -0.093R over 3313 trades; phases {"bull": -0.147, "bear": -0.061, "chop": -0.059}; years {"2023": -0.105, "2024": -0.116, "2025": -0.067, "2026": -0.075}; by coin {"ADA": -0.08, "ATOM": -0.018, "AVAX": -0.024, "BCH": -0.203, "BNB": -0.055, "BTC": -0.141, "DOGE": -0.073, "DOT": 0.008, "ETC": -0.055, "ETH": 0.022, "LINK": -0.103, "LTC": -0.264, "MATIC": -0.078, "SOL": -0.14, "XRP": -0.181} |
| 5. Luck check | NO | worst-5% shuffled drawdown 96.8% of account on the 641 trades the account would take (limit 15%); deflated Sharpe probability 0.000 after 44 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.090R vs random-entry 90th pct +0.123R; annual Sharpe -0.94 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 3661 out-of-sample trades (need 100); 3313 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S04-1f614854 | -3.8 | 308 | -82.95 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S04-73df81bb | -2.58 | 293 | +19.60 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S04-1f614854 | -2.0 | 297 | -56.77 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S04-1f614854 | -1.11 | 258 | -39.94 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S04-075fbc1f | -1.85 | 283 | -39.53 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S04-1f614854 | -0.4 | 276 | +7.44 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S04-1f614854 | -1.62 | 299 | +18.76 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S04-1f614854 | -0.26 | 246 | -111.26 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S04-1f614854 | -1.54 | 282 | -43.43 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S04-73df81bb | -1.91 | 340 | +57.67 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S04-73df81bb | -0.86 | 212 | +26.32 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S04-73df81bb | -0.6 | 167 | -36.73 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S04-075fbc1f | 0.51 | 330 | -14.39 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S04-075fbc1f | 0.98 | 70 | -33.37 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LINK | L | 2023-08-12 22:00 | 2023-08-12 23:00 | 7.461 | 7.36899 | 7.73702 | 2023-08-13 22:00 | 7.36899 | stop | 23 | -1.00 | 0.209 | -1.21 |
| DOT | S | 2023-10-07 17:00 | 2023-10-07 18:00 | 4.065 | 4.10235 | 3.95296 | 2023-10-09 08:00 | 3.95296 | target | 38 | +3.00 | 0.190 | +2.81 |
| DOT | L | 2024-01-18 06:00 | 2024-01-18 07:00 | 7.369 | 7.18613 | 7.91761 | 2024-01-18 10:00 | 7.18613 | stop | 3 | -1.00 | 0.095 | -1.10 |
| DOGE | L | 2024-03-13 21:00 | 2024-03-13 22:00 | 0.16953 | 0.162063 | 0.191931 | 2024-03-14 04:00 | 0.191931 | target | 6 | +3.00 | 0.034 | +2.97 |
| BCH | L | 2024-04-23 02:00 | 2024-04-23 03:00 | 515.58 | 501.313 | 558.381 | 2024-04-23 23:00 | 501.313 | stop | 20 | -1.00 | 0.067 | -1.07 |
| ETH | S | 2024-05-04 22:00 | 2024-05-04 23:00 | 3106.23 | 3166.08 | 2926.69 | 2024-05-05 08:00 | 3166.08 | stop | 9 | -1.00 | 0.075 | -1.07 |
| ETC | S | 2024-07-27 23:00 | 2024-07-28 00:00 | 22.815 | 23.3529 | 21.7361 | 2024-07-29 08:00 | 23.3529 | stop | 32 | -1.00 | 0.082 | -1.08 |
| SOL | L | 2024-11-13 13:00 | 2024-11-13 14:00 | 212.61 | 201.901 | 244.736 | 2024-11-18 04:00 | 244.736 | target | 110 | +3.00 | 0.071 | +2.93 |
| LINK | L | 2024-11-14 04:00 | 2024-11-14 05:00 | 13.646 | 12.858 | 16.01 | 2024-11-14 23:00 | 12.858 | stop | 18 | -1.00 | 0.043 | -1.04 |
| ATOM | L | 2024-11-20 04:00 | 2024-11-20 05:00 | 6.341 | 6.01418 | 7.32146 | 2024-11-21 02:00 | 6.01418 | stop | 21 | -1.00 | 0.041 | -1.04 |
| DOGE | L | 2024-12-04 00:00 | 2024-12-04 01:00 | 0.41431 | 0.393597 | 0.47645 | 2024-12-08 04:00 | 0.47645 | target | 99 | +3.00 | 0.129 | +2.87 |
| ETH | L | 2025-06-11 08:00 | 2025-06-11 09:00 | 2768.25 | 2695.71 | 2985.87 | 2025-06-12 19:00 | 2695.71 | stop | 34 | -1.00 | 0.072 | -1.07 |
| AVAX | L | 2025-08-09 14:00 | 2025-08-09 15:00 | 24.302 | 23.6385 | 26.2926 | 2025-08-10 07:00 | 23.6385 | stop | 16 | -1.00 | 0.090 | -1.09 |
| LINK | L | 2025-08-14 06:00 | 2025-08-14 07:00 | 23.886 | 22.8979 | 26.8504 | 2025-08-14 12:00 | 22.8979 | stop | 5 | -1.00 | 0.057 | -1.06 |
| DOT | L | 2025-09-21 05:00 | 2025-09-21 06:00 | 4.372 | 4.27108 | 4.67076 | 2025-09-21 16:00 | 4.27108 | stop | 10 | -1.00 | 0.103 | -1.10 |
| SOL | S | 2025-11-19 05:00 | 2025-11-19 06:00 | 137.94 | 143.378 | 121.627 | 2025-11-20 02:00 | 143.378 | stop | 20 | -1.00 | 0.051 | -1.05 |
| LINK | S | 2025-12-21 23:00 | 2025-12-22 00:00 | 12.43 | 12.7005 | 11.6186 | 2025-12-22 00:00 | 12.7005 | stop | 0 | -1.00 | 0.107 | -1.11 |
| LINK | S | 2025-12-29 11:00 | 2025-12-29 12:00 | 12.5 | 12.8045 | 11.5865 | 2026-01-02 03:00 | 12.8045 | stop | 87 | -1.00 | 0.083 | -1.08 |
| ATOM | S | 2026-03-27 07:00 | 2026-03-27 08:00 | 1.728 | 1.75874 | 1.63578 | 2026-03-29 14:00 | 1.63578 | target | 54 | +3.00 | 0.141 | +2.86 |
| LINK | S | 2026-06-22 17:00 | 2026-06-22 18:00 | 7.952 | 8.1366 | 7.40221 | 2026-06-24 15:00 | 7.40221 | target | 45 | +2.98 | 0.044 | +2.93 |
