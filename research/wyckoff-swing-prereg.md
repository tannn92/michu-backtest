# Wyckoff-SWING (daily, higher-TF) — pre-registration (a-priori, frozen 2026-07-02)

> Motivation: prior Wyckoff test was on **15m** ("scalping noise" — the log itself says Wyckoff is inherently
> higher-TF); the **daily/swing** form — its native habitat — is essentially untested. Swing = few trades, big
> targets → structurally dodges the fee×frequency death that killed every intraday scalp. Aligns with why the
> trend-overlay (monthly, low-freq) worked. Build FAITHFULLY incl. VOLUME (Wyckoff = effort-vs-result; without
> volume it is not Wyckoff). Mainnet OFF; research validation only.

## Hypothesis
Mechanized Wyckoff **swing** setups on DAILY bars — Spring+Test (Phase-C long) and SOS+LPS (Phase-D long), plus
mirror UTAD+LPSY shorts — enter rarely and target the measured move, and produce a net edge AFTER taker fees on
BTC/ETH (fewer trades ⇒ fee is a small fraction of a large-R swing). H0: still no edge (the discretionary
volume/context read doesn't mechanize even on daily).

## Data
BTC + ETH, **daily** (resampled from binance 1m, 2020-01→2026-07 = 6.5yr, multi-regime). Taker 4.5bps + 2bps slip.
(If the probe is promising, EXTEND to more coins via Data backfill for n — pre-declared, not a fishing expedition.)

## Mechanical definitions (a-priori, FROZEN — faithful to the book, volume-inclusive)
Let `range_lookback = 60` daily bars. `vol_ma = 20`-bar average volume. All thresholds frozen below.

**Trading range detection (context, required for all setups):** over the last `range_lookback` bars, define
`RH = rolling max(high)`, `RL = rolling min(low)`, `mid = (RH+RL)/2`. Require the range to be a *consolidation*:
range width `(RH-RL)/mid ≤ 0.45` AND price spent the lookback oscillating (no strong trend: `|close - close[lookback]| / close[lookback] ≤ 0.20`).

**S1 — SPRING + TEST (Phase-C long):**
1. Spring bar: `low < RL` (breaks range low) AND `close > RL` (closes back inside) — a false breakdown.
2. Effort-vs-result (volume): the down-thrust is rejected — `close` in the **upper 50%** of the spring bar's range,
   i.e. `(close-low)/(high-low) ≥ 0.5`.
3. Test (within next 1–5 bars): a higher low that holds above the spring low `low > spring_low` **on lower volume**
   `volume < volume[spring_bar]` (supply drying up).
4. **Entry** = next bar open after a valid Test. **Stop** = below spring_low (a-priori buffer 0.5×ATR20).
5. **Target** = measured move = `entry + (RH - spring_low)` (range height projected up); OR exit on close back below RL.

**S2 — SOS + LPS (Phase-D long):**
1. SOS: a bar closes `> RH` (breakout above range top) with **wide spread** (bar range ≥ 1.5×ATR20) AND **high volume**
   (`volume ≥ 1.5×vol_ma`).
2. LPS: within next 1–8 bars, a pullback whose low holds **above RH** (old resistance = new support) on **lower volume**
   (`volume < vol_ma`).
3. **Entry** = next bar open after LPS holds. **Stop** = below the LPS low (buffer 0.5×ATR20).
4. **Target** = measured move = `entry + (RH - RL)`; OR exit on close back below RH.

**S3/S4 — mirror shorts:** UTAD (false breakout above RH, closes back inside, lower-half close) + Test; SOW+LPSY
(breakdown below RL wide+high-vol, then lower-high pullback below RL on low vol). Same geometry mirrored.

## What we DO / DON'T claim
- CLAIM: net-positive AFTER taker fees on TRAIN + OOS, with reward:risk of the swing carrying the (few) trades.
- Honest metric: net return, PF, **per-trade expectancy in R**, maxDD, n. Because n is small, report **n and CI**;
  if n < 30 per side → INCONCLUSIVE (extend to more coins, pre-declared), never over-claim on a handful of trades.

## Robustness / OOS (pre-declared)
- Split TRAIN 2020→2023 / TEST 2023→2026.
- Param band sanity: range_lookback ∈ {40,60,80}, vol thresholds ±25% — improvement must not hinge on one setting.
- Compare vs buy-and-hold AND vs the trend-overlay (is Wyckoff-swing ADDING over just holding-in-uptrend?).

## PASS / KILL
- PASS: net > 0 after taker on TRAIN + TEST, per-trade expectancy > 0 in R with n ≥ 30/side (or pooled across coins),
  survives the param band, and **beats buy-and-hold on risk-adjusted** (else it's just long-beta). → QA honesty-gate.
- KILL/INCONCLUSIVE: net ≤ 0 after fees, OR expectancy ≈ 0 (zero-info again), OR n too small to conclude even pooled.

## Honest priors / caveats
Wyckoff's edge lives heavily in the discretionary **volume/context** read (the fuzziest to mechanize) — so a null is
plausible and would be reported faithfully as "the *mechanization* fails," not "Wyckoff is dead" (per
[[feedback-reading-method-books-protocol]]). But the fee×frequency headwind is removed and TF matches the method, so
the prior is materially better than the intraday scalps. Only ~6yr crypto, BTC/ETH survivors — n is the binding
constraint. Engine-only lesson: a promising pandas probe MUST be reproduced independently (QA) before belief
([[michu-xsmomentum-sim-artifact]]).

---

## ADDENDUM (2026-07-02) — added faithful setups for FIDELITY + n (a-priori, frozen BEFORE seeing their results)
First probe (S1 spring / S2 sos / mirrors) = real gross edge (PF~2.4, net≈gross) but INCONCLUSIVE (n=51, only pooled
TEST n=39). Owner directive: refine MORE FAITHFULLY to the Wyckoff schematic (adds distinct entries AND n). These are
motivated by the book (`wyckoff-models.md`: SC/AR/ST Phase-A stopping action; re-accumulation), NOT fit to the numbers.
Same frozen discipline: gross-PF>1 + net>0 + n≥30/cell-or-pooled + beat-B&H-risk-adjusted + QA independent repro.

**S5 — Selling Climax + Secondary Test (Phase A→B long):**
1. SC (stopping action): a bar with `low < RL` (new range low), **climactic volume** `volume ≥ 2.0×vol_ma`, wide spread
   `(high-low) ≥ 1.5×ATR20`, closing upper-half `clp ≥ 0.5` (lows rejected).
2. AR: within next 1–5 bars a higher-high forms (demand stepped in).
3. ST: within next 3–10 bars price re-tests down but **holds above SC low** (`low > SC_low`) on **lower volume**
   (`volume < vol_ma`) — supply exhausted.
4. Entry = t+1 open after ST. Stop = SC_low − 0.5×ATR20. Target = `entry + (RH − SC_low)`; or exit close < SC_low.
Mirror: Buying Climax + Secondary Test (short).

**S6 — Re-accumulation / Re-distribution (range WITHIN a trend → continuation):**
The base filter `trend ≤ 0.20` excludes ranges inside a trend (= re-accumulation, which Wyckoff explicitly covers).
S6 = the SAME spring (S1) and SOS+LPS (S2) geometry BUT allowed when the larger context is trending: replace the
"no-trend" gate with **`close > SMA200` (long, re-accumulation) / `close < SMA200` (short, re-distribution)** while a
smaller `range_lookback`-bar consolidation (`width ≤ 0.45`) still holds. Labeled as its own family. This also composes
with the validated [[michu-trend-overlay-pass]] (with-trend Wyckoff = context-stacking). Entry/stop/target as S1/S2.

**Volume (effort-vs-result) refinement:** SC requires the climactic-volume test above; Springs/Tests keep the
lower-volume-on-test rule; SOS keeps wide-spread+high-volume, LPS keeps low-volume-pullback. Report each family's n
separately so a weak family can't hide inside the pool.

---

## ARBITER LOCK (2026-07-02, per QA pre-gate countersign — frozen BEFORE the 4h/multi-coin numbers land)
QA flagged the S5/S6 addendum as data-triggered (added after the first probe's PF~2.4/n=51) → multiple-comparison risk.
Locked a-priori, before any new number:
1. **PRIMARY = S1 (Spring+Test) + S2 (SOS+LPS) + their mirror shorts** (the ORIGINAL pre-addendum set). PASS is decided on
   the PRIMARY only. **S5/S6 are SUPPORTING** (extra fidelity/n), reported separately, and CANNOT create a PASS alone.
   (Empirically already confirmed: S5≈zero-info, S6_reaccum −0.90/7-losers, S6_redist noise → they diluted the pool; scoping
   to S1+S2 is both a-priori-principled AND empirically-supported. S5/S6 excluded from the core run, flag OFF.)
2. **Leave-best-family-out:** any pooled expectancy is reported AFTER removing the single strongest family; the pool must
   survive. If one family carries the pool → downgrade to INCONCLUSIVE.
3. **Per-family n is the unit, not the pool:** report n per family; a pooled n≥30 spread over 6 families (~5 obs each) does
   NOT confer significance on any one effect. A family with n<30 is INCONCLUSIVE regardless of a pretty pool.
4. **TEST honesty:** 2023-2026 is genuine OOS for S5/S6 (frozen before they ran) but only **QUASI-OOS for S1-S4** (the first
   probe already saw their PF2.4). State this plainly. The **multi-coin extension (SOL/XRP/AAVE/NEAR, coins the strategy has
   NEVER seen) is the PRISTINE OOS** — the real independent-n + clean-holdout test; 4h is a TF-robustness check (partially
   correlated samples, not independent n).

**QA PASS conditions (when the gate is sent):** independent-runner reproduce match + full causality audit + PRIMARY(S1+S2)
net>0 after taker on TRAIN & TEST + per-trade expectancy>0 in R at n≥30 for the PRIMARY (not pool-borrowed) + beat-B&H
risk-adjusted + leave-best-family-out pool survives + param-band robustness. Missing n → INCONCLUSIVE (extend coins,
pre-declared). Null = "the mechanization fails," NOT "Wyckoff is dead." Mainnet OFF, no auto-live.

## ARBITER LOCK — multi-coin additions (2026-07-02, per QA, frozen before pristine-coin numbers)
5. **Leave-one-COIN-out:** pooled OOS across {BTC,ETH,SOL,XRP,AAVE,NEAR} must survive removing the single strongest-
   contributing coin. If one coin carries the pristine set → INCONCLUSIVE. Report per-coin n + expectancy.
6. **Pristine ≠ survivorship-free:** SOL/XRP/AAVE/NEAR all survived to today. "Pristine-OOS" means the strategy never saw
   them (anti-OVERFIT ✓) but they are NOT survivorship-free. For a LONG-BIASED Wyckoff-swing, survivorship inflates
   IN-FAVOR (opposite of the trend-overlay, where survivorship dampened the DD-claim). State this plainly to the owner:
   pristine = anti-overfit, NOT anti-survivorship.
7. **4h is NOT independent confirmation:** same price series, partially-correlated with daily → TF-robustness only. PASS/FAIL
   is decided on the daily PRIMARY(S1+S2) + the pristine-coin set. A pretty 4h must NOT compensate for a weak daily.

## ARBITER LOCK — within-primary (2026-07-02, per QA, frozen before multi-coin numbers)
8. **Leave-one-out WITHIN the primary:** report S1-alone AND S2-alone, not just the S1+S2 pool. If S2-SOS carries and
   S1-spring ≈ zero, the honest claim is "edge = S2-SOS", a single-setup bet (weak — one setup is easily past-luck),
   NOT "Wyckoff-swing family validated." Can still PASS but must be labelled narrowly.
9. **Shorts must clear TRAIN first (no in-sample rejection carried to TEST hoping for a flip = data-dredging):** a side/
   family that is net-negative on TRAIN is dropped; keeping it for a possible TEST flip is forking-path. The 4h probe
   already shows **shorts net-negative on TRAIN (gross-PF 0.92)** → **shorts DROPPED; PRIMARY = LONGS-ONLY (S1+S2 long).**
   The honest claim is long-side only; short-noise must not dilute either direction.

## ARBITER LOCK — portfolio redundancy (2026-07-02, per QA #10, frozen before multi-coin numbers)
10. **Portfolio-incremental test (not just beat-B&H/beat-overlay-standalone):** if the surviving edge is S2-SOS-long =
    with-trend beta ~identical to the validated [[michu-trend-overlay-pass]], then "beat B&H" is insufficient. Deploy
    question = does it ADD incremental on the SAME capital: (a) correlation of S2-long returns vs the trend-overlay;
    (b) does a combined sleeve raise risk-adjusted ABOVE the overlay alone. If it is just a sparse version of the same
    beta (high corr, no combo lift) → honest verdict = **"re-derivation of the existing with-trend beta, NOT a new edge"**
    even with standalone PF>1. Avoids double-counting one beta as two "edges." (Sharpens the pre-reg's "ADDING over
    holding-in-uptrend" into a concrete portfolio test.) **Arbiter now comprehensively locked (conditions 1–10).**

---

## OUTCOME (2026-07-03): PROMISING-NARROW / INCONCLUSIVE — parked (owner call), pristine-coin test not run
Owner chose to consolidate rather than wait on the Data-blocked pristine-coin test. Honest state:
- **NOT zero-info, NOT fee-killed (the key positive):** the CORE S1(Spring)+S2(SOS/LPS) have gross-PF>1 consistently
  across TRAIN+TEST on daily (S2 gross 6.9/9.3, S1 2.8) AND persist at 4h (pooled gross 1.68, net 1.57 — fees start to
  bite but don't kill). Qualitatively different from every intraday scalp (those were gross-PF≈1.0). The swing thesis —
  "few trades, big measured-move targets dodge fee×frequency" — is validated on the fee axis.
- **BUT narrow + unconfirmed:** the edge concentrates in **S2-SOS-long** (S1-spring marginal; shorts net-negative on
  TRAIN = dropped; S5/S6 addendum diluted/rejected). S2-SOS = breakout-above-range + LPS-pullback = **with-trend
  continuation** — the SAME family as the validated [[michu-trend-overlay-pass]]. Likely a **re-derivation of the
  existing with-trend beta, not a new independent edge** (QA lock #10 — not tested: Data-blocked).
- **n INCONCLUSIVE on independent data:** daily n<30/family; 4h n is large but partially-dependent (same 2 coins). The
  decisive PRISTINE multi-coin test (SOL/XRP/AAVE/NEAR) was **never run — the alts have no 1m in-store and Data did not
  backfill them** (unresponsive). Also raw returns (+1018% @4h) are a full-notional compounding artifact; real read =
  PF/expectancy + brutal DD (−39..−65%).
- **Verdict: promising-but-narrow, parked pending pristine-coin data.** Reusable: `research/wyckoff_swing_test.py`
  (parameterized `--symbols --tf`, S5/S6 behind `--addendum`), ready to run the moment SOL/XRP/AAVE/NEAR land. Arbiter
  fully locked (conditions 1–10) so a future run is drop-in. Faithfulness protocol: this is "the mechanization is
  narrow/unconfirmed," NOT "Wyckoff is dead." Mainnet OFF.
