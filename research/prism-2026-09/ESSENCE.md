# ESSENCE — PRISM (Wyckoff + Auction Market Theory + VSA), prism-tape.pages.dev

Written after reading all 16 chapters (00-introduction … 12-limits, appendices A/B, index), before
any code. Every rule is quoted; every fuzzy rule has a stated numeric reading marked **[param]**
(tested ± in PREREG). Where the book gives no number the most literal reading is taken and declared.

## 0. ESSENCE GATE — violate one of these and it is no longer PRISM

1. **Reading order is fixed and top-down**: Migration (condition) → Structure (location) →
   Intensity (confirmation, *only at the chosen level*) → Rhythm (direction filter) → Stochastic
   (timing, last, may never reverse). "Move from slow, broad context down to fast, local signals"
   (11.1). "No axis independently creates a signal" (1.5).
2. **The phase is named on the DAILY chart only.** "Name the phase on only one timeframe. Use the
   daily chart for that. Then move down to a smaller timeframe to find an entry, but read only
   location and confirmation. Do not name the phase again on the smaller timeframe" (11.3).
   Stochastic is read "on the same timeframe you use to call the phase" (7.2).
3. **Volume is the evidence.** Intensity (effort vs result, relative to the symbol's own robust
   baseline) and Migration's *time-based money flow* are the deciding axes; "Time-based money flow
   matters more than every other row" (10). A port that drops the volume-based parts is not PRISM.
4. **The entry is the quiet candle at the end of a with-trend retracement, at the Dragon, at an
   old node** — not a breakout, not a bottom-pick. "Do not catch the bottom" (8.1); "Sell weak
   rallies; do not catch bottoms" (8.5).
5. **The book gives NO profit target.** "There is no profit target here. PRISM does not provide
   price targets" (11.2). Exits are the structural stop and the *invalidation* of the thesis.
   Any target-based exit is a sensitivity, not the book.
6. **Silence is a state.** When the profile is warming up, the Value Area sample is thin, or
   volume is untrustworthy, the tool refuses to speak and so must the model (12.2, 12.4).

## 1. The five axes (what is computed, and the book's words)

### P — Price (the ruler; ch. 2)
Volume-at-price from OHLCV: "The candle body is therefore distributed uniformly across Price. The
portions that extend beyond the body … are treated as less recorded the farther they are from the
body" (2.3). **Reading**: body weight uniform; each wick's weight tapers linearly to zero at the
extreme (wick total = half the density of the body per unit price). "Only closed candles are
included" (2.6). "The grid is anchored to absolute Price" (2.7) → bins are fixed in **log-price**,
step **[param] 1.0% (1d) / 0.5% (4h)** — the book wants a slow volatility-adapted width; a fixed
log step is the stable, non-repainting approximation (declared deviation).

### R — Rhythm: the Sonic R ribbon (ch. 3)
"Dragon is a short-term EMA zone, formed by an upper and lower boundary" (3.1); "Slower EMAs are
thresholds for medium- and long-term horizons". **The book never states the periods.** Sonic R
convention (public system the ribbon is named after): **Dragon = EMA34(high)/EMA34(low), medium =
EMA89(close), long = EMA200(close) [param]**; sensitivity (21/55/144).
- Swing segmentation: "An impulse begins when Price leaves Dragon and ends at the furthest extreme
  before the next touch of Dragon. A retracement is the journey from that extreme back to Dragon
  … Even a light touch of Dragon's edge counts as a touch" (3.4). **Reading (long side)**: touch =
  `low ≤ dragon_hi`; impulse = bars after a touch with `close > dragon_hi`; extreme = max high
  since that touch; retracement = bars from the extreme to the next touch.
- Markup health: "Price above Dragon, Dragon above slower EMAs, and the entire ribbon pointing
  upward. Retracements usually stop at Dragon" (3.5). **Reading**: `EMA34c > EMA89 > EMA200`,
  `EMA89` rising over 10 bars **[param]**, `close ≥ EMA89` (medium threshold not lost: "When Price
  loses and cannot hold the medium-term threshold, the trader should stop reading it as a healthy
  trend" 3.2).
- Retracement quality: "A bright bearish candle with genuine commitment indicates this is no
  longer a healthy retracement" (3.5) → no bearish Harmony candle inside the retracement leg.
- Aging: "When impulses contract while countertrend swings deepen, the trend is often aging" (3.4);
  11.2 "Reduce size before invalidation: Successive impulses weaken or successive retracements
  deepen" → filter F3 (§4).
- Blind spot: "The Ribbon does not know whether the market is trending. In balance, it produces
  very convincing-looking noise" (3.6) → the ribbon is consulted only after Migration says trend.

### I — Intensity: VSA (ch. 4)
"Volume is effort. Spread is result. Close shows which side retained the initiative" (4.1). Three
families: **Harmony** (effort with result), **Absorption** ("large effort but blocked result"),
**Dead** ("no meaningful activity"). Baseline: "how abnormal is this candle relative to that
symbol's own familiar behavior … recent enough to recognize the current regime, but long enough
that one candle cannot distort it. PRISM uses a robust measurement" (4.2). **Reading**: rolling
**median/MAD over 50 bars [param]** (sensitivity 30/100) of volume and of spread (high−low), each
as a z-score `(x − med)/(1.4826·MAD)`; MAD floored at 10% of the median (the "anti-false-alarm
mechanism … during excessively quiet market periods", 4.2).
- Harmony: `vz ≥ 1 ∧ sz ≥ 1` **[param]**; bullish if close in upper half of range, bearish if lower.
- Absorption: `vz ≥ 2 ∧ sz ≤ 0.5` **[param]** ("exceptionally high Volume but only an ordinary
  Spread can still be Absorption", 4.4; "inherently rare").
- Dead: `vz ≤ −0.5 ∧ sz ≤ −0.5`; **quiet** (the entry family "Dead or a very faint" candle, 4.6):
  `vz ≤ 0 ∧ sz ≤ 0` and not Harmony/Absorption **[param]** (sensitivity: strict Dead).
- Color: "A Close near the candle's upper portion has a bullish bias; … lower portion has a
  bearish bias" (4.5) → close position `(close−low)/(high−low) ≥ 0.5`.
- Stopping Volume: "Bright candle with strongly recovered Close, near a low after Markdown" (4.6)
  → `vz ≥ 1.5`, opened in upper half & sold deep, close position ≥ 0.5, price stretched below
  Dragon. Upthrust: "Bright bearish candle or Absorption, breaks range resistance then is pulled
  back down". Spring (9.1): "Price breaks below the range low then quickly reclaims it".
- No Supply = quiet falling candle "in an uptrend retracement"; No Demand = quiet rising candle
  "in a downtrend rally" (4.6 table) — location-dependent, never printed alone.
- Baseline lag: "After a Selling Climax, Buying Climax, or news-driven gap … candles can appear
  brighter than their true strength" (4.3) → filter F2 (§4).

### S — Structure: histogram (ch. 5)
"The histogram … looks at a recent slice of history" (5.1) → **lookback 120 bars [param]**
(sensitivity 60/250). "A node is always relative … whether that level stands out against its own
neighboring Price area" (5.2); "PRISM compares a node to its own neighboring area while removing
the node's core from the comparison background" (2.9). **Reading**: background(i) = mean of bins
`[i−8, i−2] ∪ [i+2, i+8]` **[param]**; **Time node (HVN)** if `vol_i ≥ 1.5 × background` and local
max within ±2; contiguous nodes form a **zone** ("Multiple adjacent nodes form a zone bracket",
5.5); **Thin/LVN** if `vol_i ≤ 0.3 × background`; **Time peak** = POC. Retracement depth by
structure (5.10 Markup): "Stopping above the old node is very strong. Touching the edge of the old
node and bouncing is the normal state … Passing through the old node and reaching deeply into the
preceding node is a structural failure" → entry requires the retracement to stop at/above the
upper edge of the nearest node below (touch tolerance 0.5 ATR) and not to have traded below its
lower edge. "If the thesis requires the old node to support Price, placing the stop below that
node has a clear behavioral basis" (5.10).

### M — Migration: Value Area (ch. 6)
"Each cycle is drawn with VAH at the top, VAL at the bottom, and POC in the middle … This chapter
uses calendar cycles suited to a daily chart" (6.1) → **cycle = calendar month on 1d [param]**
(sensitivity: 2-week cycles); Value Area = **70%** of cycle volume around POC (standard Market
Profile; the book says only "Value Area"). Read from the **last completed cycles only**: "The
dashboard reads only completed cycles" (6.4). A cycle with < 15 daily bars is "dotted" (thin) →
no reading (12.2).
- Six relationships (6.5): higher / lower / overlapping-to-higher / overlapping-to-lower / inside /
  outside, computed on consecutive VA bands exactly as the table defines them. "A nearly identical
  state is an extreme case of overlapping" → overlap with |displacement| < 0.15 band-widths is
  flat **[param]**.
- Sequence (6.6): Markup = "Overlapping to higher progressing to higher" → last **2** completed
  relations both up **[param]**; Markdown mirror; Accumulation / Re-accumulation / Distribution /
  Re-distribution = value flat ("Repeated overlapping and inside") with money flow deciding.
- **Time-based money flow** (6.4, "the dashboard's most important line"): "does Volume
  predominantly occur during sessions pushing up or sessions pushing down?"; 6.7: "Money flow uses
  only sessions with a clear direction. Inside and outside sessions are not forcibly assigned".
  **Reading**: session up if `high > prev high ∧ low ≥ prev low`, down mirror; flow =
  `(V_up − V_down)/(V_up + V_down)` over the cycle; leaning = mean of the last 2 completed cycles
  beyond ±0.05 **[param]**.
- Price expansion direction = `(n_up − n_down)/(n_up + n_down)`. "When the two have opposite
  signs, treat the disagreement as a signal to stop and read carefully, not as a signal to
  classify hastily" (6.4) and 10: "If price rotation and time-based money flow point in opposite
  directions … classification itself is no longer useful" → phase = NA.
- Running band (6.8): "A healthy retracement needs POC not to decline with Price" → running-cycle
  POC ≥ previous completed cycle's VAL at the entry bar **[param reading]**.
- Brightness (6.2): cycle volume vs median of the previous 6 cycles (reported, not gated).

### Stochastic — "not part of PRISM" (ch. 7)
"Choose a slow version, keep the settings consistent, and do not optimize them" (7.2) → **slow
stochastic 14,3,3 [param]** on the phase timeframe (daily). Uses: range shift / embedded /
divergence at range edges. For the with-trend entry: "An entry is worth considering only when a
pullback touches the Dragon, produces a Dead bar, and Stochastic still holds the uptrend floor"
(7.5). **Reading**: floor of the current retracement (min %D since the impulse extreme) ≥ floor
of the previous retracement − 10 points, and %D ≥ 20 (not in the low zone) **[param]**. Mirror for
Markdown (ceiling ≤ previous + 10, %D ≤ 80). "Stochastic is not allowed to reverse the conclusion
of the other axes" (7.1) → it is a gate only, never a trigger.

## 2. The six phases (ch. 6.6 table + ch. 3.5 + ch. 8) — daily, causal

| phase | Value (2 relations) | money flow | ribbon (daily) |
|---|---|---|---|
| Markup | both up | ≥ −0.05 (not down) | EMA34c > EMA89 > EMA200, EMA89 rising, close ≥ EMA89 |
| Markdown | both down | ≤ +0.05 | mirror |
| Accumulation | flat | up | close < EMA200 ("Price remains below the ribbon", 8.1) |
| Re-distribution | flat | down | close < EMA200 and close < EMA89 ("range below the medium-term trend line", 8.6) |
| Distribution | flat | down | close > EMA200 ("still above longer-term trend lines", 8.4) |
| Re-accumulation | flat | up | close > EMA200 and close ≥ EMA89, EMA89 rising ("range lies above the medium-term trend line", 8.3) |
| NA (balance / contradiction / silence) | anything else, or price-expansion sign ≠ money-flow sign, or thin cycle | | |

"A phase name can only be assigned with confidence after the Structure is complete" (12.5) — the
classifier only ever uses completed cycles and closed bars; it is a running probability, not a
label, and the model prints it as such.

## 3. Entries, stops, invalidation (ch. 11.2 verbatim → rule)

**Markup (L1 long).** "Entry trigger: A quiet candle at the end of the retracement, at the Dragon
or the price region used by the previous pullback as support. The preceding impulse must show
clear bullish Harmony." 8.2: "Entry: the final Dead bar of the pullback at the Dragon, close to an
old node edge, while value holds steady and Stochastic still shows an upward range shift. This is
where all five axes tell one story."
→ at bar t (signal TF): (M) daily phase = Markup; (S) nearest node below: retracement low ≥ node
lower edge and low_t ≤ node upper edge + 0.5 ATR; (I) bar t is *quiet* (No Supply) and the
preceding impulse contains ≥ 1 bullish Harmony bar; (R) `low_t ≤ dragon_hi`, `close_t ≥ dragon_lo`
(touch, zone held) and no bearish Harmony in the retracement; (M running) running POC ≥ prev VAL;
(Stoch) floor holds. "Stop: Below the structural level just used as support" → `SL = min(low,
last 10 bars) − 0.35 ATR` (the retracement low; the node edge is inside it — see PREREG §3).
"Invalidation: Price breaks this level and then continues through a lower level … Money flow
turning toward selling while value still appears to rise is also invalidation." → exit E1.
**Markdown (L1 short)**: "The final candle of a fading bounce at the Dragon, below a Single print
or an old structural boundary. A Dead candle or a very quiet bullish candle is an ideal case."
Mirror of the above; "Stop: Above the structural level just used as resistance."

**Re-accumulation (L2 long).** "Entry trigger: Like Accumulation, but with smaller size … Stop:
Below the range low." 8.3: "Rising bars are brighter, falling bars are dimmer, and Absorption
concentrates low in the range"; "Time peak is low in the new range"; 4.8: "Dead low tests".
→ daily phase = Re-accumulation; 40-bar range **[param]**; bar t quiet with low in the lower
quarter of the range and close ≥ range low; POC of the profile in the lower half of the range;
brightest bar of the range bullish; no Absorption bar in the upper half; SL = range low − 0.35 ATR.
Mirror: Re-distribution short (8.6).

**By event (L3, ch. 9)** — two tradeable triggers ("LPS … is usually the best risk-reward entry in
the structure"; "Test of Spring: A Dead candle at or above the Spring, with a narrow body and
drying volume … must hold above the Spring low and be quieter than the Spring"):
(a) Test of Spring: spring bar s ∈ [t−5, t−1]: `low_s < range_low`, `close_s > range_low`; test t:
quiet, `low_t > low_s`, `vol_t < vol_s`, `close_t > range_low`; SL = spring low − 0.35 ATR.
(b) LPS after SOS: SOS bar s ∈ [t−10, t−1]: bullish Harmony closing above the 40-bar range high
("Strong bullish Harmony, an expanded body closing near its high, breaking through AR"); LPS t:
quiet, `low_t ≤ range_high + 0.5 ATR`, `close_t ≥ range_high − 0.5 ATR` ("A Dead candle at the
upper edge of the old range"); SL = min(low since s) − 0.35 ATR. Phase ∈ {Accumulation,
Re-accumulation}. Mirror: UT-test / LPSY after SOW in {Distribution, Re-distribution}.
"Do not require a UTAD, as many distributions do not have that event" (11.2) → no UTAD gate.

**No target.** Primary exit = stop + invalidation: close beyond the medium threshold (EMA89 of the
signal TF; 3.2) or daily money flow turning against (11.2), 250-bar cap. "The closest reference is
an unfilled gap on the opposite side" — perps have no session gaps → not applicable.

## 4. Chapter 12 "Blind spots" → hard FILTERS (do-not-trade), tested ON vs OFF

- **F1 silence** (12.2 "Profile: warming up … A dotted Value Area means the sample is too thin"):
  no signal until 250 bars of history, ≥ 2 completed non-thin cycles, and the VSA baseline is
  defined; a thin latest cycle (< 15 daily bars) → phase NA. Also (12.2) "the dashboard may
  correctly go silent when volatility erupts": latest completed cycle's range > 3× the median of
  the previous 6 → NA **[param]**.
- **F2 baseline lag** (4.3, 12.3 "VSA can adapt slowly after a volatility regime change"): no
  entry within 10 bars **[param]** after a climax bar (`vz ≥ 4`).
- **F3 aging trend** (3.4, 11.2 "Reduce size before invalidation"): skip when the latest impulse's
  max stretch from the Dragon (in ATR) is smaller than the previous impulse's AND the latest
  retracement is deeper (in ATR below dragon_hi) than the previous.
- **F4 contradiction** (10 "stop classifying"; 6.4): price-expansion sign opposite to money-flow
  sign in the latest completed cycle → phase NA (built into §2).
- **F5 input data** (12.4 "if a symbol's volume is poor, most of this book cannot be used"): bars
  with zero volume or an undefined MAD baseline are non-events; wash trading is *undetectable
  from inside the tool* — declared, not filtered.
- Not encodable: relative strength vs sector, news/macro, wave-volume, cross-TF shape comparison
  (12.1) — listed in FINDINGS' faithfulness audit.

## 5. What cannot be made faithful (declared up front)
- "the **final** Dead bar of the pullback" is only knowable ex-post; the model fires on the first
  quiet bar that satisfies all axes at the Dragon (the next bar could be quieter). Faithful
  alternative would need one bar of look-ahead.
- Book bands are calendar-anchored; a cycle split across a calendar boundary "blend[s] different
  stories" (6.9) — accepted as the book's own limitation.
- The indicator's exact thresholds (brightness grades, rail glyph rules, veto gate, signed-volume
  stubs, single print, revisited, saddle) are not in the text; signed volume / rail / saddle /
  gaps are **not built** (they are context, not entry conditions in ch. 11).

> **Post-code addendum (see `DISCLOSURES.md` D1).** §3's L1 reading "`bars_since_touch = 0`" was
> replaced before any return number by the book's own wording — "Price touching the zone as a
> state, not an exact point" (3.1): every bar from the touch until price leaves the Dragon again is
> "at the Dragon" and may carry the quiet candle.
