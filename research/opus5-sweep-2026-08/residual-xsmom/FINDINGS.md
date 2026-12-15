# Residual (beta-adjusted) XS momentum — VERDICT: KILL (wrong medicine, wrong diagnosis)

*Fable fork 2026-08-26 (PM saved the report — subagent guardrail). Pre-reg `PREREG.md`
frozen first. Evidence: `resid_xsmom.py`, `control_curated43.py`, `out_main.txt`,
`out_control.txt`, `out/` (24 weekly-series CSVs). Panel: 703 survivorship-free perps,
PIT top-50/top-100 by ADV, tercile LB7/SKIP7 (incumbent spec mirrored).*

## Why it dies (frozen scorecard)

- Criterion 3 (DECISIVE): the equity playbook assumes momentum crashes are COMMON-FACTOR
  snapbacks → residualizing fixes them. Decomposition of the 2026 loss: PIT top-100
  gross −4.6% = factor **+3.9%** + idiosyncratic **−8.6%**; curated-43: factor −1.2% +
  idio −3.6%. The crypto 2026 crash is majority **idiosyncratic** → residualization is
  near-neutral (curated: −0.87 → −0.72, only +0.15). FAIL.
- Criterion 2: 2026 improvement < +1.0 SR everywhere. FAIL.
- Criterion 4: raw 2026 flips sign between top-50 (+0.58) and top-100 (−0.47). FAIL.
- Max weekly t-stat OOS across all 24 cells + 4 controls ≈ 1.56 — nothing clears even a
  single 5% test, let alone 24-cell multiplicity. The prettiest cell (res_btc top50
  quintile 2026 SR 1.86) is best-of-24 with an insignificant pre-crash — noise.

## The two findings MORE valuable than the verdict

1. **The "2026 momentum crash" is largely a curated-43-universe ARTIFACT.** Same
   harness, same spec: the crash reproduces on the curated 43 (−0.87, matching the
   incumbent verdict's −1.79 direction) but does NOT reproduce on the PIT top-50
   (+0.58). Mirror image of the funding-carry lesson: the curated-43 universe distorts
   every cross-sectional result — this time making 2026 look WORSE than PIT reality.
   → The incumbent xsec-momentum verdict's "temporal weakness" is partly a universe
   effect, not purely a regime effect.
2. **The equity crash mechanism does not transfer to crypto**: 2026 losses are
   idiosyncratic, consistent with REGIME-DIAGNOSIS.md's low-dispersion/reversal story
   remaining the better explanation.

Net: XS-mom stays what QA demoted it to — a weak, regime- AND universe-dependent
tendency, not deployable. The ensemble pre-reg gains NO eligible component.

Forking paths: 24-cell declared grid + 4 controls + 2 decompositions, 0 post-hoc
variants. Caveat: funding unmodeled (both signals equally affected — conclusions are
about the raw-vs-residual DIFFERENCE); fixed weights within week (incumbent convention).
