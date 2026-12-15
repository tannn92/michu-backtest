# QA G4 VERDICT — sign-patterns family (alpha-factory researcher #8)

QA Statistician (S4), 2026-08-29. Adversarial BLIND reproduction per protocol:
Phase A implemented from `PREREG.txt` + `alpha_lib.py` + `ARCHITECTURE.md §D`
only (`qa_harness.py`, readings R1-R8 declared in its docstring BEFORE running);
`qa_results.csv` written before opening the original `harness.py`/`results.csv`.
Phase B comparison below.

## 1. Row-by-row comparison (16 original looks)

Orientation note (convention, not divergence): the original negates LONG-LOW
alphas so its "+" row is always the declared direction; my blind harness kept
raw orientation. Mapping: original "+" = QA "−" for A2/A3/A5 (and their w7),
identical for A1/A4/A6. Original weekly = hold 7 (my R5-hold7 runs compare;
my hold-5 runs are extra QA looks, not counted against them).

| alpha | dir (orig) | hold | orig TRAIN/TEST | QA TRAIN/TEST | Δtest | class |
|---|---|---|---|---|---|---|
| A1_upfrac20 | + | 1 | −0.575 / +1.041 | −0.575 / +1.041 | 0.000 | MATCH (exact) |
| A1_upfrac20 | − | 1 | −0.341 / −1.860 | −0.341 / −1.860 | 0.000 | MATCH (exact) |
| A2_streak | + | 1 | −0.710 / −0.795 | −0.710 / −0.795 | 0.000 | MATCH (exact) |
| A2_streak | − | 1 | −0.458 / +0.186 | −0.458 / +0.186 | 0.000 | MATCH (exact) |
| A3_sign_entropy30 | + | 1 | +0.576 / −0.723 | +0.576 / −0.723 | 0.000 | MATCH (exact) |
| A3_sign_entropy30 | − | 1 | −2.125 / −0.187 | −2.125 / −0.187 | 0.000 | MATCH (exact) |
| A4_upfrac_cond | + | 1 | −1.218 / −0.779 | −1.637 / −0.486 | 0.293 | MISMATCH → resolved (see below) |
| A4_upfrac_cond | − | 1 | −0.274 / −1.260 | −0.099 / −1.617 | 0.357 | MISMATCH → resolved (see below) |
| A5_maxstreak30 | + | 1 | −0.725 / −0.078 | −0.725 / −0.078 | 0.000 | MATCH (exact) |
| A5_maxstreak30 | − | 1 | +0.118 / −0.284 | +0.118 / −0.284 | 0.000 | MATCH (exact) |
| A6_fliprate20 | + | 1 | −0.159 / −0.384 | −0.159 / −0.384 | 0.000 | MATCH (exact) |
| A6_fliprate20 | − | 1 | −1.037 / −0.183 | −1.037 / −0.183 | 0.000 | MATCH (exact) |
| A3_..._w7 | + | 7 | +1.262 / −0.456 | +1.262 / −0.456 | 0.000 | MATCH (exact) |
| A3_..._w7 | − | 7 | −1.613 / −0.029 | −1.613 / −0.029 | 0.000 | MATCH (exact) |
| A6_..._w7 | + | 7 | +0.361 / −0.522 | +0.361 / −0.522 | 0.000 | MATCH (exact) |
| A6_..._w7 | − | 7 | −0.805 / +0.215 | −0.805 / +0.215 | 0.000 | MATCH (exact) |

**Tally: 14 MATCH (bit-identical at reported precision — every field: ann, dd,
turn_yr, corr_mom, beta_mkt, resid_sharpe), 0 CLOSE, 2 MISMATCH — both
resolved to an exact named cause.**

**A4 mismatch — exact cause, verified.** PREREG says "coins with |ret20| below
the daily XS median". Blind reading R3: median over ALL coins with ret20 that
day. Original: median over that day's PIT member coins only. Re-running my
harness with the member-pool median (`qa_a4_variant.py`) reproduces the
original A4 rows EXACTLY (train −1.218/−0.274, test −0.779/−1.260, turnover
273.7/276.2, all diagnostics identical). This is a prereg ambiguity, not a
computational error; both readings produce KILL in both directions, so the
verdict is reading-invariant. Their choice (member pool = the only coins the
book can hold) is the more defensible one and is documented in their FINDINGS.

Weekly best-2 selection: independently reproduced — A3 and A6 by TRAIN net
Sharpe of the declared direction (my R6 = their choice). Note (§2) an
alternative reading exists that would have picked A5 instead of A6.

## 2. PREREG ambiguities that produced (or could produce) divergent readings

1. **A4 median pool (the one that bit):** "daily XS median" — over the full
   panel or over PIT members? Divergent readings, Δtest up to 0.36. Future
   preregs must name the pool for every cross-sectional statistic.
2. **"Weekly-rebalance" hold:** ARCHITECTURE §C names identity "hold (1/5)" but
   a week on a 7-day crypto calendar is 7. Original used hold=7. My hold=5 runs
   differ materially in TRAIN (A3 declared-dir: +0.989 vs +1.262) though all
   KILL. Preregs should state hold=N as an integer.
3. **"Best 2 by TRAIN net Sharpe":** direction pool unspecified. By declared
   direction (both of us): A3, A6. Across both directions it would be A3, A5
   (A5-antideclared TRAIN +0.118 > A6-declared −0.159) — a different pair of
   weekly looks. Verdict-invariant here, but the selection rule should name
   the pool.
4. **Gap-crossing returns:** my reading defines the return over a non-trading
   gap (compacted-close pct_change); the original excludes the first day after
   a gap (calendar-ret dropna). Numerically irrelevant on this panel — exactly
   1 gap-crossing day panel-wide, 0 among members (measured) — which is WHY
   14 rows matched exactly despite different readings. On a sparser panel this
   would diverge; preregs touching "real-day series" should specify.
5. **Zero = non-up:** does a zero-return day extend/start a DOWN streak
   (sign −1) or sit outside streaks? Both of us chose sign −1; the PREREG's
   "non-up" wording does not strictly force that.

## 3. alpha_lib observations (things both implementations could silently share)

- **No look-ahead in the money path** (checked line by line): signal through
  day t forms weight w_t; `pos = w.shift(1)` earns `ret_{t+1}`; membership uses
  ADV30 shifted 1 day; cost is charged on |Δpos| the same day the position
  change earns. Correct.
- **`neutralize()` fits beta on the FULL sample** (train+test), so
  `resid_sharpe` (a TEST diagnostic) uses a beta partly estimated in TEST.
  Mild in-sample contamination of a diagnostic only — pnl untouched. Fine for
  a kill-gate, should not be quoted as an OOS number.
- **`ls_returns` hold>1 grid is anchored at panel start** (`arange % hold`),
  so "weekly" rebalance days are an arbitrary global phase — results carry
  phase-luck for hold>1. Single phase = fine for screening; a validated
  weekly alpha should be phase-averaged.
- **Shared-harness caveat on my exact matches:** 14/16 rows bit-identical
  partly BECAUSE both harnesses import alpha_lib for panel/portfolio/stats —
  the blind part is the alpha construction (independently written per-coin
  streak/entropy/flip/window logic, which agreed to the last digit). A bug
  inside alpha_lib itself would replicate in both; my review above (plus its
  self-check vs the older volume-liquidity harness) is the mitigation, and I
  found no such bug.
- Minor: `stats()` annualizes by observation count (fine on this gapless
  member set); real-day windows vs calendar windows coincide on top-50 liquid
  coins, so this panel cannot distinguish those readings — do not reuse
  sign-feature code on illiquid universes without re-checking.

## 4. G4 verdict

**REPRODUCED-WITH-NOTES.**

The numbers are real: 14/16 looks reproduced exactly from a blind
implementation; the 2 divergent looks trace to a single documented PREREG
ambiguity (A4 median pool) and reproduce exactly under the original's stated
reading; every one of the 16 looks is KILL under BOTH readings, and I
independently confirm the G1 gates were never close (best declared-direction
TEST net Sharpe +1.04 on A1 with TRAIN −0.58 → sign-inconsistent; everything
else TEST ≤ +0.22). The family's scientific verdict — 0/16 KILL, sign
sequencing carries no deployable XS information on this universe — stands.
The NOTES are §2 (prereg-tightening inputs) and §3 (neutralize full-sample
fit; hold-grid phase anchor); none changes any verdict.

Artifacts: `qa_harness.py` (blind, readings R1-R8), `qa_results.csv` (20 rows:
16 comparable + 4 hold-5 extras), `qa_a4_variant.py` (mismatch resolution).
