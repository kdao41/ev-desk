# Killed ideas

The graveyard. Each entry names the gate it failed. No retest within a month unless the regime changed.

| date | strategy | failed at | evidence | backtest |
|---|---|---|---|---|
| 2026-12-01 | S01 Crowded-funding fade | 2. Costs | OOS mean -0.000R at 1x costs, -0.089R at 2.0x (avg cost 0.083R/trade: fees 0.064, slippage 0.022, funding -0.004) | BT-20261201-S01-1 |
| 2026-12-01 | S02 Liquidation flush reversal | 2. Costs | OOS mean -0.540R at 1x costs, -0.801R at 2.0x (avg cost 0.260R/trade: fees 0.165, slippage 0.096, funding -0.001) | BT-20261201-S02-1 |
| 2026-12-01 | S03 Volatility squeeze breakout | 2. Costs | OOS mean -0.049R at 1x costs, -0.213R at 2.0x (avg cost 0.159R/trade: fees 0.101, slippage 0.056, funding +0.001) | BT-20261201-S03-1 |
| 2026-12-01 | S04 Trend pullback continuation | 2. Costs | OOS mean -0.037R at 1x costs, -0.143R at 2.0x (avg cost 0.103R/trade: fees 0.058, slippage 0.032, funding +0.013) | BT-20261201-S04-1 |
| 2026-12-02 | S00 Plain trend-following (yardstick) | 5. Luck check | worst-5% shuffled drawdown 31.0% of account on the traded coins (limit 15%); deflated Sharpe probability 0.000 after 44 variants tried (need 0.95) | BT-20261202-S00-1 |
| 2026-12-02 | S01 Crowded-funding fade | 2. Costs | OOS mean +0.005R at 1x costs, -0.049R at 2.0x (avg cost 0.042R/trade: fees 0.026, slippage 0.027, funding -0.010; venue hyperliquid) | BT-20261202-S01-1 |
| 2026-12-02 | S02 Liquidation flush reversal | 2. Costs | OOS mean -0.474R at 1x costs, -0.719R at 2.0x (avg cost 0.242R/trade: fees 0.116, slippage 0.127, funding -0.002; venue hyperliquid) | BT-20261202-S02-1 |
| 2026-12-02 | S03 Volatility squeeze breakout | 2. Costs | OOS mean -0.065R at 1x costs, -0.222R at 2.0x (avg cost 0.152R/trade: fees 0.070, slippage 0.079, funding +0.003; venue hyperliquid) | BT-20261202-S03-1 |
| 2026-12-02 | S04 Trend pullback continuation | 2. Costs | OOS mean -0.090R at 1x costs, -0.174R at 2.0x (avg cost 0.080R/trade: fees 0.034, slippage 0.039, funding +0.008; venue hyperliquid) | BT-20261202-S04-1 |
| 2026-12-02 | S05 Daily breakout trend | 2. Costs | OOS mean -0.009R at 1x costs, -0.045R at 2.0x (avg cost 0.032R/trade: fees 0.006, slippage 0.006, funding +0.019; venue hyperliquid) | BT-20261202-S05-1 |
| 2026-12-02 | S07 4-hour squeeze breakout | 2. Costs | OOS mean +0.005R at 1x costs, -0.079R at 2.0x (avg cost 0.079R/trade: fees 0.036, slippage 0.039, funding +0.004; venue hyperliquid) | BT-20261202-S07-1 |
| 2026-12-02 | S08 Daily trend pullback | 2. Costs | OOS mean -0.065R at 1x costs, -0.102R at 2.0x (avg cost 0.030R/trade: fees 0.009, slippage 0.009, funding +0.012; venue hyperliquid) | BT-20261202-S08-1 |
| 2026-12-04 | S06 Open-interest divergence | 2. Costs | OOS mean -0.012R at 1x costs, -0.068R at 2.0x (avg cost 0.053R/trade: fees 0.027, slippage 0.025, funding +0.001; venue hyperliquid) | BT-20261204-S06-1 |
| 2026-12-08 | S09 Funding-filtered daily breakout | 4. Robustness | neighbours positive 100% (3 tested); coins positive n/a of 0 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.038R over 156 trades; phases {"bull": 0.108, "bear": -0.494, "chop": 0.104}; years {"2023": 0.551, "2024": 0.579, "2025": -0.165, "2026": -0.498}; by coin {} | BT-20261208-S09-1 |
| 2026-12-08 | S10 Volatility-scaled weekly trend | 2. Costs | OOS mean +0.020R at 1x costs, -0.012R at 2.0x (avg cost 0.025R/trade: fees 0.005, slippage 0.005, funding +0.015; venue hyperliquid) | BT-20261208-S10-1 |
| 2026-12-08 | S11 Weekend thin-book reversion | 2. Costs | OOS mean -0.001R at 1x costs, -0.017R at 2.0x (avg cost 0.014R/trade: fees 0.009, slippage 0.007, funding -0.002; venue hyperliquid) | BT-20261208-S11-1 |
| 2026-12-11 | S12 Open-interest build in a flat range | 2. Costs | OOS mean -0.003R at 1x costs, -0.028R at 2.0x (avg cost 0.014R/trade: fees 0.009, slippage 0.007, funding -0.002; venue hyperliquid) | BT-20261211-S12-1 |
| 2026-12-11 | S13 Carry-gated weekly trend | 4. Robustness | neighbours positive 100% (3 tested); coins positive 57% of 14 with 20+ trades; traded coins (BTC+ETH+SOL+XRP+DOGE+ADA+LINK+LTC+AVAX+DOT+BCH+ETC+ATOM) +0.058R over 343 trades; phases {"bull": 0.111, "bear": 0.121, "chop": 0.026}; years {"2023": -0.057, "2024": 0.497, "2025": -0.169, "2026": -0.082}; by coin {"ADA": -0.012, "ATOM": -0.19, "AVAX": -0.066, "BCH": 0.342, "BNB": 0.196, "BTC": 0.182, "DOGE": -0.085, "DOT": -0.079, "ETC": 0.187, "ETH": 0.032, "LINK": 0.15, "LTC": 0.08, "SOL": 0.232, "XRP": -0.206} | BT-20261211-S13-1 |
