# Wyckoff → michu models — reading notes + model design

Source: Rubén Villahermosa. READING ORDER (user-confirmed): **TẬP 1 = "The Wyckoff Methodology in Depth" 2nd ed
(276p, file 2-...) — foundational, READ FIRST**; then **TẬP 2 = "Wyckoff 2.0: Structures, Volume Profile & Order
Flow" (342p, file 1-...) — advanced**. (Author confirms Wyckoff 2.0 continues / assumes Methodology in Depth.)
Reading carefully, in order, with charts.
Goal: extract HIGH-SELECTIVITY mechanizable setups → Strategy classes → backtest via production engine
(run_from_config) → #026 battery + deflated-Sharpe (gate DSR>0.95). Honest caveat: mechanizing structure+volume
risks the SMC overtrade trap — gate hard.

## ⚠️ PROJECT-CRITICAL CAVEAT (author's own, Book2 p3)
Wyckoff is "best suited to CENTRALIZED markets such as stocks and futures where the VOLUME is GENUINE and
representative; as well as assets sufficiently LIQUID to prevent manipulation maneuvers." → For michu (Hyperliquid
perps): HL volume is venue-local (not consolidated), and crypto is manipulable. **Volume-based Wyckoff signals may
be weaker/noisier on HL than on stocks/futures.** Must validate volume quality first; consider using HL volume +
maybe funding/OI as the "effort" proxy. Book2 Part9 has a BITCOIN ($BTCUSDT) case study (p248) — read it for the
author's own crypto application.

## Book 2 structure (the methodology — read this first)
- Part 1: How markets move — waves (fractal), price cycle, trends, ranges.
- Part 2: THREE FUNDAMENTAL LAWS — (a) Supply & Demand (true driver), (b) Cause & Effect (a move/effect needs a
  prior built-up cause; quantified via Point&Figure count), (c) Effort vs Result (price vs volume: harmony or
  divergence).
- Part 3: Accumulation & Distribution processes (strong vs weak hands; manipulation; re-accumulation/redistribution).
- Part 4: EVENTS (the mechanizable core) — 1 Preliminary stop (PS/PSY), 2 Climax (SC/BC), 3 Reaction (AR),
  4 Test (Secondary Test), 5 FALSE BREAKOUT (Spring/Shakeout, UTAD), 6 Breakout (SOS/SOW), 7 Confirmation (LPS/LPSY).
- Part 5: PHASES — A stop prior trend / B build cause / C test (spring/UTAD) / D trend within range / E trend outside.
- Part 6: Structures (horizontal accumulation/distribution schematics).
- Part 7: advanced reasoning. Part 8: TRADING APPROACH (entries in Phase C/D/E, SL, TP, management). Part 9: case studies.

## Reading log
### Book2 Intro + Part1 (pp.1-10 read)
- Thesis: trade ALONGSIDE well-informed/large traders ("composite operator") by reading their footprints in PRICE
  + VOLUME. Markets = continuous supply/demand auction; large traders leave imprints.
- Three advanced TA lenses: Price Action, Volume-Spread-Analysis (VSA), Wyckoff. This book = Wyckoff.
- Universal across markets/timeframes BUT see the genuine-volume caveat above.
- **Waves (Part1):** price moves in fractal waves of unequal duration/size, not straight lines. Compare wave
  duration/speed/scope (up-waves vs down-waves) → judge relative strength of buyers vs sellers → infer trend.
  Mechanization seed: a "relative-strength-of-waves" feature (up-wave range/vol vs down-wave range/vol within a range).

## Book 1 (Wyckoff 2.0) — READING FIRST per user. Structure + michu-mechanization map
PREFACE: explicitly a CONTINUATION of Book2; assumes Book2's events/phases/laws are known (author recommends
Book2 first — I'm reading Book1 first per user, will cross-ref Book2's event/phase list which I already have).
The thesis of Book1: fuse classic Wyckoff LOGIC (structures) with the OBJECTIVITY of Volume Profile + Order Flow.
- PART 1 Advanced concepts: 1.1 labels (don't label robotically — the ACTION AS A WHOLE matters, not exact event
  tags), 1.2 price vs volume, 1.3 advanced charts (tick/volume/range bars), 1.4 accumulation-or-failed-distribution,
  1.5 STRUCTURAL FAILURE (weakness/strength), 1.6 SHORTENING OF THE THRUST (SOT), 1.7 sloping/unusual structures.
- PART 2 FAQs: lines, label changes, accumulation-vs-distribution discrimination, "analyze a chart from 0", controller.
- PART 3 Trading ecosystem: participants, algo/HFT, OTC, dark pools, random-vs-deterministic, adaptive-markets-hypothesis.
- PART 4 IMPORTANCE OF VOLUME: Auction Market Theory, supply/demand, BID/ASK/spread/liquidity, order types, volume
  tools (order book, tape, FOOTPRINT, DELTA), the "Order Flow Problem" (price-divergence, delta-divergence).
- PART 5 VOLUME PROFILE: composition, profile types, vertical-vs-horizontal volume, VP-vs-Market-Profile, P-shape /
  b-shape profiles, uses (identify structures, market bias, trend health, VPOC MIGRATION, position mgmt), and
  **5.8 TRADING PRINCIPLES WITH VALUE AREAS: range / REVERSION / continuation / failed-reversion** (objective levels).
- PART 6 ORDER FLOW: footprint reading, IMBALANCES, turning patterns (bearish=buying-absorption+initiative-selling;
  bullish=selling-absorption+initiative-buying), continuation, fractality.
- PART 7 WYCKOFF 2.0: context analysis (range/trend), trading zones & levels, scenario planning, entry/SL/TP.
- PART 8 case studies (forex $6E/$6B, $ES).

### michu-mechanization map (what's feasible with OUR data vs not)
michu data available: OHLCV (Binance + HL), funding, OI. NO native L2 order book / tick / footprint / delta on HL yet.
- ✅ **VOLUME PROFILE levels** (Part5) — VPOC, VAH/VAL/Value-Area computable from candle volume distributed over price
  (approx; better with trades). OBJECTIVE levels → mechanizable. Setups: value-area REVERSION (fade VAH/VAL→POC),
  range-edge, POC-migration trend health. THIS is the most promising michu-feasible Wyckoff-2.0 contribution.
- ✅ **SOT — Shortening of the Thrust** (1.6) — decreasing successive wave amplitude = momentum exhaustion → reversal
  filter. Pure OHLC, mechanizable.
- ✅ **Structural failure** (1.5) — failed breakout above/below range (weakness/strength) = the spring/UTAD family.
- ⚠️ **ORDER FLOW / footprint / delta / imbalances** (Part6, Part4 tools) — NEEDS L2/tick/bid-ask data michu lacks on
  HL. NOT feasible now without an order-flow data feed. Flag as a data-gap (could approximate delta from HL trades
  if we ingest the trades stream; defer). Don't build order-flow models until data exists.
- Note (1.1): author warns against robotic exact-event labeling — reinforces our "heavy-confluence, action-as-whole"
  selectivity discipline (matches why candlestick worked and mechanical SMC failed).

## Candidate mechanizable setups (to refine as I read deeper)
1. **Spring + Test (Phase C long)** — false breakdown below a trading-range low (Spring) then a higher-low Test on
   lower volume → long. The heavy-confluence reversal-at-level family (same DNA as the validated candlestick edge).
2. **UTAD + Test (Phase C short)** — false breakout above range high then failure → short.
3. **SOS/LPS continuation (Phase D long)** — breakout of range on strength (wide spread + vol) then Last Point of
   Support pullback → long toward range-external target (cause = range width, P&F count).
4. (mirror) **SOW/LPSY (Phase D short)**.
Selectivity levers (the edge per prior research): require the FULL sequence (range built → climax → AR → spring/UTAD
→ test on lower vol) + effort/result volume confirmation + HTF context — NOT a bare breakout.

### Book "tập 1" (Methodology in Depth) — reading log pp.11-23
- **Price cycle:** accumulation → uptrend → distribution → downtrend (+ re-accumulation / redistribution pauses).
  Professionals accumulate at lows AFTER verifying "path of least resistance" via repeated TEST maneuvers (no
  floating supply left) → then mark up. Distribute at highs → mark down. Multi-TF: small structures depend on large.
  → michu: the "context/phase" = HTF regime filter (which the validated candlestick already uses via 1h-trend).
- **Trends:** impulses + corrections; uptrend=HH/HL, downtrend=LH/LL, sideways=range. 3 durations = position/swing/day.
- **Ranges:** market spends MOST time ranging; accumulation/distribution happen in ranges; cause∝time-in-range
  (bigger base → bigger move = the law of cause & effect, P&F count). Random ranges (no pro interest) → IGNORE.
  Breakout only valid once a real supply/demand imbalance is generated. → michu: range-detection + range-width as a
  target/cause proxy; filter out "random" (low-conviction) ranges.
- **Law of Supply & Demand (Part2):** always equal #buyers/#sellers. KEY distinction: LIMIT orders = passive (BID=demand,
  ASK=supply) → can STOP a move, can't generate it; MARKET orders = aggressive INITIATIVE → generate moves. Price rises
  when buyers consume all ASK (or short-stops fire); falls when sellers consume BID (or long-stops fire).
  - **Absorption** = large LIMIT orders blocking an aggressive move → high effort (volume) but no price progress.
  - **Lack of interest** = absence of one side eases the move.
  → michu MECHANIZATION HOOK: the order-book (limit/market) layer needs L2 data we lack — BUT its OBSERVABLE
  CONSEQUENCE is "effort vs result": a high-VOLUME bar with SMALL range / no follow-through at a level = ABSORPTION.
  This is computable from OHLCV (volume vs |close-open| / range / next-bar follow-through). This = the single most
  promising michu-feasible Wyckoff feature (effort-vs-result divergence at structural levels). Refine when I reach
  the Effort-vs-Result law + the Events (climax/test/spring).

## VALIDATION GUARDS for Wyckoff models (QA forward-guard, adopt BEFORE building)
1. DSR honest: N = the FULL Wyckoff config-grid (every setup/param/filter/universe/tf tried), variance from the
   full grid — never plateau-subset, never N=1. (The candlestick lesson: plateau-only variance inflated DSR 0.92→true 0.06.)
2. META multiple-testing: candlestick → xs_momentum → Wyckoff is itself a selection layer → a Wyckoff "winner"
   needs EXTRA confirmation beyond in-sample DSR: a separate held-out OOS window + regime-split. Keep a true holdout.
3. Full #026 bar: DSR>0.95 strict + parameter-plateau + WF-OOS≥0.5×IS + bootstrap remove-top-K + cost-robust +
   HL-revalidate + MIN 100-200 trades. The per-trade Sharpe must clearly EXCEED SR0 (the hurdle), not just PSR(>0).

### Methodology in Depth pp.24-37 — Cause&Effect + EFFORT vs RESULT (the mechanizable core)
**Law of Cause & Effect (pp.25-30):** cause is BUILT during sideways ranges; effect (trend) is PROPORTIONAL to the
cause. Quantify via Point&Figure horizontal count (columns in range × box value, projected from LPS/LPSY); author
admits P&F is subjective → prefers VOLUME PROFILE (objective) for targets. Not all ranges have a cause (random ones).
- 4 reversal shapes at a level (fractal, mechanizable): **Climax** (powerful reversal after last impulse), **Double**
  (double top/bottom — new high/low at same level then reverses), **Pullback** (fails to reach prior high/low),
  **Trap** (exceeds prior high/low by ≤20% then reverses = the false-breakout/spring/UTAD).

**Law of EFFORT vs RESULT (pp.31-37) — effort=VOLUME, result=price(range/progress). Harmony→continuation,
Divergence→reversal/weakness.** This is the single most directly mechanizable Wyckoff law on OHLCV.
THE ANALYSIS TABLE (p32) — codify this directly as features:
| Context | HARMONY (genuine) | DIVERGENCE (false → reversal) |
| 1 single candle | high vol + WIDE range / low vol + narrow range | high vol + NARROW range (absorption) / low vol + wide range |
| 2 subsequent shift | high-vol candle that DRIVES price its way | high-vol candle that does NOT drive price (stalls) |
| 3 movements | high vol in impulse / low vol in correction | low vol in impulse / high vol in correction |
| 4 by waves (Weis) | rising vol-wave in impulse / falling vol-wave in correction | falling vol-wave in impulse / rising vol-wave in correction |
| 5 at KEY LEVELS | high vol that BREAKS & HOLDS / low vol that doesn't break | high vol that FAILS to hold beyond level / low vol that "breaks" |
→ Row 5 (key levels) IS the spring/UTAD detector via effort-vs-result: price hits level WITH volume but fails to
hold beyond = divergence = reversal. This MECHANIZES + explains the validated candlestick edge (reversal at level +
volume) and is the highest-priority michu Wyckoff feature. Row 1 (high-vol narrow-range = absorption) = secondary
confirm. Row 4 (Weis wave volume: sum signed volume per up/down wave) = a computable wave-strength feature.

### → Concrete michu feature primitives to build (from effort-vs-result)
- `bar_effort_result(c)`: volume z-score vs range z-score → divergence score (high-vol/narrow-range = absorption).
- `level_test(level, dir)`: price pierces level intrabar but closes back inside on high volume = false-break (Trap/Spring/UTAD).
- `weis_wave_volume`: segment swings, sum volume per wave, compare impulse-wave vs correction-wave volume.
- These feed a high-selectivity REVERSAL-AT-LEVEL model (Wyckoff-effort-result) — same DNA as candlestick but with an
  explicit volume-divergence gate; the hypothesis is that the volume-divergence filter LIFTS per-trade Sharpe above
  candlestick's ~0.10 (the only honest path past the DSR hurdle, per QA).

### Build constraints (Core+Data confirmed, no engine change needed)
- volume-by-price: compute from ctx.history()[["high","low","close","volume"]] (bin price × volume) — pure, in-strategy.
- Multi-bar structure: engine keeps ONE strategy instance (can hold state) BUT #001 backtest==live requires
  DETERMINISM → prefer STATELESS rolling-window recompute each bar (restart-safe), no wall-clock/RNG.
- Data ready: HL 4h ≈ 2.3y (cap 5000/tf), 1h ~208d, 1d full(~2023-02). Volume-by-price from OHLCV is enough to start
  (L2/trade-aggressor deferred). Ping Data with final universe+tf to add 4h + backfill.

### Methodology in Depth pp.38-51 — Part 3 Accumulation/Distribution + 🔴 DERIVATIVES CAVEAT
🔴 **CRITICAL michu insight (p39-40):** Wyckoff was built for STOCK markets (LIMITED floating stock → cause =
ABSORPTION of available stock until exhausted). **DERIVATIVES (futures/perps) have UNLIMITED contracts → accumulation/
distribution there are NOT based on stock-absorption but on AGGRESSIVENESS + LACK OF INTEREST on both sides.**
→ michu trades HYPERLIQUID PERPS = derivatives. So the classic "absorb the float" cause-logic is WEAKER on perps;
what DOES transfer is the effort-vs-result / aggressiveness reading. KEY: on derivatives, OPEN INTEREST (contracts
created/destroyed) is the native positioning proxy that replaces "floating stock" — and michu HAS OI data. ⟹ strong
research direction: Wyckoff structure (range + spring/UTAD + effort-result) GATED/confirmed by OI dynamics
(e.g. spring with OI rising = informed accumulation; price up + OI up = genuine; price up + OI down = short-covering/weak).
Also crypto is manipulable (less liquid than S&P) → Wyckoff footprints MAY be present (opportunity) but noisier (risk).

**Accumulation range — mechanizable characteristics (p47):** (a) volume & volatility DECREASE as range develops;
(b) tests at upper range on LOW volume (no selling interest); (c) bearish false breakouts (SPRINGS) to prior lows;
(d) bullish bars WIDER/more fluid than bearish (quality demand); (e) rising highs & lows in the LAST stage before
breakout (buyer control). Distribution = mirror (UTAD = bullish false breakout above resistance).
- **Spring (accumulation) / UTAD (distribution) = false breakout, "triple function":** hit stops of the trapped side,
  induce misinformed traders, profit. THE core reversal trigger. Multiple springs can occur (repeated tests).
- **Path of least resistance:** pros test by pushing the other way; ABSENCE of volume on the test = no interest = ready
  to move (effort-vs-result again). 
- Hardest problem: Re-accumulation vs Distribution (both start after an uptrend) → needs careful price+volume; a known
  failure mode to respect in any mechanization (don't assume a post-uptrend range resolves up).

### Methodology in Depth pp.57-70 — Part 4 EVENTS (the 7-event roadmap = the setup engine)
The full sequence inside an ACCUMULATION (mirror for distribution). Phase tags in []:
1. **Preliminary Support PS** [Phase A] (PSY in distribution) — first FAILED stop of the trend; early warning. On chart
   NOT always wide-range/high-vol: can be narrow-range bars w/ constant high volume, or a single high-vol bar w/ long
   wick = first big-trader entry. Repeated PS ⇒ supply being absorbed; final low may come w/o a volume peak.
2. **Selling Climax SC** [Phase A] (Buying Climax BC) — culmination after prolonged trend; significant volume; large
   traders appear; **defines the range extreme** (SC=support floor, BC=resistance ceiling). Must be confirmed by AR+ST.
   - **Selling/Buying EXHAUSTION** (author's variant): trend can also end WITHOUT climactic volume — via lack of
     interest (narrow range + LOW volume at the last extreme). Two flavors of the same turn = climax(high-vol) vs
     exhaustion(low-vol). → mechanization: detect BOTH (vol-spike reversal OR vol-dryup reversal at extreme).
3. **Automatic Rally AR** [Phase A] (Automatic Reaction) — first strong counter-move; one-sided control → equilibrium;
   AR high + SC low DEFINE the trading range boundaries (objective levels!).
4. **Secondary Test ST** [Phase A→B] — retest of the SC area on LOWER volume + narrower range = decreasing pressure =
   change of character (trend→range).
5. **False breakout = SPRING/Shakeout** [Phase C] (UTAD in distribution) — the key trigger (next read).
6. **Breakout = SOS Sign of Strength** [Phase D] (SOW) — breaks the range on wide spread + volume.
7. **Confirmation = LPS Last Point of Support** [Phase D] (LPSY) — break-and-retest holds → markup [Phase E].

**Phases:** A=stop prior trend (PS/SC/AR/ST) · B=build cause (range, repeated tests) · C=test (Spring/UTAD false break)
· D=trend within range (SOS→LPS) · E=trend outside range (markup/markdown).

### → Refined HIGH-SELECTIVITY tradeable triggers for michu (the 2 cleanest)
- **T1 Spring+Test (Phase C long / UTAD short):** detect a RANGE (Phase B: AR-high..SC-low, low-vol contraction) →
  price makes a FALSE breakdown below range-low (Spring) → closes back inside → confirm with a TEST holding higher on
  LOWER volume → long; SL below spring low; TP = opposite range edge / cause-projection. This is the highest-confluence
  reversal (range + false-break + effort-result volume divergence) — the DNA that made candlestick work, but with an
  explicit STRUCTURE (range) + volume-divergence gate → the hypothesis for a higher per-trade Sharpe.
- **T2 LPS continuation (Phase D long / LPSY short):** after a volume-backed SOS breakout of the range, enter on the
  first higher-low pullback (LPS) that holds the broken edge → trend-follow toward cause target.
- michu derivatives twist: gate both with OI (spring with OI↑ = informed accumulation; SOS with OI↑ = genuine).

### Methodology in Depth pp.71-88 — AR/Reaction + Secondary Test + TEST mechanics (codeable entry-confirm)
- **AR/Automatic Reaction** = first strong counter-move; AR-high + SC-low = OBJECTIVE range boundaries. A LARGE AR
  (vs prior swing size) = greater underlying strength; a weak/short AR = control still with prior side. Reaction starts
  high-vol then volume DECAYS to low = end of move (effort-result again).
- **Secondary Test (ST)** valid when: narrower range + LOWER volume than the climax. ST location reads sentiment:
  mid-range=neutral; upper-third=buyers ahead; below the low=sellers ahead. ST at upper extreme that pokes above then
  re-enters = minor false-break → if holds above = minor SOS (mSOS); ST at lower extreme making lower-low = mSOW.
- **3 places to find a TEST (generic):** (1) **after false breakout = Spring test / Upthrust test** [Phase C] — the
  BEST risk/reward (SL just past structure end, TP = opposite range end); (2) **break-and-retest** [Phase D]; (3) **test
  in the trend** [Phase E]. 
- 🎯 **PRECISE codeable confirm — VSA No Supply / No Demand candlestick:**
  - **No Supply** = a BEARISH candle, NARROW range, volume LOWER than the previous 2 candles → valid test in a BULLISH
    context (use after a Spring / bullish break) → confirms longs. Smaller range = better.
  - **No Demand** = a BULLISH candle, narrow range, volume lower than previous 2 → valid test in a BEARISH context
    (after an Upthrust) → confirms shorts.
  - General valid-test rule: range narrows AND volume < min(vol[-1], vol[-2]). This is a clean, non-discretionary
    entry-confirmation primitive for T1/T2 → `is_no_supply(c) = c.close<c.open and range_z low and c.vol<min(prev2 vol)`.

### Methodology in Depth pp.89-102 — Event 5 SPRING / UTAD (the key trigger — full mechanization detail)
**Why it works:** liquidity zones sit BEYOND support/resistance (stops of trapped side + breakout-entry orders + momentum
bots). The false breakout grabs that liquidity to fuel the real trend → transfer weak→strong hands.
**Pre-conditions to even look for it:** (1) phases developed proportionally; (2) NO prior false-break at the OPPOSITE
extreme; (3) Phase B has lasted proportionally LONGER than Phase A (only then look for the Phase C test). If there was
already a false-break at the other end, a "Spring" here may just be a real bearish breakout → wait for confirmation.

🎯 **SPRING = bearish false break of support (accumulation). 3 TYPES by supply at the break → drives entry rule:**
- **Spring #1 / Terminal Shakeout:** supply in FORCE — volume SPIKE + range EXPANSION + DEEP penetration. Needs strong
  demand to recover (wide up-ranges + high vol). MUST be tested before entry. (highest risk)
- **Spring #2:** MODERATE penetration, vol + range increase, floating supply remains → expect SUCCESSIVE tests before
  entry.
- **Spring #3:** shortage of supply — shallow penetration + DECREASING volume + NARROWING ranges = total lack of
  bearish interest. STRONGEST → buy can be taken IMMEDIATELY (no test needed). ← cleanest mechanizable long.
- **minor Spring:** false break that stays WITHIN range (doesn't exceed support). **Ordinary Shakeout:** strong bearish
  push w/o prior prep, in a re-accumulation (uptrend) context; wide ranges + increased vol.
**Spring TEST (except #3):** valid if narrowing range + DECREASING volume + stays ABOVE the spring low = supply
exhausted → buy. Poor test (still high vol / breaks below) → expect more tests, don't enter.
**UTAD (mirror, distribution Phase C):** bullish false break above resistance, vol moderate/high → short. minor UTAD =
within structure (or label LPSY). May get a Secondary Test after as a Sign of Weakness (urgency).

### → T1 entry-logic CRYSTALLIZED (codeable spec)
1. Detect range [SC/ICE low .. AR/creek high], Phase B duration > Phase A, no opposite-end false-break yet.
2. Spring = bar pierces range-low then closes back inside. CLASSIFY by penetration depth (ATR units) + volume z +
   range z: shallow+low-vol+narrow ⇒ Spring#3 (enter immediately); else require a No-Supply TEST holding above spring
   low (narrow range + vol<min(prev2)) before entry.
3. Long; SL just below spring low; TP = range high (or cause projection via range width). OI gate: prefer OI rising
   into/at the spring (informed accumulation). Mirror all for UTAD short.

### Methodology in Depth pp.103-116 — Event 6 BREAKOUT/SOS + Event 7 CONFIRMATION/LPS (completes T2)
**Event 6 — SOS (Sign of Strength, accumulation) / SOW (Sign of Weakness, distribution):** after the Phase C test
(Spring/LPS), price breaks the range in the path of least resistance. SOS = bullish breakout of upper range = **JAC
(Jump Across the Creek)**; real SOS needs WIDE ranges + HIGH volume + price stays above resistance. **minor SOS (mSOS)**
= reaches upper third but fails to break. Breakout WITHOUT volume = narrow range/avg vol → wary (only OK if low float).
- 🔴 **A breakout itself is NOT an entry** (too sensitive, can flip to false). Reliable real-breakout sign = price does
  NOT re-enter the range + follow-up indecision candles (narrow, low vol). Mirror: **SOW / MSOW** = wide-range high-vol
  bearish break of lower support (**ICE**), stays below.
- 🎯 **SOS Bar / SOW Bar = candle-level ENTRY TRIGGER (fractal):** SOS bar = bullish, WIDE range, close at the HIGH,
  INCREASED volume = institutional buying. SOW bar = bearish wide-range close-at-low + volume. Clean codeable trigger
  in the trading zone (after false-break, after breakout, in trend).

**Event 7 — CONFIRMATION / LPS (Last Point of Support) / LPSY:** breakout is only "potential" until TESTED. LPS / **BUEC
(BackUp to Edge of Creek)** confirms the bullish breakout; LPSY / **FTI (Fall Through the Ice)** confirms bearish.
Valid confirmation = impulse (wide+vol) THEN a correction with narrow-range LOW-vol candles that does NOT re-enter the
range. ⚠️ HIGH volume on the confirmation test = latent interest = caution (may re-enter → false breakout).
- 🥇 **LPS/BUEC = Wyckoff's PREFERRED entry (lowest risk):** all the accumulation effort is now to your left. Wait for
  an SOS bar at the LPS → enter (stop above the bar / buy-limit at level). SL below LPS + the broken creek. Mirror for
  shorts at LPSY (SOW bar, SL above LPSY + broken ice).

### → T2 entry-logic CRYSTALLIZED (codeable spec)
1. Real SOS = close beyond range edge on wide-range + vol-z high; require price NOT re-entering range for k bars.
2. Wait for BU/LPS = first pullback toward the broken edge (creek) that HOLDS (low-vol narrow-range = no re-supply).
3. Enter on an SOS-bar (wide range + close near high + vol up) at/above the LPS; SL below LPS & creek; TP = cause
   projection (range-width added to breakout) or trail. OI gate: SOS with OI rising = genuine. Mirror → T2 short.
Both T1 & T2 now have non-discretionary specs → ready to draft Strategy class(es) after finishing book 1 + book 2 (VP).

### Methodology in Depth pp.117-120 — 🟢 "QUANTIFYING THE ENTRY TRIGGER" (author blesses mechanization) + LPS taxonomy
🟢 **Author explicitly endorses our exact approach** (p117): discretionary Wyckoff = subjective = the weakest link
(human emotion). His remedy = **QUANTIFY the entry trigger** to inject objectivity. Concrete quantization ideas he gives:
- Price-pattern trigger: e.g. bearish candle → bullish candle (reversal); add filters: above a lower MA, 2nd bull candle
  higher by X, buy-STOP at the candle's break. "Make it as complex as we want."
- Volume-tool trigger: price above **POC / VAH / VAL / VWAP**; bullish candle with a significant **Delta** (bid−ask) rise.
- "If you don't know how to code it (program a robot) you'll do it by hand." When BACKTESTING: account for data quality,
  fees (spread/commission/swap), slippage, optimization. → This is a direct green-light for michu's plan (mechanize +
  cost-aware backtest via run_from_config + #026). The VPOC/VAH/VAL confluence is exactly the bridge into book 2.

**LPS taxonomy (the confirmation entry has 3 flavors):** (1) LPS after a false breakout = the TEST of the Spring/Shakeout;
(2) LPS within the range = the bearish correction right after an SOS; (3) LPS outside the range = break-and-retest (BUEC)
+ any pullback during the markup. LPS = a HIGHER LOW (a stop before the next up-impulse); best to WAIT for LPS, not buy
during the SOS. Sometimes LPS prints at the SAME level as PS (where big traders first bought). Mirror = LPSY (after UTAD
/ within range after SOW / outside range = FTI Fall-Through-Ice).
→ refine T1/T2: the Spring TEST and the LPS are often the SAME structural object (Phase C test that holds) → one engine
can emit both a reversal entry (Spring-test long) and a continuation entry (LPS long) from the same range model.

### Methodology in Depth pp.121-134 — Part 5 PHASES A-E (= the state machine for the range engine)
- **Phase A — stop prior trend:** PS/PSY → Climax(SC/BC, may be Exhaustion) → AR → ST. Defines range [SC-low .. AR-high].
  ⚠️ Phase A is NOT for new entries (total uncertainty whether it's a real range); only for managing/closing existing.
  Keys to trust it: see climactic vol at PS or climax; a POWERFUL AR (bigger than prior swings); WAIT for Phase B.
- **Phase B — build the cause:** successive tests at both edges (UA/UT at top, ST-as-SOW/mSOW at bottom). Should be
  PROPORTIONALLY LONGER than Phases A and C. If B is SHORTER than A/C ⇒ urgency ⇒ STRONGER subsequent trend (tradeable).
  This is where to be scanning: market objectively mid-cause, prepare for the Phase C false breakout.
- **Phase C — test:** Spring/Shakeout (accum) or UTAD (distrib). The false breakout. May NOT reach the extremes
  (a minor false-break acting as LPS/LPSY still counts). ← T1 entry zone.
- **Phase D — trend within range:** SOS/JAC (or SOW) breakout + LPS/BUEC (or LPSY/FTI) confirmation. 3 possible outcomes
  at the edge: (a) re-enter range, form LPS, retry; (b) aggressive breakout absorbing all liquidity; (c) fail → new
  Phase C test on the OPPOSITE side (least likely if structure was read right). ← T2 entry zone.
- **Phase E — trend outside range:** markup/markdown. Trade ONLY with the trend.

### → Range-engine STATE MACHINE (codeable, deterministic, stateless-recompute per Core constraint)
DETECT_A (find PS/climax/AR/ST → set range hi=AR, lo=SC, t_A) → IN_B (accumulate edge-tests; require dur_B ≳ dur_A;
no opposite-end false-break) → WATCH_C (at an edge, look for Spring/UTAD = pierce+close-back-inside) →
 ├─ T1 entry on Spring(class#3 immediate / #1#2 after No-Supply test) ; SL beyond spring; TP opposite edge.
 └─ CONFIRM_D (real SOS/SOW = wide+vol, no re-entry) → T2 entry on LPS/LPSY (SOS-bar/SOW-bar trigger) ; SL beyond LPS.
Gate everything with effort-vs-result volume (divergence at the false break) + OI (derivatives positioning proxy).
Re-compute the whole machine from the rolling window each bar (restart-safe, #001 backtest==live).

### Methodology in Depth pp.135-148 — Part 6 STRUCTURES (schematic consolidation + horizontal vs sloping)
- **Flexibility principle:** no two structures identical; FIXED = events + phases; FLEXIBLE = the shape. Identify the
  development even if it doesn't match the ideal.
- **Levels:** **Creek** = resistance (AR-high + Phase-B highs); **Ice** = support (AR-low + Phase-B lows). **CHoCH
  (Change of Character)** prints TWICE: Phase A (trend→range) and Phase C-low→SOS-high (range→trend). Codeable: CHoCH =
  first higher-high that breaks the down-structure / first lower-low that breaks the up-structure.
- **Horizontal Accumulation #1** = Spring in Phase C reaches the lows (classic T1). **Accumulation #2** = Phase C test
  FAILS to reach the lows (= greater underlying strength, NO clean false-break) → harder to ID; the ONLY viable entry is
  the **BUEC** (break-and-retest after SOS = T2). ⟹ engine must handle BOTH: spring-present (T1) and spring-absent→BUEC
  (T2). Mirror = Distribution #1 (UTAD) / #2 (fails to reach highs).
- **Sloping structures:** same events/phases inside a TILTED channel. Up-sloping accumulation = greatest strength
  (rising H/L); down-sloping accumulation = greatest weakness → **Shortening Of the Thrust (SOT)** (each new low travels
  less = exhaustion) + **structural failure** (price fails to reach the far edge → reverses). 4 variants (up/down ×
  accum/distrib). For michu v1 use HORIZONTAL ranges only (author himself: beginners work horizontal almost exclusively);
  sloping = later enhancement.
- 🔗 **Bridge to book 2:** the real BTC-4h example shows the BUEC/BackUp landing in confluence with **weekly VWAP** + a
  **High Volume Node / VPOC**, and price struggling to cross the HVN/VPOC. ⟹ Volume-Profile objective levels (VPOC/VAH/
  VAL) are exactly the entry-quantization confluence the author endorsed → primary target of book 2 reading.

### Book 1 status: COMPLETE on methodology (Parts 1-6). Have: 3 laws, 7 events, phases A-E, structures, 2 crystallized
### setups (T1 Spring, T2 LPS/BUEC) + a deterministic state-machine spec. Next: book 1 tail (Part 7 trading/stops if
### present) then book 2 Wyckoff 2.0 (Volume Profile VPOC/VAH/VAL/VWAP + Order Flow) for objective levels.

### Methodology in Depth pp.139-152 — sloping structures (real charts) — net-new increments
- **Shortening Of the Thrust (SOT):** successive impulse legs travel progressively LESS = trend exhaustion → precedes
  reversal. Codeable: compare consecutive swing-leg lengths; shrinking sequence = SOT flag. Pairs with **structural
  failure** (price can't reach the far channel edge before reversing) = early imbalance signal.
- Down-sloping accumulation = greatest weakness variant (shows SOT + structural-failure before the turn up);
  down-sloping distribution = greatest weakness on the short side (UTAD in Phase C the key; NO SOT/structural-failure).
- 🔗 **Recurring confirmed design input (seen on EVERY real chart example):** the BU/BUEC entry zone lands in confluence
  with **weekly/monthly VWAP + VPOC + Value Area High/Low**; "price reacts every time it touches the monthly VWAP."
  ⟹ michu T1/T2 entries should be CONFLUENCE-GATED by VP levels (VPOC/VAH/VAL) + a rolling VWAP — this is the single
  most-repeated practical lesson of book 1 and the explicit reason to read book 2. Mark as a REQUIRED feature, not
  optional. (For v1 without true session VWAP, use anchored-VWAP from structure start + rolling volume-by-price VPOC.)

### Methodology in Depth pp.153-166 — Part 7 Advanced (start): reversal micro-trigger + labeling philosophy
🎯 **Bogomazov reversal trigger (clean codeable micro-entry/exit) — "close beyond the last intentional bar":**
- Identify the LAST candlestick showing INTENT in the current direction (a wide-range, close-at-extreme, vol-up bar =
  SOS-bar up / SOW-bar down). It marks short-term control.
- CONTROL FLIPS when a reversal bar CLOSES BEYOND that bar's range in the opposite direction:
  • end of up-move → bearish bar closes BELOW the low of the last intentional bullish bar.
  • end of down-move → bullish bar closes ABOVE the high of the last intentional bearish bar.
- Applies to ANY event (e.g. after SC, first bullish bar closing above the last bearish-intent bar = AR/long trigger;
  after a Spring, that same close-above = T1 entry confirm; close-below last SOS bar = exit/short).
⟹ adopt as the precise ENTRY-CONFIRM + EXIT rule for T1/T2: enter when a reversal bar closes beyond the last opposing
intentional bar at the structure edge; exit/invalidate when price closes beyond our own last intentional bar against us.
Non-discretionary, deterministic, OHLC-only → perfect for the engine.

**Labeling philosophy (don't over-engineer):** author insists NOT to hunt exact textbook PS/SC/AR/ST; focus on the
objective CHoCH = price stopped trending and built a sideways then broke. A range can be abstracted as: repeated
rejections at a level (Creek/Ice) → break-and-HOLD beyond it. ⟹ michu v1 can use a SIMPLER range-detector
(consolidation + bounded-by-levels + break-hold) instead of requiring perfect event sequencing — more robust to mechanize.
**Unusual structures = SKIP:** author explicitly says don't bother labeling H&S/wedges/triangles or hindsight-labeling
old charts — waste of time, no regularity; wait for the classic structures. ⟹ matches michu's hard-won SMC lesson:
do NOT build a pattern zoo; mechanize only the high-selectivity classic range+spring/LPS setups (T1/T2). [[michu-wyckoff-model-research]]

### Methodology in Depth pp.167-180 — Part 7 Advanced (cont): failed structures, structural failure, SOT, lines
- **Failed accumulation/distribution:** all signs favor one side but at the break-retest (BUEC/LPSY) the OTHER side
  pushes harder → structure flips. ⟹ two rules: (a) always trade in favor of the LAST false breakout (the most decisive
  event); (b) a failed structure is ALWAYS possible (not all big traders win) → STOPS + confirmation are mandatory, never
  assume the breakout completes. Good risk-discipline anchor for michu (matches our cost/stop rigor).
- **Structural failure (formalized):** validate a structure by multiple touches; expect edge-to-edge travel; if price
  REVERSES before reaching the far edge → structural failure = strong reversal sign. LPS/LPSY ARE structural failures.
  Weakness-variant = can't reach top (sellers appearing); Strength-variant = can't reach bottom (buyers defending; + a
  false-break of a prior low = Spring). Context signal, not standalone.
- 🎯 **Shortening Of the Thrust (SOT) — codeable:** each successive thrust (swing leg) toward the trend covers LESS
  distance = momentum loss. RULES: need ≥3 thrusts; after 3-4 impulses watch the final thrust for shortening. Classify
  with volume (effort-vs-result): SOT + HIGH volume = divergence (opposing pressure appearing); SOT + LOW volume =
  exhaustion (withdrawal). >4 thrusts still shortening = trend too strong, don't fade. Confirm reversal = strong opposite
  impulse + volume, then enter on the correction. Also works at BAR level (successive bars make less progress).
  → michu feature: `sot(legs, k=3) = monotonic-decreasing leg-length over last k thrusts`; use as a Phase-C/edge
  confirmation + exhaustion gate (strengthens T1 when SOT prints into the spring/UTAD).
- **Efficient use of lines / changing labels:** lines/channels show only WHO controls (bias), NOT standalone entries —
  "don't trade a line touch unless a statistical study proves it." Trade the action, weight most-recent info highest,
  labels are mutable. ⟹ discipline reminder: VP/structure confluence + a confirmed trigger, never a bare level touch.

### 🏆 Methodology in Depth pp.181-194 — "How to DISTINGUISH ACCUMULATION vs DISTRIBUTION" = the directional-bias SCORING checklist (mechanization gold)
The author gives 6 OBJECTIVE signs to bias accumulation(long) vs distribution(short) BEFORE the effect — build these
into a weighted `accumulation_score(range) ∈ [-1,+1]` (positive=accum/long bias, negative=distrib/short). Use it to
pick T1-long(Spring) vs T1-short(UTAD) and to GATE entries (only take the side the score agrees with).
1. **Type of test in Phase A** — split range vertically: ST in UPPER third = +strength; MIDDLE = neutral; BELOW the low
   = −weakness. (sign of where the secondary test settled)
2. **Type of test in Phase B + Reaction** — test on UPPER part = +strength; LOWER part = −weakness (same logic, later).
3. **Phase C false breakout (PRINCIPAL sign, highest weight)** — Spring (false break of lows + re-entry) = strong +long;
   UTAD (false break of highs + re-entry) = strong −short. If NO spring but a test-at-top(UA)+structural-failure-at-bottom
   ⇒ still accumulation (Phase C = simple LPS) → +long via BUEC. Mirror for distribution. Min objective = reach opposite end.
4. **Price action & volume in Phase D (effort-vs-result)** — after the false break, an SOS-bar (wide range + close near
   high + HIGH volume) driving up = +long; SOW-bar driving down = −short. Real breakout = wide-range close-near-extreme +
   high vol; low-vol breakout ⇒ suspect false.
5. **Overall volume across the range** — accumulation = volume DECREASES over the range (quiet absorption); distribution
   = high/unusual volume + FASTER development + higher volatility. ⟹ feature: slope of volume over range (neg=+accum).
6. **Weis wave analysis (signed cumulative volume per swing)** — harmony: impulse waves carry LARGER/increasing volume
   than corrective waves. At a trading zone: real breakout = LARGE Weis wave; false = small Weis wave. ⟹ feature:
   sum signed volume per up/down swing; compare impulse-wave vs correction-wave volume; large breakout-wave confirms.

→ michu build: `accumulation_score = w1*test_A + w2*test_B + w3*phaseC_falsebreak + w4*phaseD_bar + w5*(-vol_slope) +
w6*weis_balance` (w3 largest). Entry only when score sign agrees with the setup side; |score| below threshold ⇒ skip.
This is the directional filter that should lift per-trade Sharpe above candlestick's ~0.10 (the DSR hurdle).

### Methodology in Depth pp.195-208 — Multi-timeframe + Part 8 Trading Approach (start)
- **Multi-timeframe (MTF):** analyze HTF first (weekly/daily → context+bias), then drop to LTF (8h/4h/2h or M15) to find
  the MINOR structure that triggers entry. A minor LTF accumulation acting as the SPRING of the HTF structure = the
  extraordinary-R/R entry. Prioritize LARGER structures for context, smaller for timing; "the lower you go, the more
  noise." ⟹ michu mapping: HTF (e.g. 4h) range + `accumulation_score` bias; LTF (1h/15m) entry trigger (No-Supply test /
  SOS-bar / close-beyond-last-intentional-bar). v1 = single-TF (15m) for simplicity; MTF = explicit later enhancement.
- 🔴 **HONESTY ANCHOR (author, p204):** "the vast majority of market movements are RANDOM" — many ranges have NO
  underlying cause/intent and emit no clear signals; impossible to read objectively. ⟹ the strategy MUST be highly
  SELECTIVE: trade only the minority of high-conviction structures, SKIP the random majority. This is the same
  anti-overtrade discipline that killed michu's SMC pattern-zoo → mechanize a strong "is-this-a-real-cause?" gate
  (proportional phases + clear false-break + score |bias| above threshold) and accept LOW trade frequency.
- **Context-first rule:** trade ONLY in line with the larger-structure bias — if accumulating, take ONLY longs, discard
  shorts ("we won't always win, but at least we won't be on the wrong side"). ⟹ accumulation_score sign is a HARD gate.
- **Don't over-specialize on 1 asset + low TF = ruin ("The Controller"):** prefer higher TF + a few assets (3-4). For
  michu that's BTC/ETH on 15m/1h/4h — already our universe; keeps selectivity.
- **Trading zones = PRICE MAGNETS (auction theory):** liquidity pending at levels (stops + breakout orders) attracts
  price → zones pull price toward them. This is the mechanistic WHY behind VP levels (VPOC/VAH/VAL) and range edges as
  targets — reinforces using them as TP/entry magnets in T1/T2.

### 🏆 Methodology in Depth pp.209-222 — VP levels + Primary positions + Trading Opportunities table + Position sizing
**Volume Profile levels (intro; full detail in book 2):** VPOC = most-traded price = magnet (track prev-session VPOCs +
NAKED VPOCs = untested old ones); VWAP = institutional ref/magnet (session for intraday, weekly/monthly general);
VAH/VAL = value-area edges; HVN/LVN = high/low volume nodes. Confluence example: short at LPSY where the range upper
part reaches VPOC/VWAP; SL above SOW-bar + broken Ice + rejected volume level.

**Primary positions = the ONLY zones to trade:** Phase C (false-breakout zone — best R/R, least precise), Phase D (trend
within range + break-retest), Phase E (tests in the trend / minor with-trend structures). Earlier signal = bigger move
but less reliable.

🎯 **TABLE OF TRADING OPPORTUNITIES (complete entry matrix — the Strategy's trigger spec):**
BUY:
- Phase C: false breakout = **Spring #3** (enter direct) · false-breakout test = **Spring Test #1/#2** · **Last Point of Support**.
- Phase D: trend-in-range = **SOS bar** / minor re-accumulation / minor spring · break-retest = **LPS + "No Supply" test candle**.
- Phase E: trend-out-of-range = **SOS bar** / minor re-accumulation / **Ordinary Shakeout**.
SELL (mirror):
- Phase C: **UTAD with no volume** · **Upthrust test** · **Last Point of Supply**.
- Phase D: **SOW bar** / minor redistribution / minor Upthrust · **LPSY + "No Demand" test candle**.
- Phase E: **SOW bar** / minor redistribution / **Ordinary Upthrust**.

**Position sizing = FIXED RISK (codeable; michu already does this):** size from distance entry→stop; risk ≤2%/trade
(author); R/R e.g. 1:3 → win 3R lose 1R. michu config uses 0.2%/trade (tighter, fine). Need: tick value, entry-stop
distance, %risk → size.
🎯 **SOS bar / SOW bar — precise entry-trigger def (codeable):** large body + WIDE range + close in the final third
((close-low)/(high-low) ≥ ~0.66 for SOS; ≤ ~0.33 for SOW) + volume HIGHER than recent. Stronger + breaks more levels =
better. Anchor SL to the bar's opposite extreme.
**Entry orders:** Market (aggressive, immediate, fills at BID/ASK+spread) · Stop (passive, with the move: buy-stop ABOVE
/ sell-stop BELOW current — used to enter on confirmation of the break of the trigger bar) · [Limit next]. michu (maker
preference in config) → use stop-limit at the trigger-bar break or market-on-close-confirm.

### Methodology in Depth pp.223-236 — STOP LOSS / TAKE PROFIT / Active management (complete trade-mgmt spec, codeable)
**STOP LOSS placement by entry type:** general = opposite side of the SOS/SOW bar AND beyond the whole scenario.
- Spring/UTAD direct entry: SL below the SPRING LOW / above the UTAD HIGH.
- Spring-test / UTAD-test entry: SL below the SOS-bar OR below the spring low (mirror above for shorts).
- Minor-structure entry: SL at the extreme of the whole minor structure.
- Breakout-test (BUEC/LPS): SL below the SOS-bar AND below the broken CREEK (above SOW-bar AND broken ICE). If too tight,
  place SL in the MIDDLE of the range (a re-entry there is more likely a false breakout).
**TAKE PROFIT targets:** (a) climax evidence — reduce/close on a climax candle (high range/speed/vol); ultra-high vol ⇒
close ALL now; high-but-not-climactic ⇒ close partial. (b) opposing-structure Phase A ⇒ close (trend ended); Phase C ⇒
abandon fully. (c) LIQUIDITY ZONES / VP as targets: prior highs/lows (SC/AR/BC) + VPOC; set HTF liquidity zones as
targets, adapt as new zones form.
**ACTIVE MANAGEMENT:** partial profits TP1≈50% at first liquidity zone → move stop to BREAKEVEN → let rest run to TP2
(e.g. VPOC of opposing structure) → optional 5-10% runner until climax/Phase A. Ensures winners don't turn to losers.
Averaging (scale better prices) only if planned + max re-entry level (close if price re-enters range). Pyramiding (scale
in favor of move) reduces loser-risk, lowers winner-profit.

### → michu trade-mgmt spec (v1 → vNext)
- T1 long SL = below spring low (or below SOS-bar, whichever invalidates); T2 long SL = below LPS + broken creek. Mirror short.
- v1 backtest: single structural SL + fixed-R TP (reuse engine `rr` param) at the opposite range edge / cause projection.
- vNext: TP1 50% at nearest liquidity zone/range-edge + move to breakeven + TP2 at VPOC (needs partial-exit support in
  engine — flag to Core if not present). Position size = fixed-risk by entry-stop distance (engine already supports).

### ⭐ BOOK 1 (Methodology in Depth) — tradeable spec essentially COMPLETE. Remaining pages = closing/examples. Have full:
### context→structure→zone pipeline, accumulation_score (6-sign bias), T1/T2 entries, SOS/SOW bar + No-Supply/Demand +
### close-beyond-last-intentional-bar triggers, structural SL, liquidity/VP TP, fixed-risk sizing, MTF + selectivity gate.
### NEXT: book 2 (Wyckoff 2.0) for the objective VP levels (VPOC/VAH/VAL/VWAP/HVN-LVN) to wire the confluence gate.

### Methodology in Depth pp.237-250 — Part 9 CASE STUDIES (S&P500/GBPUSD/EURUSD/BTCUSDT/Inditex) — net-new
- Pure application/reinforcement on real annotated charts. Single recurring net-new confirmation: the structure's **VPOC
  acts as the pivotal level on EVERY asset** — support that leads to LPS in accumulation, resistance that caps the UTAD/
  LPSY in distribution; price interacts with it repeatedly. The **BTCUSDT** case confirms the method + VPOC behavior
  apply to crypto (relevant to michu). Weis waves + decreasing-volume-absorption visible in each. ⟹ locks in: VPOC is
  the #1 objective confluence level for the michu gate; build it first in book-2 reading.

### ✅✅ BOOK 1 "The Wyckoff Methodology in Depth" — FINISHED (all 276 pp, read with images, no skips)
- Tail (pp.251-265) = case studies (Google, AUD **15-minute** — confirms the method on 15m, michu's TF) + acks +
  bibliography (Tom Williams "Master the Markets" VSA, David Weis waves, Hank Pruden, Anna Coulling VSA, Al Brooks).
- michu now has a COMPLETE Wyckoff tradeable spec from book 1: 3 laws · 7 events · phases A-E state machine · structures
  (horiz/sloping, Creek/Ice/CHoCH, accum#1-spring vs #2-BUEC) · 2 setups T1(Spring)/T2(LPS) · accumulation_score 6-sign
  directional filter · triggers (SOS/SOW bar, No-Supply/Demand, close-beyond-last-intentional-bar) · structural SL ·
  liquidity/VP TP + TP1/TP2/breakeven · fixed-risk sizing · MTF · selectivity gate (skip random majority) · derivatives
  caveat (use OI on perps) · SOT/structural-failure exhaustion gates.
- ⏭️ NEXT = BOOK 2 "Wyckoff 2.0: Structures, Volume Profile & Order Flow" — the OBJECTIVITY layer: Volume Profile
  (VPOC/VAH/VAL/value-area, HVN/LVN, session/range/composite profiles, naked VPOC), Order Flow (footprint/delta — likely
  NOT feasible on michu without L2; confirm), Value Areas, evolved position mgmt. GOAL: wire the VP confluence gate.

### BOOK 2 "Wyckoff 2.0" — TOC map + reading plan (342 pp; deadline-aware prioritization)
Confirmed structure: Part 1 (advanced Wyckoff concepts) + Part 2 (FAQs) = RECAP of book-1 content already harvested
(labels, price-vs-vol, tick/volume/range charts, accum-or-failed-distrib, structural-failure, SOT, sloping/unusual,
lines, label-changes, accum-vs-distrib checklist, analyze-from-0, MTF, controller). Part 3 = trading ecosystem
(participants, algo/HFT, OTC, dark pools, adaptive-markets). Page map (PDF): 4.1 Auction Market Theory ~p131; 4.5 THE
ORDER FLOW PROBLEM ~p167; **5.1 ~p182, 5.2 VP Composition ~p184, 5.3 Types of profiles ~p196, 5.7 Uses of VP ~p215,
5.8 value-area principles ~p225+**; Part 6 Order Flow (footprint/delta); Part 7 Wyckoff 2.0 synthesis (context/zones/
scenario/trade-mgmt); Part 8 case studies.
PLAN (time-boxed to deadline): SKIM-CONFIRM Parts 1-2 are recap (done — TOC verified identical topics) → read **4.5 Order
Flow Problem** (confirms michu order-flow feasibility) → read **Part 5 Volume Profile THOROUGHLY** (the genuinely new
objectivity layer: VPOC/VAH/VAL/value-area, profile types, P/b shapes, VPOC migration, value-area trading principles =
the confluence gate spec) → read **Part 7 synthesis** if time → Part 6 order-flow = skim+confirm-defer (no L2 on michu).
Rationale: re-reading book-1 recap wastes the limited pre-deadline budget; the NEW material (VP) is what book 2 adds.

### 🏆 BOOK 2 pp.182-195 — Part 5 VOLUME PROFILE COMPOSITION (the confluence-gate vocabulary; all OHLCV-computable, NO L2 needed)
VP = horizontal histogram of volume traded per price level (market has SHORT-TERM memory → recent balance zones weigh more).
- **VPOC (Volume Point of Control)** = highest-volume price bin = fairest/most-accepted price; the level VA is built around.
  MAGNET (avoid trading right at it — chop). 🎯 **DIRECTIONAL FILTER: price ABOVE VPOC ⇒ buyers in control (favor LONG);
  BELOW ⇒ sellers (favor SHORT).** VPOC is always an HVN; not all HVNs are VPOCs.
- **Value Area (VA) = [VAL .. VAH]** = first std-dev = exactly **68.2% of total profile volume** = ACCEPTANCE area; outside
  (31.8%) = REJECTION. VAH/VAL act as S/R. Wide VA = high participation; narrow VA = low activity.
- **HVN (High Volume Node)** = volume peaks = balance/agreement = past-balance zones act as **MAGNETS** ⇒ good TARGET (TP) levels.
- **LVN (Low Volume Node)** = volume valleys = imbalance/"unfair" = S/R for ENTRIES. Rejection at LVN two ways: **V-Turn**
  (perception unchanged → reject + return to prior VA, prominent wicks) vs **Rapid movement** (perception changed → slice
  through fast, wide-range+high-vol). ⟹ LVN = where to look for reversal entries (T1) OR breakout acceleration.
- **Extremes (profile High/Low):** Finished auction = decreasing vol toward the end (LVN at extreme = done, rejection) vs
  Unfinished auction = HVN at the end (interest → price likely revisits). When in doubt treat as finished.
- **VWAP** = Σ(vol×price)/Σvol = institutional equilibrium/benchmark; above=expensive, below=cheap (in balance); MAGNET;
  session/weekly/monthly; optional ±1/2 SD bands.

### 🎯 → michu CONFLUENCE GATE spec (build from rolling volume-by-price over structure window; pure OHLCV)
1. `volume_profile(window, bins)` → VPOC(argmax bin), VA[VAL,VAH] (expand around VPOC until ≥68.2% vol), HVN/LVN (local
   peaks/valleys), naked/untested VPOCs. Plus rolling/anchored `vwap`.
2. **Directional gate:** require sign(price − VPOC) to AGREE with `accumulation_score` sign before taking T1/T2 (double filter).
3. **Entry-location gate:** T1 spring/UTAD must occur at/near a LVN or VAL/VAH (S/R), ideally in confluence with VWAP →
   higher-conviction. 4. **Targets:** TP1 = nearest HVN/opposite VA edge; TP2 = VPOC of the opposing/old structure.
5. michu = HYPERLIQUID perps ⇒ VP fully feasible from OHLCV volume; this replaces the L2/order-flow layer michu lacks.

### BOOK 2 pp.196-209 — 5.3 profile types / 5.4 vert-vs-horiz vol / 5.5 VP-vs-MarketProfile / 5.6 P-b shapes
- **Profile TYPES (which to compute for michu):** (a) **Fixed-range** = manual profile over a chosen span, NOT updated →
  use ANCHORED TO THE WYCKOFF STRUCTURE (the range/momentum being traded) → gives the structure's VPOC/VA/HVN/LVN =
  PRIMARY for entries. (b) **Session** = day profile, updated intraday; prev-session VAH/VAL/VPOC = scenario levels. (c)
  **Composite** = many sessions grouped (fixed date-range OR variable=all-visible) → MACRO context: longest-term HVN =
  TP targets, large LVN near structure = where a Spring/shock fires. ⟹ michu computes BOTH: structure-anchored fixed
  profile (entries) + rolling/composite profile (macro targets + LVN spring-zones). All from OHLCV volume-by-price.
- **5.4 vertical vs horizontal volume:** vertical(classic,time)=WHEN big traders active (=effort-vs-result, michu has);
  horizontal(VP,price)=WHERE volume concentrated. Complementary → VP adds the "where" layer michu currently lacks.
- **5.5 VP vs Market Profile:** MP=time-based (TPO letters/30min; 1 TPO=rejection, ≥2=acceptance; Initial Balance=first
  hour, narrow IB→trend day / wide IB→range day). VP=volume-based. VP-POC can differ from MP-POC (little time but huge
  volume). michu uses VP (we have volume, not TPO). IB/opening-range = minor optional feature.
- **5.6 Profile shapes:** author SKEPTICAL of day-shape taxonomy (D/P/b/trend-day) — a-posteriori, NOT predictive
  (Steidlmayer acknowledged). ⟹ DON'T build a day-type classifier (matches selectivity/anti-overfit lesson). BUT **P-shape
  ≈ accumulation Phase A/B (bullish), b-shape ≈ distribution (bearish)** = a secondary structural read only. Focus on
  value-zone creation + acceptance/rejection at extremes (next: 5.7/5.8 = the actual VP trading rules).

### 🏆 BOOK 2 pp.210-223 — 5.6 P/b shapes (done) + 5.7 USES OF VP (directional-bias + entry-validation rules)
**P/b shapes (operative version):** P-shape = bullish (imbalance up THEN rotation/value) → reaccumulation/future
strength; valid ONLY if imbalance is to the LEFT (theoretical P) i.e. last action = value creation → next imbalance
tradeable. Mirror-P (imbalance right) = too late / distributive. b-shape = bearish mirror (down-imbalance then value) →
redistribution. After prolonged trend, opposite-shape = possible exhaustion. (Secondary read; don't over-weight.)

**5.7.1 Identifying structures via VP:** when range edges are unclear, pull a profile of the structure → VAH/VAL frame
the range; Creek/Ice (structure extremes) ≈ VAH/VAL and are LVN (rejection). After a breakout, the post-breakout TEST
(LPS long / LPSY short) lands just OUTSIDE the value area: long test just above VAH; short test just below VAL, then VPOC
as 2nd level. Profile SCOPE = rotation-start → just before the imbalance (exclude the imbalance + move-to-test).

**🎯 5.7.2 DETERMINING MARKET BIAS (the directional gate — precise):**
- **(a) Last HVN rule:** favor trading in the direction of the LAST HVN generated. Price ABOVE last HVN ⇒ buyers control
  (long only); raise a SHORT only once price crosses that HVN from below (control shift). Keep updating profile to track
  where the last HVN is. (Last HVN need not be the VPOC.)
- **(b) Operating-levels rule:** trade with AS MANY operating levels in favor as possible — long ⇒ want all levels (VPOC/
  VWAP/HVN/VAL) BELOW price; short ⇒ all ABOVE. Count them = path of least resistance.
- **(c) VWAP+VPOC imbalance confirm:** imbalance UP = price above BOTH VWAP and VPOC; imbalance DOWN = price below BOTH.
  VWAP≈VPOC (close) = balance/tight range ⇒ ONLY trade reversals at the extremes (VAH/VAL).
- **(d) CONTEXT PREVAILS over any single level:** a Spring that reclaims ABOVE the weekly VWAP / VAL / structure-extreme
  ⇒ valid long even if VPOC still overhead. A Spring that FAILS to get back above VWAP/VAL/extreme ⇒ weakness ⇒ treat as
  DISTRIBUTIVE (skip the long, or fade it). "Any action must be confirmed/rejected by subsequent price action."

→ michu encode: bias_score adds (last-HVN side) + (count operating-levels-in-favor) + (price vs VWAP&VPOC both). T1 long
REQUIRES post-Spring close to RECLAIM above VAL/VWAP/structure-low (else reject as distributive). T2 long/short test
lands just outside VA (VAH long / VAL short). This = the confluence directional gate stacked ON TOP of accumulation_score.

### 🏆 BOOK 2 pp.224-237 — 5.7.3 trend health / 5.7.4 VPOC migration / 5.7.5 position mgmt / 5.8.1 range principle
**5.7.3 TREND HEALTH (trend-confirmation feature):** healthy UPtrend = successive session Value-Areas (& VPOCs) printed
HIGHER & higher (value accepted at new levels). Healthy DOWNtrend = VAs LOWER & lower. WARNING/CHoCH = VAs start
OVERLAPPING + some VAs move AGAINST the trend → losing dynamics → consolidation → possible change of character.
bP (b-then-P) in a downtrend = possible accumulation/end; Pb in an uptrend = possible distribution/end.
→ michu: `va_migration_sign` over last K sessions/windows = +1 (rising VAs) / -1 (falling) / 0 (overlapping=warning). Feeds bias.

**5.7.4 VPOC MIGRATION (continuation-vs-reversal discriminator; TIME is the key):**
- REVERSAL protocol (5 footprints): 1.VPOC migrates 2.non-continuity (price can't continue trend after migration)
  3.TIME consumption (longer it stalls/goes sideways = more likely a turn) 4.change-of-character (lateralization + impulse
  in OPPOSITE dir) 5.operative: wait at the broken value-zone edge (break-down→VAL, break-up→VAH; 2nd level=VPOC).
- CONTINUATION protocol (simple): 1.VPOC migrates & price starts new momentum WITH SPEED (little time consumed)
  2.trigger search → enter on setup.
- DISCRIMINATOR: FAST continuation after VPOC migration = healthy/continuation; SLOW/sideways = reversal risk. ("Change in
  value needs Price+Time+Volume in consonance; if TIME fails to confirm → value rejected → reversal.")
→ michu: `bars_to_continue` after a developing-VPOC shift = small ⇒ continuation; large/sideways ⇒ reversal-watch.

**🎯 5.7.5 POSITION-MANAGEMENT CALIBRATION (the SL/TP spec — replaces my earlier guess):**
- ENTRY: wait for the entry trigger ON an operating level (VWAP / VPOC / VAH / VAL).
- STOP-LOSS: place at an **LVN** (previous rejection / low-trade zone — price turned there before, expect same). More
  operating-levels-in-favor = tighter/safer.
- TAKE-PROFIT: at an **HVN** (magnet, high previous negotiation) = excellent target. (TP1 nearest HVN, TP2 farther HVN/VPOC.)

**5.8.1 RANGE PRINCIPLE (balanced market):** price inside VA + condition unchanged ⇒ value regenerates around VPOC center,
REJECTED at extremes ⇒ buy VAL / sell VAH (mean-revert to VPOC). Reference profile: intraday=prev-session; longer=weekly/
composite. ⟹ this is the BALANCED-regime fade (distinct from T1/T2 structural setups; gate by VWAP≈VPOC = balance flag).

### 🏆 BOOK 2 pp.238-251 — 5.8.2-5.8.5 VALUE-AREA TRADE TAXONOMY (complete) + Part 6 Order Flow (DEFER)
The 3+1 universal value-area operating principles (work on ANY profile: candle/session/movement/structure). VPOC = the pivot.
1. **TRADING RANGE** (5.8.1, balanced): price inside VA, condition unchanged → fade the extremes back toward VPOC center
   (buy VAL / sell VAH). Min target = VPOC; max target = opposite extreme.
2. **REVERSION** (5.8.2): price SUCCEEDS re-entering a VA (was outside, gets back in) → likely traverses to the OPPOSITE
   extreme of that VA (refused to trade outside → returns). = adaptation of Market-Profile 80% rule. Entry on re-entry of
   the VA edge; manage/decision at VPOC.
3. **CONTINUATION** (5.8.3): price tries to enter a VA and FAILS (rejected at the VA edge) → initiates an imbalance in that
   direction = the TEST-AFTER-BREAKOUT trade (price leaves value, generates acceptance → breakout side = most probable).
   Works whether price approaches from outside or inside. (≈ Wyckoff T2/LPS structurally.)
4. **FAILED REVERSION** (5.8.4): a reversion trade that gets STRONGLY REJECTED at the range VPOC → cancel reversion; if
   price recovers the VA edge → CONTINUATION activates; if it breaks VPOC effectively → reversion resumes to opposite
   extreme. Targets after a failed-reversion-short: weekly VWAP + naked VPOC below.
**→ michu VALUE-AREA state machine (balanced/session regime, complements structural T1/T2):** classify price vs VA
(inside/above/below); on VA re-entry → reversion toward opposite extreme, SL beyond entered edge (LVN), DECISION at VPOC
(recover edge=continuation / break VPOC=reversion-resume); on VA-edge rejection → continuation breakout. Use SESSION/
composite profile for these (vs structure-anchored profile for T1 Spring / T2 LPS). "Manage every trade at the first
relevant level (usually VPOC)."

### Part 6 ORDER FLOW (pp.~248+) — DEFER for michu (CONFIRMED, no data)
Footprint = BID×ASK volume-ladder PER candle; reading is DIAGONAL (one BID level vs a higher ASK level); imbalances =
200/300/400% diagonal disparity + min-contracts filter; used ONLY at key operating zones (author's own words). REQUIRES
tick/L2 bid-ask trade data → michu has OHLCV candles ONLY ⇒ CANNOT compute footprint/diagonal imbalance. DEFER Part 6
entirely. The Volume Profile layer (Part 5) IS michu's implementable order-flow proxy (volume-by-price from candles).
==> WYCKOFF READING (both books) effectively COMPLETE for michu's data. Next: draft WyckoffVP Strategy class skeleton.
