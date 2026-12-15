# SIGN-PATTERNS family — FINDINGS (researcher #8)

Run 2026-08-29 via canonical `research/alpha-lab/alpha_lib.py` (PIT top-50 ADV30
shift-1, tercile L/S gross 1.0, 6.5bps/side, TRAIN 2021-2023 / TEST 2024→2026-08,
run ONCE). Panel: 678 syms × 2545 days, ~50 members/day in TEST.
Full log: `out_run.txt` (incl. a gross/cost=0 decomposition of the same frozen
signals — a taxonomy decomposition, not extra looks). Results: `results.csv`.

**Multiplicity (honest look count): 16** = 6 daily alphas × 2 directions
+ 2 weekly variants × 2 directions (weekly pair = best-2 by TRAIN net Sharpe of
the declared direction, per PREREG: A3, A6). No other variants were run.

## Literal-reading choices (PREREG ambiguities)
- "day counts only where quote-volume>0": used the panel's real-day filter
  (base_volume>0 AND trades>0 — subsumes qvol>0); sign features computed on each
  coin's compacted real-day return series, reindexed to calendar. The first real
  day after a data gap has undefined return and is excluded from the sign series.
- Zero return = non-up: day sign is +1 if ret>0 else −1.
- A4's "daily XS median" of |ret20| taken over that day's PIT member coins
  (the only coins the book can hold); strict `<`. ret20 = 20-real-day pct change.
- LONG-LOW alphas negated so evaluate()'s "+" row is always the declared
  direction; the "−" row exists because the harness reports both (counted in
  multiplicity, never used to flip a verdict).
- A5 maxstreak30 = rolling 30-real-day max of running |streak| length ending in
  window (PREREG's declared definition).

## Verdicts (declared direction; kill-types: 1 zero-info-gross · 2 costs/fill · 3 tail · 4 redundant-mom · 5 self-gating)

| alpha | dir (declared) | TRAIN net | TEST net | TEST gross | resid_sharpe | verdict |
|---|---|---|---|---|---|---|
| A1_upfrac20 | + long-high | −0.58 | **+1.04** | +1.42 | +1.02 | KILL — sign-inconsistent (TRAIN gross −0.07 = type 1 in TRAIN); TEST is 2026-concentrated regime luck (below) |
| A2_streak | + long deep down-streaks | −0.71 | −0.80 | −0.31 | −0.80 | KILL type 1 — declared reversal prior refuted: down-streaks CONTINUE (echoes volume-liquidity "dump continues") |
| A3_sign_entropy30 | + long low-entropy | +0.58 | −0.72 | −0.24 | −0.73 | KILL type 1 (OOS) — TRAIN gross +1.29 was a train-only mirage; sign flips in TEST |
| A4_upfrac_cond | + long-high | −1.22 | −0.78 | +0.02 | −0.79 | KILL type 1, finished by type 2 (turn 274/yr ≈ 18%/yr drag) |
| A5_maxstreak30 | + long low-streakiness | −0.73 | −0.08 | +0.10 | −0.08 | KILL type 1 — zero-info gross both splits |
| A6_fliprate20 | + long choppy | −0.16 | −0.38 | +0.05 | −0.38 | KILL type 1 + type 2 (gross ~0, 176/yr turn ≈ 11%/yr drag) |
| A3_sign_entropy30_w7 | + hold=7 | +1.26 | −0.46 | −0.32 | −0.47 | KILL type 1 (OOS) — weekly makes the TRAIN mirage prettier (net +1.26!) and TEST no better; textbook overfit-to-train |
| A6_fliprate20_w7 | + hold=7 | +0.36 | −0.52 | −0.38 | −0.51 | KILL type 1 |

PREREG redundancy rule (mean daily XS Spearman of alpha ranks vs mom7 ranks):
max was A1 at +0.30 — nowhere near the 0.8 kill bar; no alpha killed as
redundant. G1 corr_mom/beta_mkt gates were never binding (max |corr_mom| 0.29,
max |beta_mkt| 0.05).

## A1_upfrac20 deep-dive (only look with TEST ≥ 0.8 in declared direction)
Per-year TEST net pnl: 2024 Sharpe +0.26 (+5.2%), 2025 +0.60 (+17.7%),
**2026 +2.32 (+55.0%)** — the whole TEST result is one 8-month 2026 regime.
TRAIN gross is −0.07 (zero info for 3 years), so G1's sign-consistency gate
kills it correctly.
- resid_sharpe interpretation: resid +1.02 ≈ test +1.04 (corr_mom 0.22,
  rank-Spearman +0.30) — it is **NOT momentum in disguise** (not type 4). What
  it is: a 2026-only "grinders" regime, structurally similar to the
  volume-liquidity family's Amihud-premium kill (TRAIN ~0 / one-regime TEST).
- Family DSR on this top look with n_trials=16: **0.41** — under a coin-flip
  once multiplicity is priced. Not deployable, not a near-miss.
- The "−" direction (short grinders) is strongly negative every TEST year
  (−1.86 overall) — the long-high orientation is the right prior, but it only
  pays in one regime.

Note: A1's two directions are both negative in TRAIN (net) — not a bug: gross
TRAIN ≈ 0 and each direction pays its own turnover, so both nets are < 0.

## Family verdict
**0/8 KILL.** The sequencing of return signs, magnitude-free, carries no
deployable cross-sectional information on this universe: five of six base
alphas are zero-info at the GROSS level in TEST (|gross Sharpe| ≤ 0.31), the
one gross-positive TEST look (A1) has a dead TRAIN, single-regime pnl and DSR
0.41, and the reversal prior on down-streaks (A2) is outright backwards —
down-streaks continue. No candidate advances to G2/G3.

Anomalies / for the record:
- mom7 benchmark itself is weak here (TRAIN +0.15 / TEST +0.12), consistent
  with the 2026 sweep's momentum findings.
- A3's weekly TRAIN net +1.26 with TEST −0.46 is the family's sharpest
  cautionary exhibit: had TRAIN been the selection stage of a non-preregistered
  workflow, this would have shipped a losing strategy.
- If anyone revisits: the only thread with any life is A1-long-high as a
  2026-regime observation (grinders outperforming); forward-only monitoring,
  not a candidate.
