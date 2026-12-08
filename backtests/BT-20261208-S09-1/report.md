# BT-20261208-S09-1 — S09 Funding-filtered daily breakout

Run 2026-12-08 03:08 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S09 Funding-filtered daily breakout: Fixes one flaw of S05 (daily breakout, killed at Gate 2): funding was 0.019R of its 0.032R cost a trade, because breakouts often come after…
Who pays: Late leveraged buyers who chase the breakout after it has run and pay rising funding to hold it (they buy from us higher), and short sellers fading the break who must cover.
Gates passed: 4/7  OOS trades: 170
After costs: +6.0R total, 12.4% worst-5% drawdown, +0.035R avg
KILL IT IF: Net of costs the filtered breakouts do no better than S05's unfiltered ones or than random entries with the same exits, or the difference comes from a single year or coin.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | yes | OOS mean +0.035R at 1x costs, +0.000R at 2.0x (avg cost 0.028R/trade: fees 0.007, slippage 0.007, funding +0.014; venue hyperliquid) |
| 3. Out of sample | yes | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS +6.0R over 170 trades; 6/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive n/a of 0 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.038R over 156 trades; phases {"bull": 0.108, "bear": -0.494, "chop": 0.104}; years {"2023": 0.551, "2024": 0.579, "2025": -0.165, "2026": -0.498}; by coin {} |
| 5. Luck check | NO | worst-5% shuffled drawdown 12.4% of account on the 53 trades the account would take (limit 15%); deflated Sharpe probability 0.219 after 84 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean +0.035R vs random-entry 90th pct +0.466R; annual Sharpe 0.17 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 170 out-of-sample trades (need 50); 156 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S09-74fc7762 | 1.17 | 5 | +2.18 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S09-74fc7762 | 1.82 | 17 | +9.95 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S09-74fc7762 | 2.78 | 13 | +10.03 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S09-cfd5e0e9 | 3.32 | 3 | +1.61 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S09-cfd5e0e9 | 3.33 | 11 | -8.66 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S09-cfd5e0e9 | 2.17 | 19 | +23.68 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S09-cfd5e0e9 | 2.4 | 10 | +1.50 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S09-cfd5e0e9 | 1.99 | 11 | -5.88 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S09-cfd5e0e9 | 1.09 | 13 | -0.28 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S09-27dc8bb4 | 2.24 | 20 | -4.26 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S09-564c1731 | 1.19 | 10 | -7.98 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S09-b7be65f5 | 0.85 | 4 | -3.69 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S09-b7be65f5 | 0.57 | 32 | -10.19 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S09-4ee5cb9c | -0.65 | 2 | -2.04 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SOL | L | 2023-09-30 23:00 | 2023-10-01 00:00 | 21.347 | 18.7425 | 29.1646 | 2023-10-21 00:00 | 26.867 | time | 480 | +2.12 | -0.026 | +2.14 |
| BCH | L | 2023-10-23 23:00 | 2023-10-24 00:00 | 261.77 | 223.7 | 376.02 | 2023-11-09 16:00 | 223.7 | stop | 400 | -1.00 | 0.032 | -1.03 |
| ATOM | L | 2023-11-05 23:00 | 2023-11-06 00:00 | 8.355 | 7.14577 | 11.9787 | 2023-11-26 00:00 | 9.604 | time | 480 | +1.03 | 0.045 | +0.99 |
| ETH | L | 2023-12-02 23:00 | 2023-12-03 00:00 | 2165.26 | 1938.28 | 2846.28 | 2023-12-23 00:00 | 2310.49 | time | 480 | +0.64 | 0.105 | +0.53 |
| LINK | S | 2024-04-12 23:00 | 2024-04-13 00:00 | 15.151 | 18.2011 | 6.00065 | 2024-05-03 00:00 | 13.568 | time | 480 | +0.52 | -0.003 | +0.52 |
| AVAX | L | 2024-09-26 23:00 | 2024-09-27 00:00 | 29.153 | 24.5565 | 42.9506 | 2024-10-03 08:00 | 24.5565 | stop | 152 | -1.00 | 0.014 | -1.01 |
| SOL | L | 2025-05-08 23:00 | 2025-05-09 00:00 | 164.41 | 142.873 | 229.061 | 2025-05-29 00:00 | 173.55 | time | 480 | +0.42 | 0.031 | +0.39 |
| DOT | S | 2025-06-22 23:00 | 2025-06-23 00:00 | 3.152 | 3.83679 | 1.09362 | 2025-07-10 21:00 | 3.83679 | stop | 429 | -1.00 | 0.002 | -1.00 |
| BCH | L | 2025-07-11 23:00 | 2025-07-12 00:00 | 531.38 | 463.23 | 735.83 | 2025-08-01 00:00 | 561.86 | time | 480 | +0.45 | 0.027 | +0.42 |
| XRP | L | 2025-07-16 23:00 | 2025-07-17 00:00 | 3.0399 | 2.60943 | 4.33091 | 2025-08-06 00:00 | 2.9304 | time | 480 | -0.25 | 0.049 | -0.30 |
| BNB | L | 2025-07-27 23:00 | 2025-07-28 00:00 | 844.71 | 765.323 | 1083.23 | 2025-08-01 08:00 | 765.323 | stop | 104 | -1.00 | 0.026 | -1.03 |
| ETC | S | 2025-10-10 23:00 | 2025-10-11 00:00 | 14.307 | 17.0762 | 5.99927 | 2025-10-13 08:00 | 17.0762 | stop | 56 | -1.00 | 0.020 | -1.02 |
| ETH | S | 2025-11-03 23:00 | 2025-11-04 00:00 | 3602.15 | 4199.07 | 1811.38 | 2025-11-24 00:00 | 2786.69 | time | 480 | +1.37 | -0.010 | +1.38 |
| BTC | S | 2025-11-14 23:00 | 2025-11-15 00:00 | 94544.9 | 107114 | 56837.9 | 2025-12-05 00:00 | 92259.9 | time | 480 | +0.18 | -0.007 | +0.19 |
| ETC | S | 2025-12-15 23:00 | 2025-12-16 00:00 | 12.336 | 14.6166 | 5.49021 | 2026-01-05 00:00 | 12.988 | time | 480 | -0.29 | -0.002 | -0.28 |
| ATOM | L | 2026-01-03 23:00 | 2026-01-04 00:00 | 2.238 | 2.0155 | 2.90551 | 2026-01-24 00:00 | 2.353 | time | 480 | +0.52 | -0.023 | +0.54 |
| XRP | L | 2026-01-04 23:00 | 2026-01-05 00:00 | 2.0896 | 1.92215 | 2.59194 | 2026-01-19 00:00 | 1.92215 | stop | 336 | -1.00 | 0.033 | -1.03 |
| LINK | S | 2026-09-15 23:00 | 2026-09-16 00:00 | 10.88 | 12.2354 | 6.81374 | 2026-09-18 15:00 | 12.2354 | stop | 63 | -1.00 | 0.016 | -1.02 |
| LTC | L | 2026-09-21 23:00 | 2026-09-22 00:00 | 61.98 | 57.1854 | 76.3237 | 2026-10-12 00:00 | 64.95 | time | 480 | +0.62 | 0.072 | +0.55 |
| BCH | L | 2026-09-22 23:00 | 2026-09-23 00:00 | 345.35 | 312.791 | 442.988 | 2026-09-28 02:00 | 312.791 | stop | 122 | -1.00 | 0.038 | -1.04 |
