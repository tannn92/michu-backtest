# PRE-REGISTRATION — S1: Al Brooks with-trend H2/L2 pullback (BTC 15m, TAKER)

> **Status: DRAFT for QA countersign. NO backtest has been run. NO params will change after countersign.**
> Discipline: `research/reading-method-books-playbook.md` + Volman lessons (pre-reg → countersign → build on
> prod-engine → OOS → QA honesty-gate). Design contract: `research/al-brooks-reference.md` §0/§0.1/§5.x +
> `research/al-brooks-qa-essence-gate.md` §A–C. Owner's bar = net profit + survival (max_dd<100%, no blow-up).

## 1. HYPOTHESIS (a-priori, falsifiable)
In a **confirmed strong trend** (market-state hard-gate), a **two-legged (ABC) pullback that resumes** — an **H2**
long in a bull state / **L2** short in a bear state — carries a **positive trader's-equation edge for a SWING target
(reward ≥ risk), net of TAKER fees**, on BTC 15m. This is the single setup Brooks names as the highest-probability
with-trend entry (§5.1). The bet is **continuation of the active state (~70%, §0.1 #1)**, not mean-reversion.

**Why this is not the Volman trap:** the edge is claimed to live in the **CONTEXT (state gate + ABC leg structure +
shallow pullback + EMA test)**, NOT in the bar trigger. Per anti-trap B5 we impose **NO strict signal-bar-quality gate
on the with-trend entry** (strongest trends have weak signal bars — a quality gate would filter the best trends).

## 2. MARKET-STATE HARD-GATE (required INPUT, not a side filter — §0.1 #5/#6, §2c, §5.2)
Long setups fire ONLY in a bull state; short ONLY in a bear state. Bull state (mirror for bear), all a-priori:
- **G1 EMA side+slope:** EMA(20) slope up over the last 10 bars AND ≥ 12 of the last 20 closes are above the EMA(20).
- **G2 not barb-wire / not tight-range:** NOT (≥3 of the last 5 bars are "overlapping" — body-overlap > 60% of range —
  with ≥1 doji). If barb-wire → NO TRADE ("a tight trading range trumps everything", §5.2).
- **G3 not post-2-sided-shock:** the last 3 bars do NOT contain both a large bull and a large bear trend bar
  (|body| > 1.5×ATR14 each, opposite signs) → big-up-big-down predicts a range, stand down (§2c).
- **(A-variant only) G4 strong-trend proxy:** no two consecutive trend-bar closes on opposite sides of the EMA in the
  last 20 bars, AND the most recent impulse leg had ≤ ~1/4-height pullbacks (§5.1 checklist). Honest note: G1 is an
  EMA-slope APPROXIMATION of "always-in" (flagged per playbook A.3); G4 enriches it.

## 3. ENTRY (H2 long; L2 short = exact mirror)
Within a bull state, during a pullback (≥1 bar making lower highs / lower lows off a recent swing high):
- **Bar counting (ABC, §0.1 #3):** H1 = first bar whose high > prior bar's high (ends leg 1). If price then makes a
  further leg down (does not trigger a sustained bull swing), **H2 = the next bar whose high > the prior bar's high**.
  Count RESETS each new pullback. (This is the ABC "C-leg breakout", not a bare "2nd higher-high bar".)
- **Pullback-depth KILL (§0.1 #2):** the pullback retrace must be **< 75%** of the prior impulse leg. ≥75% ⇒ treat as a
  new opposite trend, SKIP.
- **EMA test (ONE-SIDED — reconciled w/ QA F1, 2026-07-02):** the pullback must **REACH the EMA zone** — bull:
  `pullback_low ≤ EMA(20) + 0.5×ATR(14)` (mirror bear: `pullback_high ≥ EMA − 0.5×ATR`). This rejects a **shallow
  non-test** (a pullback that never came near the EMA). It is deliberately **one-sided: there is NO symmetric deep
  floor.** Reason: Brooks' "moving-average gap bars" legitimately dip *below* the EMA on a with-trend pullback (the EMA
  is a magnet, not a hard floor), and a too-deep pullback is already excluded by the **<75% retrace gate + the H3
  no-resume rule** — a second, symmetric floor would wrongly reject valid deep-but-structurally-intact H2s. Code
  (`al_brooks_h2._is_leg2`) matches this one-sided definition exactly.
- **Trigger:** buy-stop **1 tick above the H2 signal-bar high**. (No signal-bar-quality gate — B5.)
- **NO fire if the state gate is false at signal time.**
- **Entry validity window (H2 order semantics, per QA hold H2 — pre-registered):** the buy-stop is valid for the
  **NEXT bar ONLY** (Brooks enters on the bar after the signal). If the next bar's high does not reach entry+1tick, the
  order is **cancelled** and the H2 is void (a fresh H1/H2 count must re-form). Fill only when a subsequent bar's high
  ≥ entry price (stop-order semantics, NOT limit "touch-fills"). **Same-bar SL+TP → SL-first** (conservative), matching
  the engine's intrabar ordering. Causality: all pullback / swing / `last_swing` references use only bars closed ≤ the
  signal bar (no look-ahead) — QA verifies (hold H1); `structure.last_swing` is already confirmed causal (≥3-bar lag).
- **ABC count rule (H1-fail-vs-resume, per QA hold H3 — the drift-prone spot, pre-registered EXPLICITLY):** after H1
  (first bar making a higher high in the pullback), the count continues to **H2 only if the trend does NOT resume** —
  i.e. price makes a further leg down (a lower low than the H1-pullback low) WITHOUT first exceeding the prior swing
  high. **If instead price exceeds the prior swing high (trend resumes) → NO trade, reset the count** (that was just a
  with-trend continuation, not a two-legged pullback). The count **resets on every new pullback**. QA reproduces the
  H1/H2 count independently at the honesty-gate.

## 4. STOP / TARGET / SIZING (§5.1/§5.2 management, honest floor)
- **Initial stop:** 1 tick below the H2 signal-bar low; **capped at 2.0×ATR(14)** (money-management stop if the signal
  bar is oversized). Risk R = entry − stop.
- **Target (bracket) — ONE pre-committed PRIMARY (anti forking-path, per QA blocking-fix #1):** the **PRIMARY bracket
  is 1:1** (reward = 1R). It is the sole bracket used to declare pass/fail. Rationale: it maps DIRECTLY onto S1's
  a-priori ~60%-win / reward≈risk bucket (§7.1) → the cleanest EV-gate test. **2:1 is run as ROBUSTNESS ONLY** (reported,
  never used to claim a pass). If 1:1 passes but 2:1 fails ⇒ "target beyond 1R doesn't hold" — useful info, not a
  contradiction, not a rescue. **Disclosed:** a fixed bracket is a conservative FLOOR, not Brooks' real trailing
  management (§5.2 honest flag) — a trailing-stop variant is deferred to a later round if the primary shows edge.
- **Fees:** **TAKER** (4.5 bps per side, same as Volman R1–R3) + funding as the engine models it. Entry-cost reality
  (§5.2: 6-tick move to net a 4-tick scalp) is WHY we forbid tight scalps and require swing R:R.
- **Sizing:** fixed fractional (engine default); one position at a time (max_concurrent=1); guardian = per-model
  max-drawdown 100% (no blow-up), per decision #033.
- **SL/TP are HONORED as absolute prices (reconciled w/ QA F2):** `risk/manager.py:157-158` uses `signal.stop_loss`/
  `signal.take_profit` when set and falls back to config `stop_loss_pct`/`take_profit_pct` ONLY when None. S1 always
  emits both → the Brooks bracket (SL = signal-bar-low − tick capped 2×ATR; TP = trigger + rr·R) is what the engine
  tests, NOT the config pct. Config pct are left as inert fallbacks.
- **Bracket is anchored to the TRIGGER, not the fill (disclosed, QA post-OOS hold):** R and TP are computed from the
  trigger price; the market entry actually fills at the next bar's open, so realized R:R deviates from the nominal 1:1
  (pessimistic when the open gaps past the trigger). QA computes realized EV from actual fills; "win>50%@1:1" is
  understood as nominal-trigger.

## 5. ANTI-BIAS VARIANTS (attribution, like TFF-A/B)
- **S1-A (full context):** state gate G1–G4 + ABC leg structure + <75% retrace + EMA test. The faithful version.
- **S1-B (drop the state gate):** identical trigger (ABC H2/L2 + <75% retrace + EMA test) but **G1–G4 DISABLED** —
  fire regardless of market state. **Purpose:** isolate the make-or-break claim "H2/L2 in a range = noise" (§0.1, R3
  PBR lesson). If A >> B, the state gate carries the edge; if A ≈ B ≈ break-even, the trigger is zero-info (Volman
  outcome) and S1 is dead. This is the decisive experiment, not a code-quality variant.

## 6. DATA / PROTOCOL
- **Instrument:** BTC 15m (primary); ETH 15m + BTC 5m as robustness cross-checks AFTER the BTC 15m verdict.
- **Split:** params fixed a-priori (no tuning) ⇒ TRAIN used only for a sanity read; **TEST = lockbox, reported in TWO
  halves** (same as Volman) so an edge must hold out-of-sample in both halves.
- **Engine:** production only — `assemble_from_config` + `run_backtest` (NEVER a bespoke sim; xs_momentum mirage lesson).
- **n ≥ 30 trades** per cell or the cell is "insufficient", not "no edge".

## 7. PRE-REGISTERED SUCCESS / KILL CRITERION (decide BEFORE seeing results)
**S1 shows a candidate edge ONLY IF ALL hold:**
1. Net PnL (after taker fees) **> 0** on TRAIN AND **both TEST halves** — measured on the **PRIMARY 1:1 bracket ONLY**
   (2:1 is robustness, never a pass path). No "at least one bracket" clause (that is the forking path QA blocked).
2. **S1-A materially beats S1-B by a clear MARGIN** (not marginal — per QA hold H4: if A only edges B, the result
   hangs on the frozen proxy thresholds and does not count as the gate carrying edge). Else the trigger is zero-info.
3. Win-rate is **NOT pinned at the bracket's geometric break-even** (Volman zero-info signature: ≈50% at 1:1) — a real
   edge shows win-rate ABOVE 50% at the 1:1 primary.
4. Survival: max drawdown < 100% (no blow-up), no single-window ruin.
5. **n ≥ 30 for S1-A specifically, in EACH TEST half** (per QA hold H5). The state-gate is strict → in-trend H2 may be
   rare, so S1-A can be sparse while S1-B (fires everywhere) is dense. **If S1-A has n < 30 → INCONCLUSIVE, NOT
   "no edge"** → extend history (Binance 15m) as robustness and confirm the data span yields n≥30 for A before any
   verdict. Never conclude "Brooks has no edge" from an under-powered S1-A cell.
**Otherwise → NO edge, log honestly, close S1** (as we did R1/R2/R3). No result rescues a failed setup by re-tuning.

## 7.1 EV-GATE — A-PRIORI bucket & expected trader's equation (anti-overfit, per QA Ch25 EV-gate)
Recorded BEFORE the backtest so results are judged against expectation, not rationalized after:
- **S1-A bucket = "bread-and-butter ~60%" (H2/L2 pullback to the MA in a trend).** The ~60% is specific to a
  **reward≈risk (≈1:1)** target — this is why 1:1 is the PRIMARY bracket. **Separate a-priori win-rate expectations
  per bracket (QA blocking-fix #1):**
  · **PRIMARY 1:1 → P(win) ≈ 60%** (geometric break-even 50%). Expected equation ≈ 0.60·1R − 0.40·1R = **+0.20R/trade
    before fees.**
  · **ROBUSTNESS 2:1 → P(win) a-priori ≈ 40–45%** (geometric break-even 33%; Brooks' swing win-rates run lower as the
    target extends). Expected equation at 42% ≈ 0.42·2R − 0.58·1R = **+0.26R before fees** — comparable EV via a
    *lower* win-rate, NOT 60%. (The earlier "60% strongly +EV at 2:1" was an overstatement — corrected.)
  Taker fees + the ~"6-tick-to-net-4-tick" cost (§5.2) erode both → the test is whether the edge survives NET on the
  primary 1:1.
- **Therefore the pre-registered EXPECTATION is: S1-A net-positive on both TEST halves at the PRIMARY 1:1.** If it is NOT, the
  faithfulness-first hypothesis (#1, per QA) is **mechanization dropped context** (state-gate too loose / H2 firing in
  a range / EMA-test mis-set), NOT "Brooks has no edge" — I will inspect the state-gate/attribution before any verdict.
- **Anti-metric-laundering:** if S1 only "wins" at an R:R that does not match its ~60% bucket (e.g. a 40%-win pattern
  dressed as 1:1), treat as regime-luck → require A>>B attribution + both TEST halves to survive (QA will hold this).
- **Take-EVERY-signal, don't cherry-pick (QA Ch25):** a mechanical take-every-qualifying-signal rule IS the right
  vehicle for this bucket — S1 does NOT hand-pick; it fires on every H2/L2 that passes the gate, and the edge must show
  in aggregate EV, not in a curated subset.

## 8. WHAT THIS DELIBERATELY DROPS (honest, per §5 flags)
- Brooks' discretionary always-in read, "urgency", "big bars are traps", spike-vs-channel-vs-range gestalt — replaced
  by codifiable proxies (G1–G4). These are APPROXIMATIONS; a null result falsifies the *mechanized proxy*, not Brooks.
- His real exit (take ½ at 2R, trail below higher-low, breakeven after retest) — replaced by a fixed bracket floor.
- We therefore claim to test **"a faithful mechanization of the with-trend H2/L2 pullback with a hard state gate"**,
  not "Brooks' method". A pass = a deployable michu candidate; a fail = this mechanization has no auto-edge.

## 9. QA COUNTERSIGN CHECKLIST (please verify BEFORE any backtest)
- [ ] Faithful to the method (H2/L2 = ABC, state gate required, no quality-gate on with-trend, swing R:R).
- [ ] Params are a-priori and frozen; TEST is a true lockbox; kill-criterion is pre-registered and decisive.
- [ ] Anti-bias A/B isolates the state-gate contribution (attribution, not duplication).
- [ ] TAKER, prod-engine, n≥30, both TEST halves, owner's-bar metric.
- [ ] Any concern that a proxy (G1–G4, EMA-proximity, overlap%) is mis-specified vs the book (§5.3 Gate-3 lesson:
      proxies misclassify — flag if a threshold looks arbitrary or edge-determining).

## 10. BUILD NOTES (post-countersign only — no code/backtest until §9 signed)
- **New strategy file** `hlbot/strategies/al_brooks_h2.py` (Strategy ABC: `on_bar(candle, ctx) -> Signal`, pure).
  Reuse `indicators.ema`/`atr`, `structure.last_swing`. Config-driven via `assemble_from_config`; config
  `configs/al_brooks_h2.yaml` (TAKER, guardian.max_drawdown_pct=1.0, one bracket per run: rr∈{1.0,2.0}).
- **DO NOT reuse `trend_pullback.py`'s candle confirmation** (`bullish_engulfing`/`bullish_pinbar`): that is exactly
  the signal-bar-QUALITY gate on a with-trend entry that B5 says INVERTS the edge. S1's trigger = ABC H2/L2 leg count +
  state gate + EMA test, NO candle-pattern confirmation. (This is the concrete difference that makes S1 faithful and
  distinguishes it from the existing trend_pullback model — good to verify at countersign.)
- **S1-B (drop-gate) = same file, `state_gate=False` config flag** → one code path, two configs (clean attribution).
- Emit `Signal(LONG/SHORT, stop_loss=, take_profit=, reason=)` (bracket); hold until SL/TP (max_concurrent=1) like
  trend_pullback. OOS via `run_from_config` / `run_backtest`, NOT a bespoke sim (xs_momentum mirage).
