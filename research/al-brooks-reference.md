# Al Brooks — price-action reference (READING IN PROGRESS)

> Method books: `books/Price action/Al Brooks/` — **1-Trends** (477p), **2-Ranges** (236p), **3-Reversals** (535p),
> **4-Bar by Bar** (212p, a SHORT SYNTHESIS of 1–3 — user-added; read early as an essence-consolidation pass).
> Read order 1→2→3 (author's own split: basics+trends → ranges+order-mgmt+math → reversals+daily+best-setups),
> with 4 interleaved to cross-check/condense the Essence Gate.
> Discipline: `research/reading-method-books-playbook.md` (Essence Gate first, build the hard-to-code parts,
> faithfulness-first on bad results, 2 variants/direction, taker-robust, owner's bar = net profit + survival).
> Co-read + honesty-gate: QA (same as Volman). Status: **glossary + intro read; chapter-level setups PENDING deeper read.**

## §0 ESSENCE GATE (violate any → NOT Al Brooks, however the code runs)
Al Brooks' edge thesis, distilled from the glossary + intro (authoritative, author-written):
1. **The market is ALWAYS in one of three states** — a *trend* (spike, then channel), a *trading range*, or a
   *reversal/breakout between them*. Every setup is read RELATIVE to which state it is in. Trading a with-trend
   setup inside a tight trading range (or vice-versa) = not Brooks.
2. **"Always-in" direction governs.** At each bar the market is effectively long or short; the highest-probability
   trades are **WITH the always-in / with-trend direction** on a pullback. Countertrend needs a *much* stronger
   reason (a prior trend-line break + test).
3. **Bars carry the information.** Trend bar (real body, one side won the bar) vs doji (no body, balance). Entry is
   a **stop order one tick beyond a SIGNAL bar** → the next bar is the entry bar. Signal-bar quality (trend bar,
   right direction, small tail on the entry side) is part of the edge, not decoration.
4. **The 20-bar EMA is the trend gauge**, not a signal by itself: with-trend pullbacks that touch/near the EMA
   (H1/H2 in a bull, L1/L2 in a bear) are the bread-and-butter entries; the EMA’s slope + which side price sits
   on define bias.
5. **The trader's equation gates EVERY trade:** take it only if `P(win)·reward > P(loss)·risk`. Risk = to beyond
   the signal bar; reward = to the next structure/measured move. Brooks is explicit that most setups are
   marginal — SELECTIVITY (only A-grade setups in the right state) is where the money is, exactly the hard-to-code
   part the playbook warns not to drop.
6. **DEFAULT STATE = TRADING RANGE; the market gravitates toward uncertainty (50/50).** (Intro pp.13–14, read w/
   Fig 1.1.) Directional certainty only briefly reaches 60–70% (a trend), then decays back to a range; S/R form
   ~one measured move away, where ranges re-develop. ⇒ A with-trend system MUST gate HARD on the rare trending
   state or it bleeds in the (majority) range — directly matches michu's own finding that BTC/ETH intraday is
   mostly mean-reverting. This is the make-or-break filter, not a detail.

## §0.1 PRE-REG DESIGN CONTRACT (locked w/ QA co-read — see `research/al-brooks-qa-essence-gate.md` §B/§C)
QA independently read book-1 Intro prose (pp.15–34) and confirmed §0 FAITHFUL, plus extracted the quantified,
codeable essence the atlas captions lack. These are BINDING constraints for the S1/S2 pre-registration (QA holds
countersign against them — matches the Volman co-read discipline):
1. **Edge = ~70% CONTINUATION of the ACTIVE state, NOT 50/50 (p22, verbatim).** The bet = continuation of whichever
   state we are in; mean-reversion-of-outcomes logic is explicitly WRONG. Numeric basis for the state gate.
2. **Pullback-depth KILL (p18): retrace ≥75% of the prior leg → treat as a NEW opposite trend, not a pullback.**
   S1 with-trend entry only if retrace < ~50–75%. Deep pullback = trend already broken.
3. **H2/L2 = an ABC correction (p33–34), NOT a bare "2nd higher-high bar":** A=leg1, B=the H1/L1 turn, C=leg2;
   entry = breakout from C; count RESETS each pullback. Must encode leg/ABC + pullback-context — a naive "2nd HH"
   trigger drops context = the Volman trap.
4. **Reversal-bar QUALITY is now concrete (p30–31):** body/close past midpoint, tail 1/3–1/2 on the entry side,
   little overlap, strong (non-doji) follow-through bar. Codeable.
5. **⚠️ ANTI-TRAP TENSION (p27) — the key design finding:** the STRONGEST trends have WEAK signal bars on their
   pullbacks (they force chasing). ⇒ a strict signal-bar-quality gate on WITH-TREND entries FILTERS OUT the best
   trends. So: quality-gating belongs to REVERSAL/countertrend setups ONLY; **S1 (with-trend) weights CONTEXT
   (strong-trend state + shallow pullback + EMA test) OVER bar-perfection.** This is the anti-Volman separation.
6. **Codeable strong-trend / "always-in" proxies (p27–28):** 20+ bars not touching the 20-EMA; no two consecutive
   trend-bar closes on opposite sides of the EMA; pullbacks < ~1/4 the spike height; breakout bar = big body + tiny
   tails + vol ~10–20×; spike 5–10 bars w/o >1-bar pullback. Also (glossary, QA): **always-in needs a SPIKE in the
   trend direction first**, not just EMA slope. → richer state classifier than raw EMA-slope (which stays an honest
   APPROXIMATION, flagged per playbook A.3).
**Countersign will HOLD S1/S2 to:** state-gate = required INPUT (not a side filter); S1 encodes leg/ABC + <75%
retrace; NO strict quality gate on with-trend; anti-bias A=full-context / B=drop-one-element (attribution, like TFF).

**Known mechanization traps (playbook A.3 — the edge hides in the fuzzy parts):**
- "Always-in" / market-state classification is a discretionary read; a crisp proxy (EMA slope + swing structure)
  is an HONEST APPROXIMATION, not the real thing — flag it, don't pretend it's faithful.
- Signal-bar QUALITY (trend body, tail, context) is fuzzy; a pure geometric H2/L2 trigger drops it (this is the
  Volman lesson: crisp-trigger-minus-selectivity = noise).
- Brooks trades the 5-min Emini intraday with discretionary management; a fixed hard bracket is a conservative
  floor, not his real exit. Disclose.

## §1 CORE VOCABULARY (from the glossary, book 1 pp.xv–xxvii)
- **trend bar / doji**, **signal bar** (last bar of a setup) → **entry bar** (stop 1 tick beyond).
- **H1/H2/H3/H4** (bull): Hn = a bar with a high above the prior bar during a pullback in a bull flag / near range
  bottom; H2 = second such attempt (highest-prob with-trend long). **L1/L2/L3/L4** = mirror for bear.
- **always-in**, **with-trend**, **countertrend**, **higher high/low**, **lower high/low**, **swing**.
- **spike and channel** (breakout → channel with 2-sided trade), **trading range** / **tight trading range**,
  **breakout**, **breakout pullback**, **measured move**, **wedge** (3-push), **micro channel**, **gap**.
- **trader's equation**, **scalp** (~1:1, needs ≥70% win), **swing** (reward ≥ risk), **trailing a stop**.
- **20-bar EMA** = the only indicator; **moving average gap bar** = pullback that reaches below/above the EMA.

## §2 CANDIDATE SETUPS TO MECHANIZE (a-priori shortlist — refine after chapter reading)
Aligned with essence #2/#3/#4; long-side described, code symmetric. **NOT YET pre-registered.**
- **S1 H2/L2 with-trend pullback** (the signature Brooks setup): in an EMA-up state, buy the H2 (2nd higher-high
  attempt of a pullback toward the EMA); stop 1 tick below signal-bar low; target = measured move / next swing.
  Anti-bias A = strict (needs 2-legged pullback + trend-bar signal + EMA touch), B = looser (any H2 above EMA).
- **S2 breakout-pullback (spike→channel)**: after a strong trend-bar breakout of a range, enter on the first
  pullback that holds beyond the breakout level (failed-failure logic). A = with EMA/always-in filter, B = generic.
- **S3 wedge reversal (3-push)** — book 3 territory (reversals); defer until book 3.

## §2b CONCRETE SETUPS catalogued from Book 4 (Reading Price Charts Bar by Bar, 2009 — figs read w/ charts)
(Book 4 IS his original 2009 work = the synthesis/foundation. Figs 1.3–1.22 read carefully.)
- **Context rules everything (fig 1.3, 1.5–1.7, 1.19):** the SAME bar (trend bar, reversal bar, small bar) can be
  a with-trend OR countertrend setup depending on market state — a signal bar in isolation means nothing.
- **Countertrend REQUIRES a prior trend-line break + test (fig 1.10, 1.4):** never fade a trend on a reversal bar
  alone; need (1) strong move that breaks the trend line, then (2) a test of the old extreme that fails → reversal.
  This is the refinement to Essence #2 — hard gate for any reversal setup.
- **Strong trend bars can mark the END (fig 1.9):** exhaustion/capitulation — a big bar isn't automatically continuation.
- **Named entry setups (mechanizable candidates):** double-bottom pullback buy (1.11) / double-top pullback sell;
  **ii** (inside-inside) breakout setup, often = double-bottom pullback on a smaller TF (1.13); up-down & down-up
  **twin** setups (1.14–1.16); **failed final flag** (1.12); **failed breakout** → reversal (1.22); shaved-body bars
  = conviction (1.17). These join S1 (H2/L2) / S2 (breakout-pullback) as the a-priori shortlist.
- **Shaved bodies (no tail) = urgency/conviction** in the breakout direction (signal-bar quality dimension).

### §2b.1 Book-4 chapter map (PDF page ≈ book page — navigate fast; figs are the setup atlas)
Ch1 (P.1–1.31, pp.10–33) context/countertrend/named-setups · Ch2 (2.1–2.16, pp.33–43) trendlines & channels ·
Ch3 (3.1–3.19, pp.44–56) legs, signs-of-strength, spike&channel, trending-trading-range · Ch4 (4.1–4.30, pp.57–76)
**bar-counting H/L 1-4, M2B/M2S, wedge/3-push** · Ch5 (5.1–5.14, pp.77–89) **tight range / BARB WIRE (no-trade)** ·
Ch6 (6.1–6.6, pp.90–94) **breakouts & breakout-pullbacks** (prefer PA entry on pullback > breakout entry) · Ch7
(7.1–7.7, pp.95–98) **measured moves = TARGETS** · Ch8 (8.1–8.32, pp.98–117) with-trend vs countertrend discipline ·
Ch9 (9.1–9.32, pp.118–137) **failed setups → with-trend** (failed L2/H2, 5-tick failure, failed breakout/wedge/H&S) ·
Ch10 (10.1–10.22, pp.138–157) **TRADE MANAGEMENT: entry-stop, protective stop 1-tick beyond signal bar, 6-tick-move-
for-4-tick-scalp, limit-at-EMA in strong trend, "two reasons to enter"** · Ch11 (11.x, pp.158+) open/first-hour (time-
of-day = mostly non-transferable to 24/7 crypto).

### §2c BARB WIRE / NO-TRADE ZONE (Book-4 ch5, figs 5.1–5.14 read w/ charts) — SHARPENS the market-state gate
- **Barb wire = 3+ overlapping sideways bars around the EMA, ≥1 a doji (fig 5.4/5.5).** = trap/chop; **DO NOT take
  breakout entries here** (they fail). This is the concrete, mechanizable "range/uncertainty" state of Essence #6.
- **Even inside chop, only with-EMA-direction continuation:** bull barb wire → wait an **H2 long** (fig 5.7); bear →
  an **M2S / L2 sell** (fig 5.8); barb-wire entries best **in EMA direction + after a failed countertrend breakout
  back through the EMA** (fig 5.6). Never fade barb wire blindly.
- **"The middle is bad" (fig 5.10):** mid-of-range = worst location (mirror of Volman round-number/frantic-skip). The
  time-of-day half (middle two hours) is NON-transferable to 24/7 crypto, but **mid-range = no-trade IS transferable.**
- **Big-up-big-down = indecision → trading range follows (fig 5.11/5.12):** two-sided volatility expansion predicts
  RANGE, not trend → a with-trend model must STAND DOWN after such bars, not chase. (Direct crypto gate candidate.)
⇒ Market-state gate = at least: {EMA slope/side + not-barb-wire (overlap/doji density) + not-mid-range + not-post-
big-2-sided-bar}. This is the a-priori selectivity Volman/xsm dropped; will formalize thresholds at pre-reg.

## §3 CRYPTO / michu TRANSPOSITION (as for Volman)
- Emini 5-min intraday → BTC/ETH 15m (+5m cross-check). No "open/close of day" session structure on 24/7 crypto —
  drop time-of-day setups or flag as non-transferable. 20 EMA + swing structure transpose directly.
- TAKER fees (passive-robustness); ResearchGuardian (no-op) in research, $200 LIVE immutable. Prod-engine only
  (`assemble_from_config` + `run_backtest`); NEVER bespoke sim (xs_momentum mirage lesson).
- Metric = owner's bar: net profit + survival (max_dd<100%, no blow-up); NO buy-and-hold. R:R by setup type
  (Brooks swings reward≥risk; his scalps need ~70% win — a fixed 1:2/1:1 bracket must be justified per setup).

## §5 BOOK DEEP-READ EXTRACTS (parallel prose readers, 2026-07-02)

### §5.1 Book 1 — TRENDS (read: glossary + Intro pp.4–34, Ch18 Fig18.1, Ch21 Fig21.1; ~85–90% of priority topics)
**Trader's-equation NUMBERS (the selectivity math):**
- Rule: take trade only if `P(win)·reward > P(loss)·risk` (glossary; risk=to stop, reward=to target).
- Prob guidance: uncertain→50/50; confident→60/40; "usually/likely/probably" ≡ ≥60%. Strong spike ~70–80%, but decays
  back to 50/50 fast (S/R = where 50/50 returns).
- **Scalp (target ≤ risk) needs ≥70% win → "unrealistic for most" → DEFAULT to SWING (reward ≥ risk, ideally ≥2×R).**
  This kills the naive tight-bracket: a crisp 1-tick-beyond scalp is math-unfavorable unless win≈70%. michu default =
  swing R:R ≥1:1 (justifies why R:R 1:2 in Volman was actually *generous*, not stingy — the problem was zero-info entry).
- Directional math: pick target X < height of the current breakout leg → P≈60%+; in a spike ≈70%. (Codeable: size
  target relative to the just-completed breakout leg.)
- Worked Fig18.1 (GS bull trend day): entry ~161.05, stop ~160.35 → risk 70¢ → target ≥70¢; strong-trend ⇒ P≥60%;
  took ½ off at ~2×R, trailed rest.
**Spike-and-channel (Ch21) = "the MOST COMMON trend type" — key mechanizable structure:**
- Two parts: (1) SPIKE = 1+ trend bars, little overlap, urgency, breakaway gap; (2) CHANNEL = lower momentum,
  two-sided, more overlap ("wall of worry"), usually ends at a **measured-move target, often a 3rd push (wedge)**.
- **Trade the channel like a trending trading range:** with-trend entries on pullbacks (buy below prior bars in a bull
  channel); countertrend only scalps above swing highs. The channel is the **first leg of a future trading range**;
  market usually corrects ≥25% back toward the channel START (= test of the gap → double-bottom bull flag).
- Bull channel IS a bear flag; bear channel IS a bull flag (fractal duality).
**Strong-trend / always-in checklist (pp.26–28, 307–308 — richer than EMA-slope, feeds the state gate):** big gap
open; trending H/L; most bars with-trend trend bars; little body overlap; shaved bars; measuring/micro gaps; NO big
climaxes; few large bars (**largest are countertrend TRAPS**); no big trend-channel-line overshoots; trendline breaks
correct SIDEWAYS not countertrend; failed wedges/reversals; **20 EMA-gap-bar streak**; small infrequent mostly-sideways
pullbacks; urgency (the pullback you want never comes); **no two consecutive trend-bar closes on opposite sides of EMA**.
**Trade MANAGEMENT (the most faithfully mechanizable part):** enter buy-stop 1 tick above signal-bar high; initial
stop 1 tick below signal-bar low (or wider swing stop); **take ½ off at ~2×R, trail remainder below the most recent
higher-low, move to breakeven after a pullback retests entry then makes a new high.**
**"Strong trend → you don't need a setup" (p.307):** in a confirmed strong trend, entering anytime with a small stop
is +EV; the setup only minimizes risk. (⇒ state-gate strength can substitute for trigger precision — but validate.)
**Independent confirmation of anti-trap B5:** "in the strongest trends, with-trend signal bars are WEAK and the
best-looking bars are COUNTERTREND traps; 80% of reversal attempts fail and become with-trend flags" (pp.294,298,307).
**Honest flags:** always-in flip TIMING, "lacks momentum", "urgency", "big bars are traps", spike-vs-channel-vs-range
in real time = discretionary, Brooks refuses to reduce to a rule. Crisp proxies (EMA pos, HH/HL counts, gap-bar streak)
are honest APPROXIMATIONS only. Book explicitly: a crisp trigger without context "works just enough to fool you" (p.13).

### §5.2 Book 2 — TRADING RANGES / MATH + ORDER MGMT (read: glossary + Ch21–32 in full, the priority back ~40%)
**THE MATH (the selectivity core — confirms & quantifies §0.1):**
- **Entry-cost reality (Ch27, Fig27.1) — the taker killer:** *"it usually takes a SIX-tick move beyond the signal bar
  to net a FOUR-tick scalp, and a ten-tick move to make an eight-tick scalp"* — spread/slippage eats ~2 ticks each on
  entry AND exit. On BTC/ETH perps with TAKER fees + funding this cost is larger → a ~50% base-rate fade has NO margin.
  (Same failure mode michu already measured: candlestick_reversal taker −43% / maker +1.5%.)
- **Scalp (reward≈risk) needs ~67% just to break even, ~80% to profit** (1pt target / 2pt stop worked example). **Swing
  (reward ≥ 2×risk) tolerates 40–50% win and still profits.** → default swing; naive tight-bracket scalp is a math trap.
- **Directional-probability buckets (Ch25):** ~50% mid-range/default · 60% near range extremes & with-trend pullbacks
  (MA-pullback, breakout-pullback, H2/L2) · 70–80% at a range bottom after a strong trend / with-trend momentum · ≤40%
  countertrend stop-entries & tight-range breakout attempts. **80% of breakout attempts FAIL; 80% of reversal attempts
  FAIL** (become flags). Worked: L2-short in strong bear ~70% → +0.8pt/trade over 10; 50% with 2:1 → +1pt/trade.
- **Rule:** only take setups with **≥60% prob AND reward ≥ risk (ideally ~2×)**; keep the equation positive by
  **shrinking SIZE when the stop must be wide**, never by widening the target past what the market offers.
**ORDER / TRADE MANAGEMENT (discretionary core — the most codeable pieces):**
- **Enter on a STOP for with-trend/momentum** (1 tick beyond signal bar, market must prove itself); **enter on a LIMIT
  to FADE extremes** (counter-trend, buy below prior bar near range low / short above near range high, trade SMALLER).
- Initial stop = 1 tick beyond signal bar; move to 1 tick beyond the entry bar if strong; use a **money-management stop
  ≈ avg bar height** if the signal bar is too big. Stop size often set by the day's first trade. **Do NOT tighten right
  after a doji** (one-bar range, routinely pokes a tick then resumes) — encode a no-tighten-after-doji guard.
- **Trail to 1 tick below the most recent swing low after a new high**; when it looks like a range is forming, take
  partials + switch to scalping (a range will likely hit a far trailing stop).
- **Profit target = a working limit order in the market** ("protects you from yourself"); scalps use OCO brackets
  (verify the broker cancels the sibling). Targets set by **confluence** (MA, measured move, Fib 62%, breakout test,
  prior swing). Partial schedule: **half at ~2×R, quarter at ~3×R, last runs** to a strong opposite signal/close.
- **Scaling:** with-trend adds on pullbacks = safe/institutional; counter-trend scale-into-a-loser = dangerous, Brooks
  *"not advocated"* — keep total post-add risk within normal size, know avg-entry+final-stop before starting.
**RANGE vs BREAKOUT classification (feeds the state gate — the range half):**
- Range = heavy overlap, two-sided, failed breakouts both ways, flattish MA crossed often, ~50% equidistant.
- **Tight range / barbed wire = 3+ overlapping bars incl. a doji, ≤~3pts Emini; breakout only 51–55% reliable →
  STAND ASIDE. "A tight trading range trumps everything."** (Hard no-trade block — same as §2c.)
- Breakout = strong trend bar breaks the extreme + follow-through spike; **trade the breakout-PULLBACK that holds, not
  the initial breakout bar** (80% of first breakouts fail).
**HONEST FLAGS (critical for our pre-reg framing):**
- **The probability input is EYEBALLED, not measured.** The trader's-equation is arithmetic but the 50/60/70/80%
  assignment is discretionary — Brooks' actual edge. ⇒ *"To mechanize is to build a DIFFERENT model that borrows his
  STRUCTURE; you are not implementing Brooks."* Our job = replace his eye with a measured, validated prob-estimator.
- **A fixed R:R bracket is NOT his real management** ("adjust as the equation changes each tick", "exit on strength").
  Our fixed bracket is a conservative floor, disclose it. Numbers (6/4-tick, 9-tick stop, Emini pt sizes) are
  market-specific — MUST be re-derived for BTC/ETH, never transplanted.
- **Crypto verdict (agent project-judgment, flagged non-Brooks):** the parts most likely to add value are the
  **tight-range no-trade gate + the breakout-pullback filter**, NOT the naive always-on fade (trending crypto runs a
  fader over on the 20% of breakouts that hold). Any fade backtest MUST use prod-engine + realistic fill/fee or it
  reproduces the xs_momentum mirage.

### §5.3 Book 3 — REVERSALS (read: Ch3 flagship + Ch4–10 priority chapters w/ charts; ~24% pages, ~all 6 priorities)
**Core thesis:** a reversal = a breakout THEN a failed breakout; there is **NO reliable reversal pattern**; trends have
inertia so **~80% of reversal attempts FAIL**, and a *successful* reversal usually forms a **TRADING RANGE, not an
opposite trend** → sizing a target to "opposite trend" is itself a low-prob bet (base case = test of opposite extreme).
**COUNTERTREND PRECONDITION SEQUENCE (conjunctive hard gate — ALL required; this IS the S3 spec):**
1. **Prior trend-line break, STRONG** — codifiable sub-rule: the break must **reach/exceed the 20-EMA**; if it can't
   reach the EMA the trend is still strong → take only with-trend setups, do NOT look for a reversal yet.
2. **Test of the old trend extreme** (rally/selloff back to the prior high/low, usually a channel).
3. **⚠️ Test FAILS with WEAK momentum (the crux, least codifiable = the alpha):** many overlapping bars, opposite-dir
   trend bars, 2–3 pullbacks, wedge shape, slope < original trend. If instead the test is a **tight/steep channel with
   little overlap → trend is RESUMING, do NOT fade** (wait for the channel to break + a breakout-pullback).
4. **A reversal pattern at S/R** (micro or traditional double top/bottom, or final-flag reversal). **Shape ALONE is
   never enough** (H&S without prior countertrend strength mostly fails).
5. **Strong signal bar / always-in flip** (reverses the highs+closes of many prior bars); enter on a stop 1 tick beyond.
6. **Prefer the SECOND entry** (lower-high-after-higher-high top / higher-low-after-lower-low bottom).
- **Timeframe gate:** do NOT look for reversals on a TF smaller than your trading chart ("smaller-TF reversals are
  losers"); treat sub-TF reversals as with-trend only.
**Mechanizable candidate setups (all inherit gates 1–6):** 3A Major Trend Reversal (HH→LH short / LL→HL long) · 3B
Wedge/3-push (disqualify if tight/steep channel) · **3C Double-Top/Bottom PULLBACK (top-priority: = 3-push where 3rd
push lacks momentum to make a new extreme; the 3rd push IS a breakout-pullback = one of the most reliable setups;
~60% for ≥1:1, ~70%+ if strong-breakout)** · 3D Failed-breakout / one-tick-failure (**5/9/17-tick failure = codifiable**,
Emini-specific → re-derive for BTC/ETH; enter where trapped traders' stops sit) · 3E Climactic/exhaustion (consecutive
climaxes → ~10-bar 2-leg reversal; spikes usually get RE-tested so first entry often premature).
**CRITICAL NON-FADE RULE:** a strong spike / huge volume AGAINST the trend is **usually a WITH-TREND buy, not a
reversal** ("climactic volume without bullish price action is no reason to fade a bear trend"; BSC went to zero on huge
volume with no reversal). **Volume or one big bar alone = TRAP.** A bot that fades strong spikes gets run over.
**HONEST FLAGS (faithfulness-critical):**
- **Loose-pattern mandate:** Brooks insists double bottoms need NOT be exact (2nd bottom often lower); calls strict
  "to-the-tick" definitions money-losing. ⇒ **code must test the underlying CONDITION (2 failed attempts to exceed the
  extreme, at support, after a strong trend-line break), NOT branch on pattern NAME** (double-top vs triangle vs H&S =
  "significance is the same").
- **Gate 3 is the make-or-break feature and the least codifiable** (gestalt read of test-leg momentum). Any overlap%/
  slope-ratio/pullback-count proxy WILL misclassify → must be validated empirically before trusting the trigger; do NOT
  ship a version that omits it and call it faithful (the Volman trap, restated by Brooks: reversal-bar-alone = the
  low-prob side that transfers money to experienced traders).
- Reversal mechanization is the MOST trap-prone family → for michu, treat reversal setups as LOWER priority than
  with-trend S1/S2 until the with-trend line is validated.
**Gap:** Ch24 "The Best Trades" (per-TF selectivity) NOT found in pages read — §4 scoring assembled from Ch3/8/9 prose.

## §4 STATUS / NEXT
- [x] Glossary + intro read carefully incl. Fig 1.1 (edge thesis = institutional order flow; always-in; bars;
      default=trading-range/gravitates-to-uncertainty; only 20 EMA; judge over 100 trades, gray-zone/probabilistic). 
- [x] Book 4 atlas: full chapter/figure map (§2b.1); ch1 figs 1.3–1.22 (§2b) + ch5 barb-wire figs 5.1–5.14 (§2c)
      read carefully WITH charts → market-state / no-trade-zone gate sharpened.
- [x] Book 1 prose (trends, H/L 1-4, breakouts, signal-bar QUALITY, trader's-equation MATH) → §5.1.
- [x] Book 2 prose (ranges + ORDER/SCALING MGMT + MATH) → §5.2 (the 6-tick/4-tick taker-cost + prob buckets).
- [x] Book 3 prose (reversals, countertrend conjunctive gate, best-setups) → §5.3.
- [x] Synthesized: Essence Gate (§0) + design contract (§0.1) + state gate (§2c/§5.1/§5.2) + reversal gate (§5.3).
- [x] QA co-read cross-check: §0 confirmed FAITHFUL (see al-brooks-qa-essence-gate.md); design contract locked w/ QA.
- [~] **Pre-register S1 H2/L2 with-trend pullback (+ anti-bias A/B)** — DRAFTING `research/al-brooks-s1-prereg.md`
      (with market-state hard-gate; swing R:R; NO quality-gate on with-trend per B5). → QA countersign BEFORE backtest.
- [ ] After countersign: build on prod-engine (assemble_from_config + run_backtest, NEVER bespoke sim) → OOS BTC 15m
      TAKER → QA honesty-gate. NO backtest before pre-reg + countersign. Reversal setups (S3) = LOWER priority (trap-prone).
