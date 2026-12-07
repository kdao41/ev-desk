# Ideas

Hypotheses waiting for tests (Night 3). Each one names the losing side before any test, because
**no reason, no test**. None of these is evidence. An idea only becomes a strategy after it is coded
with exact rules, and only trades after it passes all 7 gates, the Skeptic and the permutation test (Kevin's standing yes covers paper).

Status: **coded** (in `bot/desk/strategies/library.py`, queued for the research night) ·
**needs data** (can't be tested honestly yet) · **needs a second leg** (the paper bot is single-leg) ·
**weak reason** (sharpen the losing side before it may be tested) · **new market** (ask Kevin first).

| # | idea | family | who pays (and why) | checkable prediction | data | status |
|---|---|---|---|---|---|---|
| 0 | Plain trend-following (S00, the yardstick) | momentum | slow money and late rebalancers (time-series momentum) | holding the sign of the trailing N-day return earns a positive net Sharpe out of sample across coins and years | candles | **coded** (yardstick) |
| 1 | Crowded-funding fade (S01) | funding | late leveraged longs/shorts paying extreme funding, squeezed out on reversal | after funding z beyond ±2 at a 24h extreme, 48h returns lean against the crowd more than unconditional returns | candles + funding | **coded** |
| 2 | Liquidation flush reversal (S02) | liquidations | traders liquidated or stopped out who must sell/buy at any price | 3+ ATR hourly bars on 3x volume closing near the extreme retrace more often than random bars within 24h | candles (+OI optional) | **coded** |
| 3 | Volatility squeeze breakout (S03) | volatility | range sellers and short-vol positions stopped out when a tight range breaks | breakouts after bottom-decile bandwidth travel further over 72h than breakouts without a squeeze | candles | **coded** |
| 4 | Trend pullback continuation (S04) | momentum | counter-trend faders and slow capital under-reacting to an established trend | in daily trends, EMA wick-and-reclaim bars beat random trend-regime bars over 5 days | candles | **coded** |
| 5 | Daily breakout trend (S05) | momentum | early profit-takers and late rebalancers (time-series momentum) | days closing above the prior N-day high have positive 20-day forward drift net of costs across coins and years | candles | **coded** |
| 6 | Open-interest divergence (S06) | positioning | shorts forced to cover (or longs liquidated) at bad prices while OI falls | big 24h moves with OI down 3%+ mean-revert over 48h more than similar moves with OI up | candles + hourly OI | **coded** (waits for OI history) |
| 6a | 4-hour squeeze breakout (S07) | volatility | range sellers and short-vol positions stopped out when a multi-day range breaks | 4h breakouts after bottom-decile 4h bandwidth travel further over a week than breakouts without a squeeze, net of costs | candles (have) | coded (2026-12-02: S03 made ~+0.09R/trade before costs but paid 0.15R; on 4h bars the cost is ~0.08R) |
| 6b | Daily trend pullback (S08) | momentum | counter-trend faders and slow capital adding late | in daily trends, days that dip through the daily EMA and close back beat random trend days over 20 days, net of costs | candles (have) | coded (2026-12-02: daily bars cut cost per trade from ~0.07R to ~0.03R) |
| 6c | Funding-filtered daily breakout (S09) | momentum | late leveraged buyers who chase a breakout and pay rising funding to hold it, and shorts fading the break (fixes S05, where funding was 0.019R of its 0.032R cost a trade) | daily breakouts taken while 7-day average funding is at or below the 0.01%/8h baseline earn more over 20 days net of costs than S05's unfiltered breakouts, and pay less funding | candles + funding (have) | coded (2026-12-07; cost check only: 0.019-0.037R a trade, 115-567 trades on 17 coins over the grid) |
| 6d | Volatility-scaled weekly trend (S10) | momentum | investors who under-react and add late to long-established trends (Moskowitz, Ooi & Pedersen 2012) (fixes S00's whipsaw, 31% worst-5% drawdown: 90/180-day lookbacks, a strength threshold, weekly decisions, 4-week holds) | weeks when the trailing 90/180-day return is at least 0.5-1.0x its own volatility are followed by 4-week returns in the same direction, with a higher net Sharpe and a smaller drawdown than S00 | candles (have) | coded (2026-12-07; cost check only: 0.034-0.054R a trade, 552-1,090 trades) |
| 6e | Weekend thin-book reversion (S11, codes idea 14) | liquidity | momentum chasers on thin weekend books (CME closed, bank rails shut, smaller market-maker books) who pay for liquidity when weekday depth returns | weekend moves (Friday's to Sunday's UTC close) beyond 1.0-1.5 daily ATRs revert by Monday/Tuesday afternoon UTC net of costs, more than random entries with the same exits and more than equally large midweek moves | candles (have) | coded (2026-12-07; cost check only: 0.007-0.017R a trade, 258-636 trades) |
| 7 | Premium-index extreme fade | funding | takers paying a large perp premium over the oracle to get in now | Hyperliquid premium beyond its 95th percentile reverts within 8h | Hyperliquid premium history (collecting since day one) | needs data |
| 8 | Cross-venue gap reversion | cross-venue | impatient takers on one venue moving it away from the other | Hyperliquid mid vs Coinbase spot gaps over 0.2% close within 2h | both feeds, hourly (collecting) | needs data |
| 9 | Long/short ratio contrarian | positioning | the retail crowd when Binance's account long/short ratio is extreme | top-decile long/short ratio days precede below-average 3-day returns | Binance metrics (long/short columns, add to downloader) | needs data |
| 10 | Taker-flow continuation | order flow | passive liquidity providers picking off informed takers (adverse selection) | hours with taker-buy share in the top decile see continuation over the next 1–4h | Binance klines taker-buy column (add to downloader) | needs data |
| 11 | OI build in a flat range | positioning | the crowded side revealed by funding sign when the range breaks | rising OI + flat price + positive funding resolves down more often than up (and vice versa) | candles + OI + funding | needs data |
| 12 | Post-release drift (CPI/FOMC) | event | slower money repositioning after the first 15 minutes, not the headline traders | the first hour's direction after the 15-min wait continues over the next 6h more than chance | candles + event dates | needs data (historical release dates) |
| 13 | Funding-timestamp positioning | funding | traders closing just before paying funding at 00/08/16 UTC on 8h venues | returns in the hour before an 8h funding stamp lean against the funding sign | Binance 8h funding + candles | not coded (data already downloaded for S01) |
| 14 | Weekend thin-book reversion | liquidity | momentum chasers on thin weekend books | large weekend moves partly revert by Monday 16:00 UTC more than weekday moves of the same size | candles | coded as S11 (row 6e) |
| 15 | Asia-range breakout (00:00–08:00 UTC) | volatility | range traders and stops just outside the overnight range | first break of the Asia range in the European/US session follows through more than random breaks | candles | not coded |
| 16 | Round-number stop clusters | liquidity | stop orders clustered just beyond round numbers (BTC x,000) | first touch of a round number rejects, while a clean break runs further than average | candles | not coded |
| 17 | Momentum-crash filter | momentum (meta) | trend strategies after a sharp 7-day drawdown (crowded trend unwinds) | trend-strategy trades opened after a 7-day return below −15% underperform | candles | not coded (meta-filter for S04/S05) |
| 18 | Volatility-regime position sizing | volatility (meta) | nobody: a sizing rule, tested as "same trades, different size" | inverse-volatility sizing raises paper Sharpe without changing trade selection | candles | not coded |
| 19 | Funding carry (long spot / short perp) | carry | leveraged longs paying persistent positive funding (documented in the futures-basis literature) | funding income net of fees and rebalancing stays positive in 4 of 5 years | spot + perp | needs a second leg |
| 20 | ETH/BTC relative momentum | momentum | slow rebalancers between the two majors | the ETH/BTC ratio's 30-day trend persists over the next 10 days | candles | needs a second leg |
| 21 | Stablecoin supply growth → risk-on drift | flows | late buyers: new capital arriving pushes prices for days | weeks with top-quintile stablecoin supply growth (DefiLlama) precede above-average BTC returns | DefiLlama (free) | needs data |
| 22 | Token unlock pre-weakness | supply | recipients and holders who can't hedge large scheduled unlocks | coins with unlocks above 2% of supply underperform in the 7 days before | unlock calendars | new market (ask first) |
| 23 | CME weekend gap "fill" | folklore | unclear: no named loser yet | gaps between CME Friday close and Sunday open close within a week | CME futures data | weak reason |
| 24 | Month-end rebalancing flows | flows | funds forced to rebalance at month end | last-2-day returns lean against the month's move | candles | weak reason |

Sources for the families (ideas only, never their posted results): Moskowitz, Ooi & Pedersen,
"Time Series Momentum" (2012); Liu & Tsyvinski, "Risks and Returns of Cryptocurrency" (2021); BIS work on
crypto futures basis and carry (Schmeling, Schrimpf & Todorov, 2023); Bailey & López de Prado, "The
Deflated Sharpe Ratio" (2014) for the luck check.

## How to add an idea

Write the row first (who pays is mandatory), then code it as a `Strategy` with `reason`, `who_pays`,
`checkable` and `kill_if` filled in. The research night refuses to test anything missing them.
