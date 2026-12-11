# BT-20261211-S13-1 — S13 Carry-gated weekly trend

Run 2026-12-11 03:08 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S13 Carry-gated weekly trend: Fixes one flaw of S10 (volatility-scaled weekly trend, killed at Gate 2 at +0.020R a trade at 1x costs and -0.012R at 2x): funding was…
Who pays: Investors who under-react and add late to long-established trends (as in S10), minus the weeks when we would be the crowded leveraged side ourselves; on the short side, leveraged longs who keep paying funding into a downtrend.
Gates passed: 4/7  OOS trades: 384
After costs: +26.1R total, 10.9% worst-5% drawdown, +0.068R avg
KILL IT IF: Net of doubled costs it is not positive, or per trade it does no better than S10's unfiltered signals or random entries with the same exits, or it does not beat S00's annual Sharpe, or the skipped high-funding trades did better than the kept ones.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | yes | OOS mean +0.068R at 1x costs, +0.035R at 2.0x (avg cost 0.024R/trade: fees 0.005, slippage 0.005, funding +0.013; venue hyperliquid) |
| 3. Out of sample | yes | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS +26.1R over 384 trades; 6/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive 57% of 14 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.058R over 343 trades; phases {"bull": 0.111, "bear": 0.121, "chop": 0.026}; years {"2023": -0.057, "2024": 0.497, "2025": -0.169, "2026": -0.082}; by coin {"ADA": -0.012, "ATOM": -0.19, "AVAX": -0.066, "BCH": 0.342, "BNB": 0.196, "BTC": 0.182, "DOGE": -0.085, "DOT": -0.079, "ETC": 0.187, "ETH": 0.032, "LINK": 0.15, "LTC": 0.08, "SOL": 0.232, "XRP": -0.206} |
| 5. Luck check | NO | worst-5% shuffled drawdown 10.9% of account on the 65 trades the account would take (limit 15%); deflated Sharpe probability 0.167 after 116 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean +0.068R vs random-entry 90th pct +0.144R; annual Sharpe 0.33 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 384 out-of-sample trades (need 50); 343 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S13-7c124f8e | 0.31 | 25 | -2.10 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S13-1c6dc073 | 1.12 | 45 | -1.86 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S13-dce74027 | 1.96 | 26 | +23.04 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S13-e32dd318 | 3.45 | 32 | +7.23 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S13-dce74027 | 3.74 | 18 | -2.54 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S13-dce74027 | 3.44 | 36 | +27.93 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S13-e32dd318 | 3.67 | 19 | -13.62 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S13-e32dd318 | 1.61 | 15 | -4.56 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S13-e32dd318 | 0.98 | 42 | +0.27 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S13-7c124f8e | 1.16 | 28 | +0.36 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S13-7c124f8e | -1.68 | 28 | +18.86 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S13-6efd5c16 | 1.25 | 28 | -9.50 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S13-1c6dc073 | 1.51 | 40 | -15.40 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S13-1c6dc073 | 1.2 | 2 | -2.05 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LINK | S | 2023-07-09 23:00 | 2023-07-10 00:00 | 6.147 | 7.42425 | – | 2023-07-20 07:00 | 7.42425 | stop | 247 | -1.00 | 0.001 | -1.00 |
| MATIC | S | 2023-07-16 23:00 | 2023-07-17 00:00 | 0.7669 | 0.984753 | – | 2023-08-13 22:00 | 0.6767 | time | 670 | +0.41 | -0.012 | +0.43 |
| DOT | L | 2023-12-17 23:00 | 2023-12-18 00:00 | 6.79 | 5.17465 | – | 2024-01-14 22:00 | 7.445 | time | 670 | +0.41 | 0.093 | +0.31 |
| SOL | L | 2024-02-11 23:00 | 2024-02-12 00:00 | 107.471 | 82.4362 | – | 2024-03-10 22:00 | 141.921 | time | 670 | +1.38 | 0.180 | +1.20 |
| BNB | L | 2024-03-24 23:00 | 2024-03-25 00:00 | 568.36 | 396.949 | – | 2024-04-21 22:00 | 579.79 | time | 670 | +0.07 | -0.013 | +0.08 |
| LINK | S | 2024-05-05 23:00 | 2024-05-06 00:00 | 14.362 | 17.3702 | – | 2024-05-20 23:00 | 17.3702 | stop | 359 | -1.00 | -0.003 | -1.00 |
| MATIC | S | 2024-06-09 23:00 | 2024-06-10 00:00 | 0.6552 | 0.766859 | – | 2024-07-07 22:00 | 0.4789 | time | 670 | +1.58 | -0.019 | +1.60 |
| ADA | S | 2024-06-16 23:00 | 2024-06-17 00:00 | 0.4167 | 0.480118 | – | 2024-07-14 22:00 | 0.4328 | time | 670 | -0.25 | -0.023 | -0.23 |
| DOT | S | 2024-06-30 23:00 | 2024-07-01 00:00 | 6.213 | 7.26777 | – | 2024-07-28 22:00 | 5.7 | time | 670 | +0.49 | -0.013 | +0.50 |
| ADA | S | 2024-08-25 23:00 | 2024-08-26 00:00 | 0.3845 | 0.466598 | – | 2024-09-22 22:00 | 0.352 | time | 670 | +0.40 | -0.007 | +0.40 |
| AVAX | L | 2024-11-10 23:00 | 2024-11-11 00:00 | 31.905 | 25.4056 | – | 2024-12-08 22:00 | 54.043 | time | 670 | +3.41 | 0.122 | +3.28 |
| DOT | L | 2024-11-17 23:00 | 2024-11-18 00:00 | 5.426 | 3.87813 | – | 2024-12-15 22:00 | 8.866 | time | 670 | +2.22 | 0.093 | +2.13 |
| ADA | L | 2025-01-19 23:00 | 2025-01-20 00:00 | 0.9923 | 0.715977 | – | 2025-02-03 01:00 | 0.715977 | stop | 337 | -1.00 | 0.019 | -1.02 |
| ETH | L | 2025-09-28 23:00 | 2025-09-29 00:00 | 4139.54 | 3593.82 | – | 2025-10-10 21:00 | 3593.82 | stop | 285 | -1.00 | 0.022 | -1.02 |
| LINK | L | 2025-10-05 23:00 | 2025-10-06 00:00 | 21.984 | 17.1463 | – | 2025-10-10 21:00 | 17.1463 | stop | 117 | -1.00 | 0.012 | -1.01 |
| XRP | L | 2025-10-05 23:00 | 2025-10-06 00:00 | 2.9678 | 2.4763 | – | 2025-10-10 20:00 | 2.4763 | stop | 116 | -1.00 | 0.015 | -1.01 |
| ETC | S | 2025-12-28 23:00 | 2025-12-29 00:00 | 12.199 | 14.8561 | – | 2026-01-25 22:00 | 11.077 | time | 670 | +0.42 | -0.011 | +0.43 |
| SOL | S | 2026-01-18 23:00 | 2026-01-19 00:00 | 137.79 | 160.988 | – | 2026-02-15 22:00 | 86.31 | time | 670 | +2.22 | 0.039 | +2.18 |
| BNB | S | 2026-03-01 23:00 | 2026-03-02 00:00 | 618.2 | 746.832 | – | 2026-03-29 22:00 | 604.03 | time | 670 | +0.11 | 0.009 | +0.10 |
| LTC | S | 2026-04-19 23:00 | 2026-04-20 00:00 | 54.01 | 59.4069 | – | 2026-05-10 16:00 | 59.4069 | stop | 496 | -1.00 | 0.004 | -1.00 |
