# BTC→alt lead-lag — VERDICT: KILL

*Opus5 subagent 2026-08-26 (PM saved the report — subagent file-write guardrail).
Pre-reg frozen first: `PREREG.md`. Evidence: `s01..s06*.py`, `lib_leadlag.py` (own OLS +
Newey-West + Driscoll-Kraay), `grid_train.csv` / `grid_test.csv` (+ `_eth`, `_oo`).
Data: 41 alts (ex BTC/ETH), Binance spot daily, TRAIN 2021-2023 (n=1095) / TEST 2024→2026-08 (n=967).*

## The decisive facts

1. **The centerpiece regression (own-momentum controlled)**: BTC-lag coefficient on TRAIN
   `b=+0.041 (t=+0.43)` — all 9 k×h cells |t| ≤ 1.06; on TEST it FLIPS SIGN to
   `b=−0.213 (t=−2.39)` while the alts' OWN momentum is the significant regressor
   (+0.128, t=+2.58). The spread form (ALT−BTC ~ BTC-lag) — the sharpest statement of
   "alts chase BTC" — is t=−1.44 TRAIN, t=+0.03 TEST. Nothing there.
2. **No lag at all**: contemporaneous corr BTC↔alts = 0.81; lag-1 corr −0.052 (inside the
   ±0.060 noise band); the PLACEBO (alts leading BTC) = −0.074 is LARGER than the signal.
   Lead-lag's required asymmetry does not exist — alts move on the same bar.
3. **Strategy grid (72 cells)**: TRAIN winners (net Sharpe up to 1.80) collapse OOS to
   ~0.0–0.13 with negative net CAGR; 0/72 TRAIN cells ever beat the own-momentum clone
   (diff t > 1: 0.0%). Primary cell net Sharpe −0.03 TRAIN / −0.15 TEST at ~190-200×/yr
   turnover (~13%/yr fees). Hit-rate 47.4%.
4. **Random-timing control B** (same |position| path, randomized direction) exposes the
   TRAIN winners' "percentile-99 skill" as the vol-scaled magnitude path (vol-targeting,
   already a known project effect), not direction: they fall to 79-85% and the
   own-momentum clone sits in the same place. TEST: all BTC cells at 50-55% = coin-flip.
5. **Not a power problem**: an injected predictor with ρ=0.06 yields t≈2.0 and net Sharpe
   1.29 in this exact sample/costs; measured t=+0.43. The only |t|>2 effect anywhere is a
   1-HOUR REVERSAL (t=−2.37 TRAIN, wrong sign for lead-lag, non-replicating, and gross
   ~32%/yr vs ~303%/yr costs at 4,669×/yr turnover).

## Honesty log (the agent's own catches)

- Found + fixed a look-ahead bug in its own next-open harness (gross Sharpe +10.0 before
  fix → null after) — doubling as a positive control: the pipeline detects real
  predictability instantly, so the nulls aren't a dead harness.
- Disclosed that the pre-reg's net-Sharpe≥0.7 gate was mis-calibrated (a ZERO-information
  predictor earns net Sharpe +0.64 on TRAIN via long-exposure to a +633% basket) —
  replaced by the random-timing percentile criterion, which STRENGTHENS the kill.
- Yearly bivariate b: 2021 +0.13 / 2022 −0.05 / 2023 −0.11 / 2024 −0.36 (t=−3.05) /
  2025 −0.21 / 2026 +0.09 → 5/7 years negative.
- ~350 formal statistics across ~15 declared families; the MAXIMUM over the whole search
  space is still a failure — nothing to cherry-pick.

## Regime confound (declared)

TRAIN = alt bull (EW basket +94%/yr), TEST = alt bear (−27%/yr) — any long-biased filter
shines in TRAIN for reasons unrelated to lead-lag; hence percentile-vs-random-timing is
the loaded criterion, not raw Sharpe. Universe is survivorship-biased (today's 43
listings) — a tailwind FOR the hypothesis; it still died.

## Residual openings (explicitly not pursued)

- Sub-hour / cross-venue lead-lag is untouched by daily/hourly data — but at 1h the cost
  profile (4,669×/yr) needs a maker-fill + latency story before signal work is worth it.
- Recommendation: DO NOT build; do not reopen with different universes/weightings/k-h
  grids — the full space was swept and is null.

Consistent with the project meta-finding: price-derived cross-asset structure on liquid
crypto collapses to common-factor beta; no incremental predictability survives an
own-momentum control.
