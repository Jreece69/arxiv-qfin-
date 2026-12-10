# Edges for NQ day trading in 2026's q-fin papers

Written 2026-12-10, from 3,481 q-fin papers first posted between Jan 1 and Dec 10, 2026.

**How this was done.** A keyword screen (intraday, futures, order flow, volatility,
options, timing, Nasdaq, FOMC and so on) cut the year to about 400 candidates. Their
titles were read, and the 52 most relevant abstracts were read in full. For the three
papers that test NQ or MNQ directly, the full PDF was read as well. Everything else
below comes from the abstract only, so open the paper before trading on it.

## The short version

1. **Only three papers this year test NQ directly, and all three come down hard on
   simple intraday signals.** Fourteen popular 5-minute OHLCV signal families on MNQ
   fail once costs are included. The only two survivors are regime-model signals, both
   with caveats (section 1).
2. **ICT's AMD model has no edge of its own on NQ.** It is right 62 to 71% of the time
   when it agrees with the daily trend and 25 to 30% when it fights it. The trend is
   doing the work.
3. **The most promising ideas for NQ come from other markets** and would need testing
   on NQ: leveraged-ETF rebalancing into the close, event-volatility pricing around
   CPI and FOMC, clock-time order flow, and the end-of-day reversal (section 2).
4. **Short-term trend following broke after 2009 on small-tick futures.** NQ is a
   small-tick contract (0.25 point tick at a ~20,000 index level), so this is a
   warning for fast trend systems on NQ (section 3).

---

## 1. Papers that test NQ or MNQ directly

### Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures
[2605.04004](https://arxiv.org/abs/2605.04004), Mesfin, May 2026. 947 days of 5-minute MNQ,
2021-2025, walk-forward. A signal had to clear five bars: out-of-sample t >= 2, at least 30
trades per fold, positive after a 2-point friction floor, the same direction in 2023, 2024 and
2025, and a permutation test.

- **Failed:** 11 of 14 families earn 0.07 to 1.5 points gross, below the 2-point cost
  floor. Opening Range Breakout long (t = 0.88, unstable by year), gap continuation short
  (+16.5 points gross but t = 1.46, unstable), and the VVG reversal also fail.
- **Survived, edge 1: "RTH Confluence Signal."** Out-of-sample +11.8 points net per trade,
  t = 3.11, 196 trades, +13.1 points in 2025. It fires on a completed 5-minute bar when
  (a) a 4-feature Gaussian mixture model labels the bar "Active Flow", (b) the rolling
  200-bar Markov probability of moving from Active Flow to the next regime exceeds 0.15,
  and (c) the 50-bar volume z-score exceeds 0.5. Entry on a 25-point pullback scaled by
  a 20-bar ATR **computed on 1-minute bars**. The author says every outside replication
  got this detail wrong. Exit at bar 13. Full spec in the paper's Appendix A.
  *The author's own caveats:* 53+ parameter combinations were tried before it was locked,
  the mixture model was fit on 2022 data that overlaps the first test fold, and the ATR
  baseline used the whole in-sample period.
- **Survived, edge 2: "London Session Signal B."** Out-of-sample +4.1 points net, t = 4.30,
  247 trades. A 5-feature mixture model on 15-minute London bars (03:00 to 08:30 ET)
  spots a clean switch from "Bearish Chop" to "Bullish Drift", with no "Extreme
  Volatility" bar in the prior two. Go long at the next 15-minute open, exit after 60
  minutes or at 08:30 ET. **Timing is everything: entering one bar late flips it to
  -2.9 points (t = -2.78).**

### Evaluating ICT's Accumulation-Manipulation-Distribution (AMD) Model on NQ
[2610.35887](https://arxiv.org/abs/2610.35887), Sep 2026. 15-minute NQ, Jan 2022 to Jul 2026, 484 signal days.

- The "manipulation" signal fires on 44% of days, so it is not selective.
- On 57% of signals the full target is reached **before** the 9:40 ET entry window opens.
- No directional information beyond the daily trend. Trend is defined as close more than
  0.5% above or below the daily 20 EMA. Aligned with the trend, the signal is right 62 to
  71% of the time; against it, 25 to 30%.
- **Takeaway:** if you trade ICT setups on NQ, the daily 20 EMA filter is the part that
  works. Only take setups that agree with it.

### A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ
[2605.11423](https://arxiv.org/abs/2605.11423), same author, May 2026. A day is flagged when
the overnight gap, the first 30-minute move and first-bar relative volume are **all**
elevated (about 4.4% of sessions, roughly 10 a year).

- On those days 77.6% of sessions **reverse from the intraday peak before the close**,
  giving back 11.7 points on average, and the next day differs by 25.6 bp.
- It isn't tradeable as a directional rule: 2024 flagged days averaged +40.7 points, 2025
  averaged -42.5. **It is useful as context:** on a flagged day, expect the high or low of
  the day to fail, so be quicker to take profit than to hold for a trend day.

### Also NQ-related
- **LLMs chase trends on the Nasdaq-100** ([2612.04972](https://arxiv.org/abs/2612.04972)):
  five LLMs made 32,527 forecasts, prospectively, Sep 2025 to Nov 2026. They lean on
  yesterday's return when the real relationship is slightly negative (-0.083), never
  beat "no change", and their stated ranges are too narrow. Don't use LLM forecasts as a
  signal; if anything, they are a crowd to fade.
- **LSTM vs gradient boosting on 5-minute MNQ** ([2605.17724](https://arxiv.org/abs/2605.17724)):
  predicting whether the close beats the 10:30 price, both are at coin-flip (50 to 51%
  against a 51.8% base rate). Four years of one instrument's bars is not enough data.
- **Volume-and-volatility-adjusted MACD on the S&P, Nasdaq-100 and Dow**
  ([2604.26063](https://arxiv.org/abs/2604.26063)): claims it beats plain MACD out of
  sample from 2023 to Feb 2026. That is a weak bar, and the paper has no cost model.

---

## 2. Edges from other markets worth testing on NQ

Ranked by how directly they carry over.

1. **Leveraged ETF rebalancing at the close.** [2608.03703](https://arxiv.org/abs/2608.03703),
   "Preying on Leveraged ETFs". Leveraged ETFs must rebalance by the day's return near the
   close, which creates predictable demand in the direction of the day's move. Speculators
   get in early and sell into it; stocks tracked by leveraged ETFs reverse about 75% of the
   first-day move by the next close. Shown in Korea in 2026. **For NQ:** TQQQ, SQQQ, QLD
   and the single-stock leveraged ETFs on Nasdaq names do the same thing every day. Test
   for a move with the day's trend going into 3:50 ET and a partial reversal the next morning.
2. **CPI and FOMC days price as a jump.** [2606.12872](https://arxiv.org/abs/2606.12872)
   on SPX options from 2022 to 2025: scheduled event risk is clearest for CPI and FOMC and
   weaker for NFP, and it shows up mainly in straddle and strangle prices rather than in
   direction. [2608.10693](https://arxiv.org/abs/2608.10693): implied volatility rises
   before FOMC, most in short-dated out-of-the-money options. **For NQ:** compare the
   options-implied move against the realized NQ move on each CPI and FOMC day. Fading an
   overpriced implied move is the known play.
3. **Selling short-dated index options (volatility risk premium).**
   [2608.24786](https://arxiv.org/abs/2608.24786): a ranking model chooses each day among
   eight 0DTE SPX short-put deltas or "skip", giving a Sharpe of 4.3 to 5.8 in a single
   held-out year (2025) and 1.9 to 3.1 in walk-forward. Good results, but one year and
   tail-heavy. [2610.13126](https://arxiv.org/abs/2610.13126) adds learned exit timing for
   SPX short straddles (Sharpe ~1.7, 2024-2026). Not NQ futures, but it is the same index
   complex if you also trade NDX/QQQ options.
4. **End-of-day reversal.** [2611.09286](https://arxiv.org/abs/2611.09286), pre-registered:
   over the last half hour, the day's losing S&P 500 stocks beat the day's winners by
   about 3 bp/day. Strong in 2016-19, zero in 2020-22, back in 2023-26, and weakest in
   the very largest stocks. A stock-level effect, so for NQ it is at most a mild
   last-30-minute tendency to test.
5. **Clock-time order flow.** [2607.09426](https://arxiv.org/abs/2607.09426): crypto
   futures show volatility and volume bursts at each minute, 5-minute and quarter-hour
   mark, driven by algorithms; the order imbalance at a quarter-hour open predicts
   returns 4 to 12 hours out. **For NQ:** check whether the order imbalance in the first
   minute after :00, :15, :30 and :45 predicts anything. Cheap to test with tick data.
6. **The day after a big move.** [2606.29591](https://arxiv.org/abs/2606.29591): SPY's
   famous negative day-to-day correlation is about **size, not direction**. A big move
   predicts a smaller move tomorrow, not a reversal. Use it to scale size and targets
   down the day after a big day, not to fade it.
7. **Following skilled order flow.** [2610.31141](https://arxiv.org/abs/2610.31141): on
   one exchange's account-level data, copying the flows of traders with persistent
   intraday skill had Sharpe ratios of 16 to 63, and traders who used passive (limit)
   orders on both entry and exit made the most. You can't see named flow in NQ, but the
   second point holds: getting filled passively is a large part of the money.

---

## 3. Things that did NOT work, or that warn against an approach

- **Short-term trend following on small-tick futures has been dead since about 2009**
  ([2607.01550](https://arxiv.org/abs/2607.01550), 100 futures, 1995-2025). What
  separates the contracts where it died from those where it survived is the tick size
  relative to volatility. High-frequency market makers pull liquidity ahead of
  predictable trend flow on small-tick books. NQ is small-tick, so fast breakout and
  momentum systems on NQ face exactly this headwind.
- **Popular retail technical analysis**, pre-registered ([2612.02302](https://arxiv.org/abs/2612.02302),
  [2607.20093](https://arxiv.org/abs/2607.20093)): Fibonacci levels, regression channels,
  moving-average ribbons, support levels, squeezes, oscillators, candlesticks, volume and
  calendar rules. None is supported; most did worse than just being long. The 0.618
  Fibonacci level did worse than its neighbours in both test windows.
- **Round numbers are not barriers** ([2610.34787](https://arxiv.org/abs/2610.34787)):
  more orders rest there, but price does not stick there longer once depth is accounted
  for. Nasdaq stocks in 2025.
- **Daily news sentiment** adds nothing to next-day forecasts once look-ahead is removed
  ([2611.40394](https://arxiv.org/abs/2611.40394)).
- **Machine learning on tick data** predicts sub-second moves smaller than the spread plus
  fees ([2611.14117](https://arxiv.org/abs/2611.14117)): useful for execution, not as a signal.

## 4. How to read a backtest in these papers

From the methods papers ([2611.18934](https://arxiv.org/abs/2611.18934),
[2611.06607](https://arxiv.org/abs/2611.06607), [2605.23959](https://arxiv.org/abs/2605.23959),
[2610.21846](https://arxiv.org/abs/2610.21846)):

- Of 75 papers testing LLM trading agents, **51% deducted no trading costs** and the
  median test lasted 12 months. Treat high Sharpe ratios with no stated costs as zero.
- The biggest false-edge source is using information from **after the open** while
  pretending to trade **at the open**. Check the entry time against the data used.
- One automated research loop found a strategy with Sharpe near 3 in discovery and
  validation that fell to 0.26 on its single held-out test.
- Live trading diverged from the backtest through: a data feed missing most of the real
  opening volume, UTC timestamps read as New York time, and settings that never reached
  the order code.

## Today's papers (Dec 10)

None are about NQ. The closest are a test of systematic signals on Polymarket
([2612.13723](https://arxiv.org/abs/2612.13723)), a finding that rambling earnings calls
predict weaker stock returns over the next 30 days ([2612.14020](https://arxiv.org/abs/2612.14020)),
and a commodity-futures study in which "tomorrow equals today" beat every neural network
([2612.14486](https://arxiv.org/abs/2612.14486)).
