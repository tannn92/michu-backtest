# FINDINGS — interactions family (declared double-sorts), researcher #10

Run 2026-08-29 · `PYTHONPATH=. .venv/bin/python research/alpha-factory-2026-08/interactions/harness.py`
Harness: canonical Tier-1 `alpha_lib` (PIT top-50 ADV30 shift-1, tercile L/S gross 1.0,
6.5bps/side, TRAIN 2021-2023 / TEST 2024→2026-08-25 panel end). Artifacts: `harness.py`,
`out_run.txt`, `results.csv` (24 rows, uniform `al.RESULTS_COLUMNS`).

## FAMILY VERDICT: 0/12 — ALL KILL. The interaction thesis fails: 5 of 6 conditioned
## versions are WORSE than their own unconditioned base on TEST. Conditioning here is
## decoration, exactly the failure mode the PREREG warned about.

## Prereg fidelity

Implemented EXACTLY the frozen list: 6 interactions + 4 unique bases + 2 weekly
(hold=5) variants of the best-2 conditioned by TRAIN net Sharpe (selection rule was
frozen in PREREG; it picked I2, I1). Nothing added, no per-cell signs, no cells
invented after results. Ambiguity → most literal reading, documented here:

- Median split = pct-rank of conditioner among that day's ~50 members; low half
  `rank <= 0.5`, high half `rank > 0.5`; NaN-conditioner coins drop from both halves.
- Conditioning implemented as a signal transformation feeding `al.evaluate`: signal
  masked (NaN) outside the selected half, so `ls_returns` pct-ranks within the ~25-name
  half → terciles ~8-9/leg (verified in out_run.txt: interactions long-leg ~8.7-9.0,
  bases ~17).
- `crashz3` z uses same-day vol20: `z_t = ret_t / vol20_t`, `crashz3 = min_3(z)`.
- Directions fixed a priori: signals oriented so results.csv direction `+` IS the
  prereg direction (rev5 fed as −rev5 = long losers; crashz3 fed as −crashz3 = long
  most-crashed). The `-` rows exist only because `evaluate()` always scores both.
- No BLOCKED-DATA legs: all 8 ingredients computable from close/qvol + EW mkt series.

## Results — one line per scored series (prereg direction, hold=1 unless noted)

| series | TRAIN SR | TEST SR | resid SR | verdict | kill-type |
|---|---|---|---|---|---|
| B1_mom30 | +0.40 | +0.12 | +0.07 | KILL | 4 redundant-momentum (corr_mom .56; mom dead in TEST; gross TEST only +0.30) |
| B2_rev5rev | −1.22 | −0.61 | −0.87 | KILL | 1 zero-info-gross (gross TRAIN −0.70 / TEST −0.16: 5d reversal simply doesn't exist here) |
| B3_updayfrac20 | −0.58 | +1.04 | +1.02 | KILL | 3 killed-by-tail + G1 sign-flip (deep-dive below) |
| B4_crashbounce | −0.73 | −0.15 | −0.12 | KILL | 1 zero-info-gross (gross TEST +0.41, TRAIN +0.03) finished by 2 costs (261x/yr) |
| I1_mom30_in_lowvol20 | +0.21 | +0.53 | +0.52 | KILL | 2 killed-by-costs (gross TEST +0.96 → net +0.53 at 131x/yr ≈ 8.5%/yr drag); fails absolute bar |
| I2_mom30_in_hivolz | +0.88 | −0.73 | −0.91 | KILL | 1 zero-info (TRAIN +0.88 → TEST −0.73 sign-flip = pure overfit); also fails corr_mom .51 |
| I3_rev5_in_hiamihud20 | −0.46 | −0.34 | −0.38 | KILL | 1 zero-info-gross (gross ≈ 0 both splits) |
| I4_mom30_in_lowbeta60 | −0.22 | −0.44 | −0.50 | KILL | 1 zero-info-gross (gross TRAIN +0.06 / TEST −0.21) |
| I5_upday_in_smallabsmom30 | −1.02 | −0.27 | −0.29 | KILL | 1 zero-info-gross (gross TRAIN −0.22) + 2 costs (250x/yr) |
| I6_crash_in_hivolz | −0.75 | −0.09 | −0.07 | KILL | 1 zero-info-gross (gross TRAIN −0.13, TEST +0.31) + 2 costs (305x/yr) |
| I2_mom30_in_hivolz_w5 (hold 5) | +1.21 | −0.61 | −0.67 | KILL | 1 (weekly hold makes TRAIN overfit LOOK better, TEST unchanged-negative — confirms I2 = luck) |
| I1_mom30_in_lowvol20_w5 (hold 5) | +1.12 | +0.66 | +0.65 | KILL | 2 (cost relief 131→58x/yr lifts net +0.53→+0.66; still far below bar) |

(Gross figures from the labeled DIAGNOSTIC block in out_run.txt — deterministic cost
add-back `net + turnover×cost` on already-scored series, needed to separate taxonomy
type 1 from type 2. No new signals or cells were computed.)

## INTERACTION BAR (conditioned must beat own base by ≥ +0.3 TEST net SR)

- I1 vs B1: +0.411 → beats base — the ONLY one; but absolute TEST 0.53 fails G1.
- I2 vs B1: −0.848 · I3 vs B2: +0.271 · I4 vs B1: −0.557 · I5 vs B3: −1.313 ·
  I6 vs B4: +0.058 → all redundant-decoration.

5/6 conditioners subtract value on TEST; the median-split machinery mostly just
halves breadth (√2 penalty) and raises turnover.

## Deep-dive (mandated for TEST SR ≥ 0.8): B3_updayfrac20 `+`

- Per-year SR: 2021 +0.41 · 2022 −0.68 · 2023 −2.40 · 2024 +0.26 · 2025 +0.60 ·
  2026 +2.32. A −2.40 year inside TRAIN and everything carried by 2026 partial-year.
- Crash-strip: drop top-20 TEST pnl days → **+1.04 becomes −0.48**. The entire TEST
  edge lives in 20 days out of 969. Same signature that killed xs-funding-carry.
- resid_sharpe +1.02 ≈ raw 1.04 (corr_mom 0.22): NOT momentum in disguise — but that
  only means the tail-luck is orthogonal to momentum, not that it's tradeable.
- G1 already kills it mechanically: sign(TRAIN −0.58) ≠ sign(TEST +1.04).
- Verdict: kill-type 3 (tail) + regime-flip. Not a resurrection candidate.

## Look accounting vs DSR — the PREREG's own warning, made explicit

- **Scored looks: 24** = (4 bases + 6 interactions + 2 weekly) × 2 directions, all in
  `results.csv`. No unscored computed looks: the mirror half of each median split was
  never evaluated, no alternate windows/splits/signs were tried, and the weekly pair
  was picked by the frozen TRAIN-Sharpe rule (all 6 candidates already counted).
- `family_dsr` on the family's best look (B3 `+`, TEST SR 1.04, n_trials=24):
  **DSR = 0.33** (psr_vs_zero 0.96, sr0 daily 0.0684, skew +1.5, kurt 15.3, n=969).
  Far below the 0.95 gate. With 24 trials and this fat-tailed pnl, the DSR-implied
  hurdle sr0 annualizes to ≈ **1.31 TEST Sharpe** — i.e., even the family's single
  G1-shaped number (1.04) is comfortably explainable as the best of 24 draws. Nothing
  here gets near what the multiplicity budget demands.

## Anomalies / notes for PM

1. **I1 (mom30 within low-vol20) is the only structured positive**: beats its base
   (+0.41), positive gross in BOTH splits (TRAIN +0.59 / TEST +0.96 gross), improves
   with weekly hold (net +0.66), momentum-clean (resid ≈ raw). It is still a clean
   KILL under the frozen bar and under DSR (best-of-24). Recording the fact, not
   promoting it — any revival would be a NEW prereg (low-vol-momentum is also close
   to known franchise territory: quality-momentum/low-vol tilt).
2. I2 is a textbook overfit exhibit: best TRAIN of the family (+0.88, w5 +1.21) and
   worst TEST (−0.73). Good graveyard specimen for "conditioning on volume-surge".
3. B3 updayfrac20's +1.04 TEST is a 20-day tail artifact (crash-strip −0.48) with a
   TRAIN sign-flip — do not let the headline number into any ensemble discussion.
4. Panel loaded 678/684 syms, members/day ~50 in TEST; leg sizes matched PREREG
   expectation (~8/8 in halves).
