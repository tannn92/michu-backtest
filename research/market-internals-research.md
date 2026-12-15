# Market internals as orthogonal signals — breadth & dispersion (PM, 2026-07-06)

Tested two market-INTERNAL (cross-sectional) signals as orthogonal regime filters on the majors
trend-overlay basket: **breadth** (% of the 43-coin universe above SMA200) and **dispersion**
(avg trailing-30d vol across the universe). Question: do internals add ROBUST incremental value
over the single-asset trend / vol-targeting? Faithful pos*ret-fee, majors basket 2021-2026, IS/OOS split.

## Orthogonality
- corr(breadth, BTC-own-trend) = **0.69** — correlated but not redundant; breadth carries *some*
  independent info (it can diverge: price up while breadth falls = weak rally).

## Results (majors basket, Sharpe / maxDD)
| variant | IS 2021-2023 | OOS 2024-2026 |
|---|---|---|
| overlay (#014 franchise) | **1.33 / 51%** | 0.69 / 32% |
| + breadth>0.5 timing | 1.16 / 55% | 0.92 / 20% |
| + breadth>0.4 filter | 1.19 / 48% | 0.96 / 25% |
| + low-dispersion filter | 0.99 / 55% | 1.03 / 25% |

## VERDICT — NOT robust (sign-flips across regimes)
- **Both breadth AND dispersion filters HURT in-sample (2021-2023) but HELP out-of-sample (2024-2026)**
  — opposite signs across the two sub-periods. A careless read would report "breadth lifts OOS Sharpe
  0.69→0.96!" and oversell it; the IS check exposes it as **regime-luck, not an edge** (same
  forking-paths/regime-fragility trap QA caught on xsec-momentum).
- WHY: binary internal gates flip you fully to cash → they help in the 2024-26 chop (de-risking pays)
  but cost you the 2021 bull (you sit out upside). That's just "de-risking helps in chop, hurts in
  bull" — regime-dependent, not incremental alpha. And internals are price-derived (breadth corr 0.69).
- **Contrast with vol-targeting** (`research/voltarget-overlay-research.md`): that improved BOTH IS
  AND OOS because it's a CONTINUOUS scaler tuned to a vol target, not a blunt binary regime gate.

**Conclusion:** market internals add no ROBUST orthogonal edge. The robust way to use "risk" on the
trend-exposure is continuous **vol-targeting**, not discrete internal/sentiment/calendar signals.
Reinforces the whole sweep: only risk-managed trend-exposure (#014 + vol-targeting) survives honest
IS/OOS scrutiny. Fits `[[michu-mechanical-pa-no-edge]]`. Repro: `scratchpad/breadth_research.py`.
