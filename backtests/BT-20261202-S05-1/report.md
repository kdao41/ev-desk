# BT-20261202-S05-1 — S05 Daily breakout trend

Run 2026-12-02 07:39 UTC. Real data only (see data/sources.md). All R figures are net of fees, slippage and funding unless marked gross.

```
IDEA S05 Daily breakout trend: Time-series momentum: assets breaking multi-week highs keep drifting because information spreads slowly and trend followers add as the move…
Who pays: Traders who sell strength early and investors who rebalance late.
Gates passed: 2/7  OOS trades: 321
After costs: -2.8R total, 10.2% worst-5% drawdown, -0.009R avg
KILL IT IF: Breakout days show no forward drift versus random days, or the drift lives in one coin only.
```

| gate | pass | detail |
|---|---|---|
| 1. Reason | yes | reason, losing side, checkable prediction and kill rule written before testing |
| 2. Costs | NO | OOS mean -0.009R at 1x costs, -0.045R at 2.0x (avg cost 0.032R/trade: fees 0.006, slippage 0.006, funding +0.019; venue hyperliquid) |
| 3. Out of sample | NO | 14 walk-forward windows (train 12m, test 3m) on 17 coins. Combined OOS -2.8R over 321 trades; 5/14 test windows positive |
| 4. Robustness | NO | neighbours positive 100% (3 tested); coins positive 55% of 11 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) -0.004R over 297 trades; phases {"bull": 0.026, "bear": -0.547, "chop": 0.141}; years {"2023": 0.205, "2024": 0.125, "2025": -0.186, "2026": -0.196}; by coin {"ADA": -0.032, "ATOM": 0.018, "AVAX": 0.256, "BCH": -0.342, "BTC": -0.249, "DOGE": 0.223, "DOT": -0.058, "ETC": -0.271, "ETH": 0.333, "LINK": 0.121, "SOL": 0.297} |
| 5. Luck check | NO | worst-5% shuffled drawdown 10.2% of account on the 74 trades the account would take (limit 15%); deflated Sharpe probability 0.106 after 52 variants tried (need 0.95) |
| 6. Baseline | NO | OOS mean -0.009R vs random-entry 90th pct +0.372R; annual Sharpe -0.06 vs buy & hold 0.41 vs plain trend-following 0.53 |
| 7. Sample | yes | 321 out-of-sample trades (need 50); 297 on the traded coins (need 30) |

## Walk-forward windows

| window | train | test | chosen variant | train t-stat | test trades | test R |
|---|---|---|---|---|---|---|
| 0 | 2022-07..2023-07 | 2023-07..2023-10 | S05-d64629e1 | -0.45 | 18 | -0.51 |
| 1 | 2022-10..2023-10 | 2023-10..2024-01 | S05-d64629e1 | 0.54 | 46 | +13.64 |
| 2 | 2023-01..2024-01 | 2024-01..2024-04 | S05-d64629e1 | 2.33 | 32 | +8.60 |
| 3 | 2023-04..2024-04 | 2024-04..2024-07 | S05-d64629e1 | 2.29 | 20 | -1.73 |
| 4 | 2023-07..2024-07 | 2024-07..2024-10 | S05-d64629e1 | 1.63 | 30 | -14.25 |
| 5 | 2023-10..2024-10 | 2024-10..2025-01 | S05-154ee26e | 0.62 | 23 | +20.56 |
| 6 | 2024-01..2025-01 | 2025-01..2025-04 | S05-2bdad822 | 0.9 | 27 | +2.46 |
| 7 | 2024-04..2025-04 | 2025-04..2025-07 | S05-154ee26e | 1.36 | 14 | -8.50 |
| 8 | 2024-07..2025-07 | 2025-07..2025-10 | S05-154ee26e | 0.25 | 13 | -0.28 |
| 9 | 2024-10..2025-10 | 2025-10..2026-01 | S05-154ee26e | 1.21 | 16 | -6.67 |
| 10 | 2025-01..2026-01 | 2026-01..2026-04 | S05-2bdad822 | 0.25 | 33 | +0.44 |
| 11 | 2025-04..2026-04 | 2026-04..2026-07 | S05-6d9a4246 | 0.31 | 13 | -3.36 |
| 12 | 2025-07..2026-07 | 2026-07..2026-10 | S05-6d9a4246 | 0.54 | 34 | -11.11 |
| 13 | 2025-10..2026-10 | 2026-10..2026-10 | S05-816d7e85 | -0.68 | 2 | -2.04 |

## Read these 20 trades by hand

A great equity curve with weird trades is a bug, not an edge.

| symbol | side | signal | entry time | entry | stop | target | exit time | exit | reason | bars | R gross | costs R | R net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ATOM | L | 2023-12-08 23:00 | 2023-12-09 00:00 | 10.414 | 8.73545 | 13.7681 | 2023-12-29 00:00 | 11.278 | time | 480 | +0.51 | 0.088 | +0.43 |
| AVAX | L | 2023-12-10 23:00 | 2023-12-11 00:00 | 37.198 | 30.3897 | 50.8176 | 2023-12-31 00:00 | 39.401 | time | 480 | +0.32 | 0.101 | +0.22 |
| DOGE | S | 2024-01-03 23:00 | 2024-01-04 00:00 | 0.08198 | 0.0973507 | 0.0512086 | 2024-01-24 00:00 | 0.07871 | time | 480 | +0.21 | -0.023 | +0.24 |
| BTC | L | 2024-02-26 23:00 | 2024-02-27 00:00 | 54511.7 | 50111.7 | 63311.3 | 2024-02-28 17:00 | 63311.3 | target | 41 | +2.00 | 0.037 | +1.96 |
| BTC | L | 2024-03-04 23:00 | 2024-03-05 00:00 | 68296.5 | 61816 | 81257.3 | 2024-03-05 19:00 | 61816 | stop | 19 | -1.00 | 0.033 | -1.03 |
| ETH | L | 2024-03-11 23:00 | 2024-03-12 00:00 | 4070.52 | 3520.35 | 5170.85 | 2024-03-16 23:00 | 3520.35 | stop | 119 | -1.00 | 0.049 | -1.05 |
| BCH | L | 2024-03-24 23:00 | 2024-03-25 00:00 | 485.47 | 350.607 | 755.166 | 2024-04-14 00:00 | 468.78 | time | 480 | -0.12 | 0.065 | -0.19 |
| ETH | S | 2024-06-11 23:00 | 2024-06-12 00:00 | 3498.17 | 3913.48 | 2667.52 | 2024-07-02 00:00 | 3442.55 | time | 480 | +0.13 | -0.033 | +0.17 |
| ETH | L | 2024-11-10 23:00 | 2024-11-11 00:00 | 3185.19 | 2784.33 | 4387.76 | 2024-12-01 00:00 | 3691.12 | time | 480 | +1.26 | 0.109 | +1.15 |
| DOT | L | 2024-11-22 23:00 | 2024-11-23 00:00 | 6.635 | 5.29212 | 10.6596 | 2024-12-04 10:00 | 10.6596 | target | 274 | +3.00 | 0.045 | +2.95 |
| BCH | L | 2024-12-03 23:00 | 2024-12-04 00:00 | 586.23 | 462.695 | 956.836 | 2024-12-19 02:00 | 462.695 | stop | 362 | -1.00 | 0.043 | -1.04 |
| BTC | L | 2024-12-16 23:00 | 2024-12-17 00:00 | 106023 | 93890.2 | 142422 | 2024-12-20 11:00 | 93890.2 | stop | 83 | -1.00 | 0.021 | -1.02 |
| ETC | S | 2025-02-02 23:00 | 2025-02-03 00:00 | 22.494 | 26.2755 | 14.934 | 2025-02-23 00:00 | 20.529 | time | 480 | +0.52 | 0.002 | +0.52 |
| ETH | S | 2025-02-02 23:00 | 2025-02-03 00:00 | 2868.06 | 3252.22 | 2099.72 | 2025-02-03 02:00 | 2099.72 | target | 2 | +2.00 | 0.006 | +1.99 |
| DOT | S | 2025-03-10 23:00 | 2025-03-11 00:00 | 3.867 | 4.70183 | 2.19435 | 2025-03-24 06:00 | 4.70183 | stop | 318 | -1.00 | 0.007 | -1.01 |
| AVAX | S | 2025-06-21 23:00 | 2025-06-22 00:00 | 16.812 | 20.7799 | 4.9044 | 2025-07-10 23:00 | 20.7799 | stop | 455 | -1.00 | 0.003 | -1.00 |
| ETC | S | 2025-10-10 23:00 | 2025-10-11 00:00 | 14.307 | 17.0762 | 5.99927 | 2025-10-13 08:00 | 17.0762 | stop | 56 | -1.00 | 0.020 | -1.02 |
| ETC | S | 2025-12-15 23:00 | 2025-12-16 00:00 | 12.336 | 14.6166 | 5.49021 | 2026-01-05 00:00 | 12.988 | time | 480 | -0.29 | -0.002 | -0.28 |
| DOT | S | 2026-01-25 23:00 | 2026-01-26 00:00 | 1.823 | 2.07121 | 1.32358 | 2026-02-05 15:00 | 1.32358 | target | 255 | +2.01 | 0.014 | +2.00 |
| BTC | L | 2026-03-04 23:00 | 2026-03-05 00:00 | 72641.4 | 65738.7 | 86446.8 | 2026-03-08 22:00 | 65738.7 | stop | 94 | -1.00 | 0.015 | -1.02 |
