# MN Cross-Sectional Momentum — 2026 Inversion Diagnosis
Campaign 5, 2026-07-04. Engine: research/strategy-fable/ (independent). Strategy: MN winners-minus-
losers, lb7 skip7 rebal7, maker 1.5bps. QA-reproduced OOS SR 1.27. Question: is the 2026 inversion
(SR −1.79, ann −26.7%) a TEMPORARY momentum-crash or STRUCTURAL death?

## VERDICT: TEMPORARY / CYCLICAL momentum-crash driven by DISPERSION COMPRESSION — NOT structural death.
Mechanism is NOT the classic Daniel-Moskowitz rebound crash; it's a low-dispersion, low-vol regime.
The pre-registered literature-standard vol-scaling fix FAILS (crash is low-vol, not high-vol); a
dispersion gate (mechanism-targeted) partially helps. Edge is expected to revive when cross-sectional
dispersion normalizes, but 2026 is live/unfinished so recovery is not yet proven.

## Q1 — Full history: negative-momentum is RECURRING, 2026 is NOT unprecedented
Yearly Sharpe: 2020 +1.46, 2021 +0.88, 2022 −0.09, 2023 +1.57, 2024 +1.89, 2025 +1.94, 2026 −1.79.
Drawdown episodes (>8%) on the equity curve:
  2020-07→10  −24.2% (89d)      | 2021-01→04 −19.1% (100d)
  2021-09→2024-03 −38.5% (888d) | 2024-05→11 −11.2% | 2025 three ~−10% dips
  2025-11→2026-07 −25.2% (226d, ONGOING)
Rolling-90d Sharpe swings −4.7..+3.7 throughout. The 2026 low (−4.71 in 2026-03) is comparable to
2021-12 (−4.25). => 20-40% momentum crashes are a RECURRING feature; 2026 is within the historical
envelope, not a new failure mode.

## Q2 — Mechanism: DISPERSION, not Daniel-Moskowitz rebound
- REBOUND conditioning (mkt down >10% & +5%/14d): momentum is STRONGER on rebounds (+29.7% SR 1.18)
  than non-rebound (+15.8% SR 0.54). The classic short-leg-rebound crash does NOT apply to crypto here.
  (Note: market drawdown-from-peak is a dead variable — alts sit permanently 57-81% below 2021 ATH.)
- CROSS-SECTIONAL DISPERSION quintiles (lagged 30d): momentum profit scales with dispersion —
  Q5-high +47.3% SR 1.04 ... Q2 −4.0% SR −0.23. High dispersion = strong momentum.
- Market VOL: non-monotonic, not a clean predictor.

## Q3 — Cyclical vs structural: CYCLICAL (dispersion compression)
- 2026 regime is LOW-dispersion (272bps, pctile 34 of history — lowest of the 3 comparison periods:
  2024-25 good=309, 2022 flat=339, 2026 crash=272) and LOW-vol (64% vs 78/88%).
- Structural-decay would look like a monotonic multi-year fade or edge-gone-at-normal-dispersion.
  Instead 2024 & 2025 were the BEST years (SR 1.89, 1.94) IMMEDIATELY before the crash — the
  "peak-then-sudden-inversion" signature of a CYCLICAL crash, not decay.
- Every prior low patch recovered (2020 crash→bull, 2022 flat→2023 +28%). Dispersion is mean-reverting.
- HONEST caveat: 2026 is the live edge of data (unfinished 226d DD); we cannot PROVE recovery. But the
  weight of evidence — recurring crashes, peak-just-before, low-dispersion mechanism — is cyclical.

## Q4 — Pre-registered crash-guard (MOMENTUM-GATE-PREREG.md, frozen before testing)
PRIMARY (literature-standard vol-scaling, TARGET=0.50): **FAILS.** 2026 stays SR −1.79; 2026 avg
exposure = 1.50 (MAXED UP, not down). Reason = diagnosis: this crash is LOW-vol, so vol-scaling
scales INTO it — the opposite of the equity-momentum-crash case vol-scaling was designed for.
Band {0.40,0.50,0.60}: 2026 = −1.79 in all. Clean failure of the designated primary.
SECONDARY (dispersion gate, half-size below trailing 252d median): **HELPS.**
  ungated:  OOS SR 1.27 | 2022 −0.09 | 2024 1.89 | 2025 1.94 | 2026 −1.79
  dispgate: OOS SR 1.62 | 2022 −0.33 | 2024 2.51 | 2025 1.75 | 2026 −0.80
  Halves the 2026 loss, IMPROVES 2024, small cut to 2025; band-robust (medwin 180/252/365 → OOS SR
  1.47-1.62, 2026 −0.48..−0.80). Added DoF: 1 threshold-window + a size choice (honest).
  BUT it does not fully rescue 2026 (still negative) and it is the SECONDARY, not the pre-reg primary.

## Bottom line for the build decision
The edge is a REAL but EPISODIC crypto momentum premium that pays ~SR 1.9 in high-dispersion regimes
and crashes ~SR −1.8 in low-dispersion regimes (recurring, mean-reverting). It is NOT dead. A dispersion-
aware sizing overlay is the mechanistically-correct risk control (vol-scaling is the WRONG tool here).
Recommendation: if built, size by cross-sectional dispersion, expect long flat/negative stretches
(current one ongoing), and forward-paper through a dispersion recovery before committing capital.
