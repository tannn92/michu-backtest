# Al Brooks — QA INDEPENDENT Essence Gate (co-read cross-check)

> QA's OWN reading of the primary text, built independently BEFORE countersigning PM's pre-reg (same
> discipline as the Volman co-read). Purpose: extract the *hard-to-code* essence from the PROSE (book 1
> Introduction, pp.15–34, read w/ charts) that the book-4 atlas captions cannot carry, so I can (a) catch
> if a future mechanization drops the real edge (Volman lesson: crisp-trigger-minus-selectivity = noise),
> and (b) cross-check PM's `research/al-brooks-reference.md` §0.
> Status: book1 intro prose (pp.15–34) + glossary read. Chapters (signal-bar, trend patterns) PENDING.

## A. CROSS-CHECK OF PM'S §0 — FAITHFUL SO FAR
PM's Essence #1–#6 all confirmed against the primary prose I read independently. No divergence like the
Volman combi/p109 error. Specifically the glossary + intro back:
- #6 default=uncertainty: glossary "directional probability … hovers around 50 percent most of the time"
  (verbatim) + intro p22. Confirmed the make-or-break claim is Brooks', not PM's gloss.
- #2 countertrend-is-hard: glossary "countertrend … a losing strategy for most traders since the risk is
  usually at least as large as the reward and the probability is rarely high enough" — verbatim.
- #2 always-in-needs-a-spike: glossary "almost all of these [always-in] trades require a spike in the
  direction of the trend before traders will have confidence." Important nuance PM's §0 under-states.

## B. QUANTIFIED / MECHANIZABLE ESSENCE (my extraction — beyond PM's §0)
These are the concrete, codeable specs the atlas captions lack. In Brooks' own words (paraphrased tight):

1. **The edge is NOT 50/50 — it is ~70% CONTINUATION of the ACTIVE state (p22).** "When a market is
   trending, most attempts to reverse fail. When it is in a trading range, most attempts to break out
   fail … the odds are more like 70 percent or better that what just happened will continue to happen."
   ⇒ The mechanizable bet = continuation of whichever state we are in. This is the NUMERIC basis for the
   market-state hard-gate, not a vibe. Coin-flip logic (mean-reversion of outcomes) is explicitly WRONG.

2. **Pullback-depth KILL rule (p18).** Odds a pullback returns to the prior extreme "fall substantially
   if the pullback retraces 75 percent or more"; past that, treat it as a NEW opposite trend, not a
   pullback. ⇒ S1 with-trend entry gate: only take the pullback if retrace < ~50–75% of the prior leg.
   A deep pullback = the trend is probably already broken. Directly codeable.

3. **H1/H2/L1/L2 EXACT spec (p33–34) — the S1 trigger.** In a sideways/down move *within a bull trend or
   range*, the FIRST bar whose high > prior bar's high = **High 1** (ends leg 1). If no bull swing
   follows and it keeps going sideways/down, the NEXT such bar = **High 2** (ends leg 2). H2(bull)/L2(bear)
   = an **ABC correction**: A = leg 1, B = the H1/L1 turn, C = leg 2; the ENTRY is the breakout from C.
   H3 = usually a wedge flag; H4 can be a nested H2. Mirror for L1–L4.
   ⇒ PM's "2nd higher-high attempt toward EMA" is faithful BUT must encode (i) the PULLBACK CONTEXT (we
   are inside a bull trend/flag, not a fresh trend), (ii) the LEG/ABC structure (not merely "2nd bar with
   a higher high"), (iii) the count RESETS per pullback. A naive "2nd HH bar" trigger drops the context =
   the Volman trap. Must be checked at countersign.

4. **Reversal-bar QUALITY spec (p30–31) — the fuzzy dimension, now concrete.** Bull reversal bar minimum:
   close > open (bull body) OR close > midpoint. A-grade adds ≥1 of: open ≤ prior close AND close > open &
   > prior close; lower tail ≈ 1/3–1/2 of the bar's range with small/no upper tail; little overlap with
   prior bar(s); the NEXT bar is a strong entry bar (bull trend body, small tails), NOT a doji inside bar;
   the close reverses the closes+highs of >1 prior bar. Bear = mirror (upper tail 1/3–1/2, etc.).
   ⇒ This is a codeable signal-bar-quality filter — but see the tension in B5.

5. **⚠️ ANTI-TRAP TENSION (p27) — the most important design finding.** "In the strongest trends, the
   pullbacks usually have WEAK signal bars, making many traders not take them, and forcing traders to
   chase the market." ⇒ A STRICT signal-bar-quality gate applied to WITH-TREND pullback entries would
   FILTER OUT the very best trends. Therefore:
   - Signal-bar-quality gating (B4) belongs to REVERSAL / countertrend setups (where the bar carries the
     info), NOT to with-trend pullback entries.
   - S1 (with-trend) must weight CONTEXT — strong-trend state + shallow pullback + EMA test — OVER
     signal-bar perfection. This is exactly the nuance that separates Brooks from a mechanical
     bar-pattern EA, and the anti-Volman lesson: do not bolt one crisp bar trigger onto everything.

6. **Codeable strong-trend ("always-in") proxies (p27–28).** A trend is strong when: 20+ consecutive
   bars do not touch the 20-EMA ("20 gap bars"); NO two consecutive trend-bar closes sit on opposite
   sides of the EMA; pullbacks are small & sideways (< ~1/4 the height of the spike bar); breakout bar has
   a large body + small/no tails + volume ~10–20× the recent average; spike runs 5–10 bars w/o pulling
   back > a bar. ⇒ These give a CODEABLE strong-trend classifier that is richer than raw EMA-slope — the
   right substrate for the market-state hard-gate. (Raw EMA slope alone remains an honest APPROXIMATION,
   flag it, per playbook A.3.)

## B'. THE TRADER'S EQUATION — SELECTIVITY MATH (book 2 Ch 24–25, 28–29, read w/ charts)
The chapter both PM and I flagged as "the real edge." Brooks' probability taxonomy, extracted verbatim-tight.
This is the single most decision-relevant read: it gives an **a-priori setup→P(win) map** = an expected-value
gate we can apply BEFORE any backtest (the anti-overfit discipline — predict which setups SHOULD be positive).

**B7. The gate itself.** Take a trade only if `P(win)·reward > P(loss)·risk` — ALL THREE variables, not just
R:R. Beginner's error = considering only 1–2. **"You make money from math, not from reasons."** Probability
assignment default: uncertain → 50% (= range); setup looks good → 60%/40%; reward ≫ risk → P is usually LOW
(~40%). Edges are always small (zero-sum, institutions on the other side of every fill).

**B8. The A-grade deploy bar (Ch 25, verbatim):** "The best trades have the chance of success 60 percent or
more, and the reward is at least as large as the risk and preferably twice as big." ⇒ our deployable target =
**P(win) ≥ 60% AND reward ≥ risk (ideally ≥ 2×).**

**B9. Brooks' a-priori setup→probability BUCKETS (Ch 25) — the mechanization target list:**
- **P ≥ 60% (reward ≥ risk to break even) = the bread-and-butter, and it IS our S1/S2:**
  · High-2 pullback to the MA in a bull trend / Low-2 to MA in a bear    ← S1
  · wedge bull-flag pullback (H3) in bull / wedge bear-flag in bear
  · breakout pullback from a bull-flag breakout / mirror                  ← S2
  · High-1 pullback in a STRONG bull spike (NOT after a buy climax) / mirror
  · short top / buy bottom of a trading range, esp. a 2nd entry
  · trend reversal AFTER a strong trend-line break, at a test of the extreme w/ a good reversal signal bar
  · 3rd/4th push in a stairs pattern (test of prior push)
- **P ≈ 50% (reward ≥ 1.5× risk):** initial scale-in in a range; tight-range breakout for a large reward.
- **P ≤ 40% (reward ≥ 2× risk):** countertrend reversal — buy bottom of bear / short top of bull (small risk,
  huge reward). ⚠ In a trend, countertrend success is <30–40%: "the 70 percent certain trade was the LONG,
  buying near the top of the bull trend." Confirms market-state gate + with-trend bias.

**B10. Worked math (Ch 25):** L2 below a falling MA in a strong bear ≈ 70% for 2 pts vs a 2-pt stop → 10 trades:
7×2 − 3×2 = +8 pts, avg +0.8 pt (~$40 after commissions). Concrete positive-equation example.

**B11. ⚠️ ANTI-TRAP — the mechanization vehicle (Ch 25, decisive for us):**
- **"To trade a low-probability system, you have to take EVERY strong signal, because if you cherry-pick you
  will invariably pick the wrong cherries."** ⇒ a MECHANICAL take-every-signal system is the CORRECT vehicle
  for a low-P/high-R edge — PROVIDED the trader's equation is positive. High-P (≥60%, R≥risk) systems are
  forgiving of cherry-picking; low-P systems are NOT — so mechanization actually helps there.
- **"If the trader's equation becomes marginal, exit quickly; if negative, get out immediately, even at a
  loss."** ⇒ Brooks' real exit is dynamic; a fixed bracket is a conservative APPROXIMATION — disclose it
  (playbook A.3), it is not faithful management.
- Scalper (high-P, small-R) must take every signal + need high win-rate; swinger (lower-P, R≥2×) can
  cherry-pick. ⇒ For a fixed mechanical rule, lean to the **swing config: in-trend only, take every signal,
  reward ≥ risk, ~60% target win-rate** — this is the honest sweet spot for S1/S2.

**B12. Order/trade-management essence (Ch 28–29) — codeable defaults:**
- Initial protective stop = **1 tick beyond the SIGNAL bar**; once entry bar closes strong, trail to 1 tick
  beyond the ENTRY bar. If the signal bar is too big, use a money-management (fixed-point) stop + smaller size.
- **Entering on a pullback shrinks the stop (below the recent higher-low) at the same win-rate → strengthens
  the trader's equation.** This is *why* pullback entries (S1) beat breakout-chasing.
- "Most trades are only 60% certain at best" (Ch 29 opener) — plan for the other 40%; always have a real
  (working, not mental) stop. Wide-stop-then-tighten when entering inside a spike; cut size to hold risk const.

## C. IMPLICATIONS FOR THE EVENTUAL PRE-REG (what I will hold PM's S1/S2 to)
- **Market-state hard-gate is a REQUIRED input, not a filter** — trade with-trend ONLY when the strong-trend
  proxies (B6) fire; H2/L2 in a range = noise (the R3 PBR over-fire lesson). Non-negotiable at countersign.
- **S1 = H2/L2 must encode leg/ABC + pullback-context + <75% retrace (B2,B3)**, not a bare "2nd HH" trigger.
- **Do NOT put a strict signal-bar-quality gate on with-trend entries (B5)** — it inverts the edge. Reserve
  quality gating for reversal setups only.
- **Anti-bias variants:** A = full context (state-gate + ABC + shallow-pullback + EMA test), B = looser
  (drop one context element) — so we can attribute WHERE the edge lives, exactly as we did for Volman TFF-A/B.
- **A-PRIORI expected-value gate (B7–B9) — my key anti-overfit tool.** Before backtest#1 I will classify each
  S1/S2 variant into Brooks' probability bucket and record the EXPECTED trader's equation (S1 H2/L2-to-MA and
  S2 breakout-pullback both sit in the ~60%/reward≥risk bucket → SHOULD be net-positive *in-trend*). Then:
  · If the backtest is positive AND lands in-trend with ~55–65% win + R≈1:1–1:2 → consistent with faithful Brooks.
  · If it LOSES, faithfulness-first: first hypothesis = mechanization dropped context (market-state gate loose,
    or "H2" fired in a range, or signal-bar over/under-gated), NOT "Brooks has no edge." (Volman lesson.)
  · If it "wins" via R:R far outside the bucket (e.g. a 40%-win setup booked at 1:1) = suspect metric-laundering
    / regime luck → demand attribution + both-TEST-halves.
- **Take-every-signal, no cherry-pick (B11):** the mechanical rule must fire on EVERY qualifying setup in the
  TEST window — no post-hoc skips. Fixed bracket = disclosed approximation of Brooks' dynamic exit, not faithful.
- **Metric = owner's bar** (net profit + survival, max_dd<100%, no blow-up); TAKER fees; prod-engine only;
  a-priori params, TEST-lockbox, n≥30, both TEST halves — same honesty-gate as Volman/candlestick.

## D. STATUS / NEXT (QA independent reading)
- [x] Book 1 Introduction prose pp.15–34 (news-is-noise, gambling/game-theory→70% continuation, signs of
      strength for trend/breakout/reversal, reversal-bar quality, bar-counting H/L 1–4). Glossary.
- [x] Book 2 the MATH of trading + order/scaling mgmt (Ch 24–25 trader's-equation + probability buckets;
      Ch 28–29 limit-entry / protective+trailing stops). The two highest-value hard-to-code dims now covered:
      signal-bar QUALITY (book1) + SELECTIVITY MATH (book2). → §B'/B7–B12.
- [ ] Book 1 chapters (refinement, lower priority now): trend patterns IV (spike&channel, trending-range) to
      sharpen the strong-trend classifier; Ch 17 bar-counting to confirm the exact H/L leg logic for coding.
- [ ] Book 3: reversals + best setups (only if an S3 reversal setup gets pre-registered).
- Countersign PM's S1/S2 pre-reg against A–C + the a-priori EV gate BEFORE backtest#1. No backtest before pre-reg.
