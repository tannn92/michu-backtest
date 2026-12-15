# Does mechanical price-action trading have a real edge? — Independent verification

**Author:** independent quant (fable). **Date:** 2026-07-03.
**Built from scratch. No team code was read, imported, or copied.** Own data
loader, own indicators (EMA/ATR/bar-anatomy), own backtest engine, own metrics,
own drift-matched benchmark — all in this directory (`pa_lib.py`, `setups.py`,
`run_all.py`). Nothing under `hlbot/`, `configs/`, `research/*.py`, or
`research/wyckoff-fable/` was touched. I read the six Brooks/Volman PDFs
(via text extraction) to source the rules; page references are cited below.

---

## 1. Setups implemented and their exact mechanical rules

All decisions are made **on the close of the signal bar** using only data up to
that bar. Entry is **never before the next bar**: either the next-bar open, or a
stop order 1 tick beyond the signal bar that may fill on the following 1-2 bars
(Brooks/Volman's canonical "enter 1 tick beyond the signal bar" trigger). On any
bar where both stop and target are reachable, the fill is resolved **against**
the trade (stop first) - conservative. "1 tick" is approximated as 0.02*ATR
(these markets have no fixed forex pip). Signals shifted so there is **no
look-ahead** (verified by construction in `pa_lib.run_backtest`).

### Brooks (from *Trading Price Action* Trends/Ranges/Reversals)
- **`brooks_h2l2` - H2 / L2 pullback to the moving average** (Trends, H1/H2
  counting pp. xvii-xviii, 33-34; "buy H2 pullback *to the moving average* in a
  bull trend", p. 289). Trend context: EMA20 rising, >=60% of last 20 closes on
  the trend side, and the strong-trend filter "no two consecutive closes on the
  wrong side of the EMA" (pp. 27, 309). During a pullback I count H1/H2 (bar's
  high exceeds prior bar's high) and require the pullback to have **touched the
  EMA**. Signal bar must be a with-trend trend bar closing in its top/bottom
  third with body >=30% of range (signal-bar quality, pp. 89-92). Entry stop 1
  tick beyond; protective stop 1 tick beyond the other side; **target = 2R**
  swing (trader's equation, "twice your initial risk", p. 304).
- **`brooks_breakout_pb` - strong-breakout pullback** (pp. 28-29, 78, 308).
  Requires a strong breakout bar beyond the 20-bar extreme: trend body >=60% of
  range, range >=1.2*ATR, close in the top/bottom 30%. Then the **first 1-5-bar
  pullback that does not fail the breakout**; enter on the H1/L1 of that
  pullback, stop beyond it, target 2R.
- **`brooks_range_fade` - "buy low, sell high, scalp"** (Ranges pp. 132-146).
  Range detected by 40-bar span < 4*ATR and a flat EMA. Fade the extreme only
  **after** price has moved *into* it (directional filter: short the top only
  after a 6-bar up-move; buy the bottom only after a 6-bar down-move - Brooks:
  "if it's been going up 5-10 bars in a range, look only for shorts", p. 146).
  Signal = reversal bar in the outer 20% of the range; **target = opposite
  extreme** (take profit at the far side, never hold for a breakout, p. 138);
  stop 0.5*ATR beyond the range edge.
- **`brooks_wedge_rev` - major trend reversal** (Reversals pp. 111-128). The
  4-part sequence: established trend -> momentum break of the EMA against it ->
  **test of the trend's extreme that fails** (lower-high / higher-low within
  1*ATR of the old extreme, and the sequence resets if a new extreme is made) ->
  reversal signal bar -> enter 1 tick beyond, stop beyond signal bar, target 2R.

### Volman (from *Understanding Price Action* / *Forex Price Action Scalping*)
- **`volman_dd` - Double Doji Break** (Scalping Ch. 7, his most mechanizable
  setup). >=2 adjacent "doji" bars (range <= 0.35*ATR) straddling / resting on
  the EMA20, in a trend (EMA slope + >=55% of closes on the trend side, i.e. a
  pullback into the EMA). Signal bar = the doji with the highest high (long) /
  lowest low (short); enter 1 tick beyond with-trend; stop beyond the cluster;
  **target ~= 1.5R** (his fixed 10-pip target vs ~6-7-pip average realized stop).
- **`volman_bb` / `volman_irb` - Block / (Inside) Range Break with buildup**
  (Ch. 10-12). A tight band (12-20-bar span <= 2-3*ATR) = buildup; break of the
  band **in the direction of the EMA**, entry 1 tick beyond the break bar, stop
  the other side of the buildup, target 1.7R. IRB additionally requires the last
  4 bars to compress against the break level ("pressure buildup").
- **`volman_pbpb` - Pattern-Break Pullback** (Understanding PA Ch. 5). Break of a
  30-bar boundary with the EMA, then a small pullback that holds the level; enter
  on the H1/L1 of the pullback, target 1.7R.

**Where I had to approximate discretion** (the books stress these are visual):
Brooks's "strong trend / strong breakout / excessive overlap / tight channel"
are multi-factor judgment calls with no numeric thresholds - I used EMA-majority,
body-fraction and ATR-relative proxies. Volman's *fixed pip bracket* (10/10,
20/10) does not translate to BTC/stocks, so I used R-multiples off the signal-bar
stop; his "buildup fat vs thin" and "tipping-point" manual exit are explicitly
un-mechanizable (Volman himself, Scalping pp. 41-42: the method "resists pure
backtest replication... because of the human hand"). Both authors' entry/stop
mechanics *are* precise and are encoded literally.

---

## 2. Markets, timeframes, periods, IS/OOS split

- **Crypto:** BTC, ETH at **5m, 15m** (the natural fit for Brooks/Volman
  intraday) and **1d**. ~2020->2026. Cost = **4.5 bps/side** taker (9 bps round
  trip). IS = before 2024-01-01, OOS = 2024-01-01->2026-06.
- **Stocks:** 14 symbols (SPY, QQQ, AAPL, MSFT, NVDA, TSLA, AMZN, GOOGL, META,
  JPM, JNJ, XOM, WMT, V), **1d only**, ~2016->2026. Cost = **3.0 bps/side**
  (1 bp fee + 2 bp slippage). IS = before 2023-01-01, OOS = 2023-01-01->2026-06.
- Data loaded by globbing each symbol folder, concat, drop-dup on `ts`, sort.

**Honesty controls (all applied):**
1. **IS/OOS** split above - rules were fixed on IS, then run untouched on OOS.
2. **Drift-matched / zero-info benchmark:** for every real trade I keep its
   direction and holding duration but place the entry at a **random** bar in the
   same segment, exit after the same number of bars, same round-trip cost;
   500 bootstrap draws. `pctile` = where the strategy's mean net per-trade sits
   in that random distribution. **An edge must beat this, not just be positive.**
3. **Buy-and-hold** computed per segment (net of one round-trip cost).
4. **Trade count** reported everywhere; I discount anything with n < 30.

Full per-cell numbers are in `results.csv` (172 rows). Highlights below.

---

## 3. Results

### 3a. Crypto intraday - the largest and most decisive sample (30,000+ trades)
Pooled per setup across BTC/ETH x 5m/15m x IS/OOS, n-weighted:

| setup | trades | **gross** bps/trade | **net** bps/trade | median drift-pctile |
|---|---:|---:|---:|---:|
| brooks_h2l2 | 9,160 | +0.64 | **-8.4** | 61 |
| brooks_breakout_pb | 8,164 | -2.72 | **-11.7** | 27 |
| brooks_range_fade | 1,019 | -11.3 | **-20.3** | 21 |
| brooks_wedge_rev | 1,918 | +0.87 | **-8.1** | 63 |
| volman_dd | 191 | +1.49 | **-7.5** | 58 |
| volman_bb | 3,426 | -1.06 | **-10.1** | 43 |
| volman_irb | 337 | -3.01 | **-12.0** | 50 |
| volman_pbpb | 9,757 | -0.78 | **-9.8** | 61 |

The **gross** (pre-cost) per-trade return is essentially **zero** (-2.7 to +1.5
bps) for every setup. The entries carry no information even before fees. After
realistic taker fees the whole book is -8 to -20 bps/trade and compounds to
-20% ... -95% over each segment. Buy-and-hold over the same windows returned
**+487% (BTC-15m IS), +1667% (ETH-15m IS)** - the strategies didn't just lose to
zero, they threw away enormous drift.

Where a drift-percentile looks high (e.g. ETH-5m h2l2 = 99th), the net per-trade
is still **negative** - it means the setup lost *less* than random same-direction
entries (a faint directional tilt) but nowhere near enough to cover costs.

### 3b. Stocks (daily) and crypto (daily) - small samples, no robustness
Pooled per setup (n-weighted net bps/trade):

| setup | stock 1d net bps (n) | crypto 1d net bps (n) |
|---|---|---|
| brooks_h2l2 | -18.2 (403) | +133 (41) |
| brooks_breakout_pb | -19.2 (364) | -22.6 (45) |
| brooks_range_fade | -44.2 (42) | -890 (1) |
| brooks_wedge_rev | +9.6 (96) | -47 (7) |

The only positive pooled cells are **low-n and not robust**:
- `brooks_wedge_rev` stocks: **IS +45 bps -> OOS -92 bps** - flips sign out of
  sample. Overfit/noise, ~3-4 trades per symbol.
- `brooks_h2l2` crypto-1d +133 bps is 41 trades total in a raging bull market;
  OOS BTC was +13 bps (flat) - this is long-side beta, not entry skill; its
  drift-percentile (57-76) does not clear the benchmark.
- Individual eye-catching cells (e.g. `brooks_range_fade` OOS pctile 93) sit on
  **n = 1-4 trades** - statistically meaningless.

### 3c. The single honest headline
Across **all 46 cells with n >= 30**, the number that are **both net-positive AND
beat the 95th percentile of the drift-matched random-entry benchmark** is:

> **0 out of 46.**

Not one adequately-sampled setup x market x segment beat random entry after costs.

---

## 4. Verdict

**There is no real, tradeable mechanical edge here.** Encoding six well-known
price-action methods (Brooks H2/L2, breakout pullback, range fade, major-trend
reversal; Volman double-doji, block/range break, pattern-break pullback) as
faithfully as the books describe - with their trend-context filters and
signal-bar-quality rules - produces:

- **Crypto intraday (5m/15m), 30k+ trades:** the strongest evidence. Entry timing
  is **zero-information even gross** (~0 bps/trade before fees); after realistic
  taker cost every setup is solidly negative and is destroyed by buy-and-hold.
- **Daily (stocks & crypto):** too few trades per setup to claim anything; the
  few positive cells flip sign out-of-sample or fail the drift-matched benchmark.
- **Nothing beat the zero-info benchmark** on any adequately-sampled cell.

This matches the well-known reason these methods are *taught as discretionary*:
their edge, if any, lives in the visual context filtering (buildup quality,
"strong vs weak", tight-channel vetoes, tipping-point exits) that the authors
explicitly refuse to reduce to rules. **Where discretion mattered most:** the
skip/veto decisions (Volman skips ~90% of signals; Brooks vetoes on overlap and
tight channels) and the manual exits. A mechanical version takes *every*
pattern, and the average pattern is a coin-flip whose expected value is exactly
minus the transaction cost.

**What I would test next before concluding a discretionary edge could exist:**
1. A far stricter setup filter (only the top-decile "textbook" instances by
   buildup tightness / spike strength / signal-bar quality) to see if a *small,
   selective* subset carries gross edge - accepting tiny n.
2. Volman-faithful **fixed-bracket** exits on a fixed-pip instrument (real FX
   tick data) rather than R-multiples on crypto - his method is tuned to a
   constant pip target.
3. **Maker/limit entries** (both authors enter on stops = taker; a maker variant
   changes the cost sign) with an adverse-selection-aware fill model.
4. Regime conditioning (only trade the setups in their stated home - e.g. range
   fades only inside verified ranges) with a walk-forward re-selection.

Absent those, the plain honest answer to "does mechanical price-action trading
produce a real, tradeable edge on stocks and crypto?" is: **no.**

---

*Reproduce:* `.venv/bin/python research/priceaction-fable/run_all.py` -> writes
`results.csv`. Engine `pa_lib.py`, setups `setups.py`. Built from scratch,
no team code.

---

## 5. Selectivity test — does a top-decile "textbook-perfect" subset carry GROSS edge?

Motivated by the Section 4 hypothesis: maybe mechanical PA fails only because it takes *every* pattern, and the authors' real edge is the discretionary **selectivity** they won't codify. Test: build a continuous quality score from each book's own quality language (frozen in `PREREG-SELECTIVITY.md` **before** running — forking-path discipline), rank each setup's trades, and see whether **gross** per-trade return rises from bottom-decile → full → top-quartile → top-decile.

**Pre-registered score** (mean of 4 factor-percentiles, computed only from bars up to the signal bar; direction-aware):

- *Continuation setups* — Q1 signal-bar body-fraction, Q2 close-in-trade-direction, Q3 fraction of last-20 closes on the trend side, Q4 |EMA20 slope|/ATR.
- *Reversal/fade setups* — Q1 body-fraction, Q2 close-in-direction, Q3 exhaustion overshoot of the 20-bar extreme (ATRs), Q4 |EMA20 slope|/ATR.

Universe: crypto BTC+ETH pooled, 5m & 15m (biggest n). Factor percentile maps **and** decile thresholds fit on **IS only**, applied unchanged to OOS. Fees 9 bps round-trip. Drift-matched random-entry benchmark (500 draws) re-run on the top-decile subset. n≥30 enforced.

### Per-setup decile ladder — GROSS bps/trade (net in parens for top-decile)

| setup | seg | bottom-dec (n, gross) | full (n, gross) | top-quartile (n, gross) | **top-decile (n, gross / net / drift-pct)** |
|---|---|---|---|---|---|
| brooks_h2l2 | IS | 379, 1.2 | 3782, -1.3 | 946, -0.5 | **379, 3.6 / -5.4 / 59** |
| brooks_h2l2 | OOS | 199, 4.2 | 2358, 2.1 | 741, 6.2 | **322, 12.8 / 3.8 / 96** |
| brooks_breakout_pb | IS | 314, -17.6 | 3117, -7.0 | 781, -5.2 | **312, -7.7 / -16.7 / 29** |
| brooks_breakout_pb | OOS | 173, -5.5 | 2102, -1.6 | 603, 2.3 | **258, -1.5 / -10.5 / 39** |
| volman_pbpb | IS | 375, -4.4 | 3749, -3.8 | 938, -2.9 | **375, -5.0 / -14.0 / 29** |
| volman_pbpb | OOS | 198, 5.1 | 2534, 1.4 | 749, 3.4 | **317, 0.9 / -8.1 / 50** |
| volman_bb | IS | 162, -9.9 | 1611, -6.7 | 403, -7.4 | **162, -28.7 / -37.7 / 6** |
| volman_bb | OOS | 87, -2.9 | 939, 5.7 | 265, -1.4 | **111, 15.4 / 6.4 / 69** |
| volman_irb | IS | 16, 11.7 | 153, -0.8 | 39, 2.3 | **16, -16.3 / -25.3 / 35** |
| volman_irb | OOS | 3, -49.8 | 96, -9.3 | 32, 9.7 | **15, 55.1 / 46.1 / 64** |
| volman_dd | IS | 8, 2.8 | 71, 2.7 | 19, 4.4 | **8, 1.2 / -7.8 / 54** |
| volman_dd | OOS | 7, 9.1 | 40, 3.9 | 7, 5.4 | **3, 21.1 / 12.1 / 73** |
| brooks_range_fade | IS | 51, -17.6 | 496, -16.2 | 125, -8.1 | **50, -3.6 / -12.6 / 45** |
| brooks_range_fade | OOS | 27, -9.4 | 312, -10.4 | 86, -10.2 | **30, -3.6 / -12.6 / 42** |
| brooks_wedge_rev | IS | 74, 3.0 | 736, -1.8 | 184, -2.8 | **74, 16.6 / 7.6 / 78** |
| brooks_wedge_rev | OOS | 53, -6.0 | 534, 1.9 | 183, 2.2 | **74, -3.9 / -12.9 / 43** |

*(volman_irb / volman_dd top-decile fall below n=30 → treat as noise, shown for completeness.)*

### Exploratory pooled ladder (all 6 continuation setups pooled, ~12.5k IS / 18.6k OOS trades — NOT in the pre-registration; shown for a high-n read)

| seg | bottom-dec gross | full gross | top-quartile gross | **top-decile gross / net / drift-pct** |
|---|---|---|---|---|
| IS | −9.1 (n=1251) | −4.1 (n=12483) | −3.8 (n=3122) | **−4.1 / −13.1 / 20** |
| OOS | −2.0 (n=1376) | +1.3 (n=18552) | +2.6 (n=6322) | **+2.8 / −6.2 / 64** |

### Verdict — selectivity is a myth (null holds)

**Textbook-quality selection does NOT restore a gross edge.**

- **No clean monotonicity.** No setup shows the pre-registered ladder (bottom<full<topQ<topD) rising cleanly in *both* segments. The bottom decile is usually the worst by a few bps, but the gradient **saturates near zero** — full ≈ top-quartile ≈ top-decile. Pooled continuation gross goes from ~−9 bps (bottom) only up to ~−4 bps IS / +2.8 bps OOS (top-decile): a few-bps tilt, never approaching the 9 bps needed to cover fees.

- **Top-decile gross ≈ 0, not clearly positive.** Pooled top-decile gross is −4.1 bps (IS) and +2.8 bps (OOS). In-sample the top-decile even sits **below random** (drift-pct 20). This is the airtight-null signature: the best textbook instances carry essentially the same ~zero information as the average instance.

- **The single best top-decile cell** is `brooks_h2l2` OOS: gross +12.8, net **+3.8** bps, n=322, drift-pct **96** — it beats random and is net-positive. **But it does not replicate:** the same setup's IS top-decile is net −5.5 bps, drift-pct 59 (fails to beat random). Opposite verdicts across IS/OOS on the identical frozen score = **regime noise, not a stable quality edge.** By the pre-committed rule (top-decile must beat the benchmark on n≥30 in **both** IS and OOS) it does not count.

- **Nothing beats the drift-matched benchmark on n≥30 in both segments.** Every apparent winner (h2l2-OOS, wedge_rev-IS +16.6/pct79, volman_bb-OOS +15/pct69) is contradicted by its own other segment.

**Conclusion:** the discretionary-selectivity hypothesis is not rescued mechanically. Ranking by the authors' own stated quality factors buys at most a few bps of gross tilt that (a) is not monotone, (b) never clears transaction cost, (c) is not stable across IS/OOS, and (d) does not beat zero-information random entries at the top decile. If a selectivity edge exists it lives in judgment the score cannot capture (or does not exist). The Section-4 verdict stands: **no real, tradeable mechanical edge, and selectivity does not restore one.** Built from scratch, no team code; pre-registration frozen in `PREREG-SELECTIVITY.md`, analysis in `selectivity.py`.

---

## 6. VN market test — Vietnamese stocks (3rd independent market)

Same 8 setups, same engine (`pa_lib.py`/`setups.py`), run on **Vietnamese equities** — a market with no overlap with US/crypto. 27 names (VNINDEX + VN30). Loader tolerates the real 11:30-13:00 lunch gap (concat+sort by ts, no fixed-cadence assumption).

- **Data:** daily 2009-2026; intraday (1h/15m/5m) only from **2023-09** (~2.8yr, source cap — a thinner sample than crypto, stated honestly). 5m limited to the 8 liquid names.

- **Cost: 25 bps/side (~0.25%: brokerage ~0.15-0.2% + 0.1% sell tax) = 50 bps round-trip** — far higher than crypto (9 bps) or US (6 bps).

- **Splits:** daily IS<2021-01-01 / OOS 2021+; intraday IS<2025-03-01 / OOS after. All honesty controls kept: no-look-ahead, drift-matched random-entry benchmark (same direction+duration, 400 draws, cost-symmetric so it isolates gross timing), n>=30, gross+net. Trades pooled across names per setup. Full data: `vn_results.csv`.

### Results (pooled across VN30 names) — gross / net bps/trade, drift-pctile

| tf | setup | seg | n | gross bps | net bps | PF | drift-pct |
|---|---|---|---:|---:|---:|---:|---:|
| 1d | brooks_breakout_pb | IS | 633 | 46.0 | **-4.0** | 0.98 | 56 |
| 1d | brooks_breakout_pb | OOS | 491 | 38.6 | **-11.4** | 0.95 | 59 |
| 1d | brooks_h2l2 | IS | 480 | 55.4 | **5.4** | 1.02 | 59 |
| 1d | brooks_h2l2 | OOS | 374 | 6.2 | **-43.8** | 0.81 | 48 |
| 1d | brooks_range_fade | IS | 32 | -30.4 | **-80.4** | 0.67 | 43 |
| 1d | brooks_wedge_rev | IS | 143 | -65.7 | **-115.7** | 0.55 | 45 |
| 1d | brooks_wedge_rev | OOS | 108 | -40.3 | **-90.3** | 0.63 | 44 |
| 1h | brooks_breakout_pb | IS | 390 | 3.6 | **-46.4** | 0.54 | 48 |
| 1h | brooks_breakout_pb | OOS | 497 | 14.0 | **-36.0** | 0.71 | 50 |
| 1h | brooks_h2l2 | IS | 348 | 0.8 | **-49.2** | 0.52 | 45 |
| 1h | brooks_h2l2 | OOS | 434 | 27.3 | **-22.7** | 0.82 | 57 |
| 1h | brooks_range_fade | IS | 50 | -38.4 | **-88.3** | 0.26 | 35 |
| 1h | brooks_wedge_rev | IS | 85 | 11.9 | **-38.1** | 0.59 | 58 |
| 1h | brooks_wedge_rev | OOS | 92 | -5.6 | **-55.6** | 0.60 | 44 |
| 1h | volman_bb | IS | 147 | 23.2 | **-26.8** | 0.83 | 54 |
| 1h | volman_bb | OOS | 127 | 72.9 | **22.9** | 1.14 | 58 |
| 1h | volman_pbpb | IS | 526 | -9.0 | **-59.0** | 0.50 | 41 |
| 1h | volman_pbpb | OOS | 641 | 17.6 | **-32.4** | 0.77 | 56 |
| 15m | brooks_breakout_pb | IS | 990 | 9.4 | **-40.6** | 0.40 | 61 |
| 15m | brooks_breakout_pb | OOS | 1115 | 20.4 | **-29.6** | 0.63 | 72 |
| 15m | brooks_h2l2 | IS | 1102 | 8.5 | **-41.5** | 0.42 | 63 |
| 15m | brooks_h2l2 | OOS | 1109 | 11.6 | **-38.4** | 0.56 | 58 |
| 15m | brooks_range_fade | IS | 193 | 0.2 | **-49.8** | 0.33 | 50 |
| 15m | brooks_range_fade | OOS | 141 | 7.4 | **-42.6** | 0.45 | 53 |
| 15m | brooks_wedge_rev | IS | 361 | 10.3 | **-39.6** | 0.37 | 60 |
| 15m | brooks_wedge_rev | OOS | 349 | 13.7 | **-36.3** | 0.57 | 58 |
| 15m | volman_bb | IS | 684 | 11.8 | **-38.2** | 0.61 | 58 |
| 15m | volman_bb | OOS | 619 | 12.3 | **-37.7** | 0.71 | 54 |
| 15m | volman_dd | IS | 181 | 3.9 | **-46.1** | 0.06 | 56 |
| 15m | volman_dd | OOS | 95 | 1.6 | **-48.4** | 0.13 | 53 |
| 15m | volman_irb | IS | 79 | 38.4 | **-11.7** | 0.81 | 64 |
| 15m | volman_irb | OOS | 83 | -1.4 | **-51.4** | 0.46 | 54 |
| 15m | volman_pbpb | IS | 1384 | 10.6 | **-39.5** | 0.44 | 69 |
| 15m | volman_pbpb | OOS | 1566 | 21.4 | **-28.6** | 0.66 | 74 |
| 5m | brooks_breakout_pb | IS | 1142 | 10.6 | **-39.4** | 0.25 | 94 * |
| 5m | brooks_breakout_pb | OOS | 1062 | 11.6 | **-38.5** | 0.36 | 83 * |
| 5m | brooks_h2l2 | IS | 812 | 5.5 | **-44.5** | 0.19 | 77 * |
| 5m | brooks_h2l2 | OOS | 838 | 10.7 | **-39.4** | 0.32 | 78 * |
| 5m | brooks_range_fade | IS | 260 | 7.4 | **-42.6** | 0.14 | 68 |
| 5m | brooks_range_fade | OOS | 229 | 14.6 | **-35.4** | 0.31 | 72 |
| 5m | brooks_wedge_rev | IS | 412 | 5.8 | **-44.2** | 0.16 | 70 |
| 5m | brooks_wedge_rev | OOS | 317 | 7.5 | **-42.5** | 0.28 | 68 |
| 5m | volman_bb | IS | 702 | 14.1 | **-35.9** | 0.40 | 82 * |
| 5m | volman_bb | OOS | 803 | 15.6 | **-34.4** | 0.52 | 78 * |
| 5m | volman_dd | IS | 166 | 5.5 | **-44.5** | 0.01 | 76 * |
| 5m | volman_dd | OOS | 73 | 5.3 | **-44.7** | 0.01 | 61 |
| 5m | volman_irb | IS | 139 | 2.7 | **-47.3** | 0.22 | 55 |
| 5m | volman_irb | OOS | 156 | 13.5 | **-36.5** | 0.43 | 59 |
| 5m | volman_pbpb | IS | 1319 | 9.1 | **-40.9** | 0.23 | 89 * |
| 5m | volman_pbpb | OOS | 1213 | 12.9 | **-37.1** | 0.40 | 84 * |

*(\* = gross>0 and beats >=75% of random same-direction/duration entries. Cells with n<30 omitted.)*

### Verdict — NET null confirmed on a 3rd market, but with a real GROSS signal on 5m

**No tradeable edge: not one setup is net-positive on n>=30 in BOTH IS and OOS, and none clears drift-pct>=90 in both.** VN's 50 bps round-trip cost buries everything by 30-50 bps/trade.

**But — and this differs from crypto — VN carries a real GROSS directional signal at the 5-minute scale.** Four continuation setups beat the drift-matched random benchmark on gross in *both* segments:

- `brooks_breakout_pb` 5m: gross +10.6 (IS) / +11.6 (OOS) bps, drift-pct **94 / 83**
- `volman_pbpb` 5m: gross +9.1 / +12.9, drift-pct **89 / 84**
- `volman_bb` 5m: gross +14.1 / +15.6, drift-pct **82 / 78**
- `brooks_h2l2` 5m: gross +5.5 / +10.7, drift-pct **77 / 78**

These entries carry genuine short-horizon timing information (VN is a less-efficient retail market where intraday momentum/continuation persists) — something the **crypto** test did NOT show (there gross was ~0, zero-info). So the VN null is a **cost null, not a signal null**.

**The gross signal is an order of magnitude too small to trade, though.** Break-even cost for these 5m setups is ~**4-7 bps/side**; VN's realistic cost is 15-25 bps/side. Cost sensitivity (5m breakout_pb, gross ~11 bps): net = **-19 bps @0.15%/side, -39 @0.25%, -59 @0.35%** — negative at *every* plausible VN cost, and still negative even at an unrealistically low 0.10%/side. Daily shows large gross (h2l2/breakout +38..+55 bps) but drift-pct only 48-59 — that gross is just multi-day drift random entries also capture, **not** timing skill; and it flips net-negative OOS anyway.

**Bottom line across all three independent markets (crypto, US, VN):** mechanical price-action produces **no net tradeable edge** anywhere. The one honest nuance VN adds: at the 5-minute scale in a less-efficient market these patterns *do* beat random entries on gross (real but tiny timing information), yet that edge is a fraction of the transaction cost, so it is not tradeable. Null confirmed. Built from scratch, no team code (`run_vn.py`).
