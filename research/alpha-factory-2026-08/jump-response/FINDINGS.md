# FINDINGS — jump-response family (alpha-factory researcher #9)

Date: 2026-08-29. PREREG frozen 2026-08-26 (PREREG.txt, unchanged). TEST run ONCE.
Harness: canonical Tier-1 lab (`research/alpha-lab/alpha_lib.py`) — PIT top-50 ADV30
shift-1, tercile L/S gross 1.0, 6.5bps/side, TRAIN 2021–2023 / TEST 2024–2026-08-26.
Run artifacts: `harness.py`, `out_run.txt`, `results.csv` (16 rows).

## Literal-reading / implementation choices (PREREG ambiguities, documented per rules)

1. **Eligibility**: PREREG says ">=100 real-trading days"; the canonical lab
   `build_base()` requires 60d of returns (+30d ADV, PIT-shifted). Task directive says
   use the lab harness as-is → used 60d, deviation noted here. Effect: a handful of
   young coins enter ~40d earlier; does not change any verdict direction (all margins
   are large).
2. **Windows are calendar-day** (panel is `asfreq('D')`; non-real-trading days have
   NaN ret and can never be jumps).
3. **A2/A3**: event day s in [t-90, t-4], fwd3(s)=mean(ret_{s+1..s+3}) realigned to
   s+3 then `shift(1).rolling(87, min_periods=2)` — only positive shifts, no
   look-ahead by construction; >=2 events else NaN, as pre-registered.
4. **A5**: min(90, days since last jump); "no jump yet observed" ⇒ 90 (the cap);
   NaN while sigma60 undeterminable (first 61 obs).
5. **Frozen signs are baked into the alpha** so direction "+" in results.csv == the
   pre-registered claim; "−" is `evaluate()`'s mechanical anti-look.
6. **Best-2 for weekly variants** selected by TEST net Sharpe at the frozen sign
   (A3, A4), exactly the pre-registered 8-evaluation pool.

Sanity: 678 syms × 2545 days, ~50 members/day 2024+; jump rate ≈ 19 jump-days/coin/yr
(≈5%/day, vs 4.6% for Gaussian 2σ — sane), 57% up-jumps. Controls: mkt TRAIN +0.70 /
TEST −0.40; mom7 TRAIN +0.15 / TEST +0.12.

## Multiplicity (honest count)

16 looks total = 6 alphas × 2 directions + 2 weekly variants × 2 directions.
Zero discarded/off-book looks; no threshold was retuned after first results. The two
controls (mkt, mom7) are non-selectable benchmarks, not looks. `family_dsr` run with
n_trials=16.

## Results (net, sqrt-365; frozen sign = direction "+")

| alpha | dir | hold | TRAIN | TEST | resid_sh | corr_mom | beta_mkt | verdict | kill-type |
|---|---|---|---|---|---|---|---|---|---|
| A1_jump_freq_30 (long quiet) | + | 1 | −0.72 | +0.24 | +0.27 | −0.09 | −0.01 | KILL | 1 zero-info-gross |
| A1_jump_freq_30 | − | 1 | +0.39 | −0.48 | −0.50 | | | KILL | 1 (sign flip) |
| A2_post_jump_drift | + | 1 | +0.36 | −1.16 | −1.18 | +0.16 | +0.03 | KILL | 1 (TRAIN/TEST sign flip) |
| A2_post_jump_drift | − | 1 | −0.57 | +1.02 | +1.04 | −0.16 | −0.04 | KILL | 1 + 3 (see below) |
| A3_post_crash_bounce | + | 1 | +0.42 | **+1.17** | +1.16 | +0.12 | +0.05 | **KILL at G2** | **3 killed-by-tail** |
| A3_post_crash_bounce | − | 1 | −1.06 | −0.81 | −0.80 | | | KILL | 1 |
| A4_jump_asym_60 | + | 1 | +0.70 | +0.59 | +0.58 | +0.22 | +0.09 | KILL | 1 (below bar, both windows) |
| A4_jump_asym_60 | − | 1 | −1.12 | −0.72 | −0.72 | | | KILL | 1 |
| A5_days_since_jump (long quiet) | + | 1 | −0.75 | +0.27 | +0.30 | −0.16 | −0.01 | KILL | 1 (sign flip) |
| A5_days_since_jump | − | 1 | +0.39 | −0.57 | −0.61 | | | KILL | 1 |
| A6_jump_cluster_90 | + | 1 | −1.18 | −0.43 | −0.42 | −0.18 | +0.01 | KILL | 1 (frozen sign wrong in-sample too) |
| A6_jump_cluster_90 | − | 1 | +0.90 | +0.07 | +0.06 | | | KILL | 1 (TRAIN-only mirage) |
| A3_post_crash_bounce_w5 | + | 5 | +0.22 | **+1.32** | +1.31 | +0.11 | +0.07 | **KILL at G2/G3** | **3 killed-by-tail** |
| A3_post_crash_bounce_w5 | − | 5 | −0.57 | −1.01 | −1.00 | | | KILL | 1 |
| A4_jump_asym_60_w5 | + | 5 | +0.31 | +0.25 | +0.24 | +0.13 | +0.07 | KILL | 1 |
| A4_jump_asym_60_w5 | − | 5 | −0.62 | −0.37 | −0.36 | | | KILL | 1 |

G1 mechanical PASS: only A3 (+, hold 1 and hold 5). Everything else fails on
TEST < 1.0 and/or TRAIN/TEST sign consistency.

## Near-passer deep-dives (TEST ≥ 0.8, per deliverable spec)

### A3_post_crash_bounce (+, hold 1: TEST +1.17; w5: TEST +1.32) → KILL, type 3

- **Crash-strip is fatal**: drop top-20 TEST pnl days (of 969) → TEST Sharpe
  **+1.17 → −0.42** (hold 1) and **+1.32 → −0.18** (w5). Top-20 days carry **128%**
  (hold 1) / **111%** (w5) of total TEST pnl — the other 949 days LOSE money net.
  Daily kurtosis 15–16. Top days are event bounces (2025-04-30, 2026-06-03,
  2024-11-10, 2024-03-04, …). This is exactly the pre-flagged failure mode: a
  "post-crash bounce" book is an event lottery, not a harvestable daily premium.
- **DSR (G3)**: 0.35 (hold 1) / 0.44 (w5) with n_trials=16 — far below the 0.95 bar.
  PSR-vs-zero 0.97/0.98 but deflation + fat tails kill it.
- **Not momentum in disguise**: resid_sharpe ≈ test_sharpe (+1.16 / +1.31),
  corr_mom ~0.12, Spearman vs 5d-reversal ranks −0.04 → not type 4, not
  reversal-in-disguise. The kill is purely tail concentration.
- **Weak in TRAIN**: +0.42 / +0.22 (2020–2021 ≈ 0) — TEST-era strength (2024 +1.4,
  2025 +1.6) is exactly the window with the most crash events; sign-consistent but
  n_effective ≈ number of crash episodes, tiny.
- Survives cheap G2(b): cost×1.5 +1.13, delay+1d +0.98 (w5: +1.28 / +1.17) — irrelevant
  given the tail kill, recorded for completeness.
- Per-year: see out_run.txt (hold1: 2024 +1.37, 2025 +1.59, 2026 +0.64; w5: 2024
  +1.99, 2025 +1.11, 2026 +1.00).

### A2_post_jump_drift (−, hold 1: TEST +1.02) → KILL, type 1 (+3)

Anti-frozen-sign look (PREREG froze +1 = continuation; the profitable side is
FADE-the-post-up-jump-drift). TRAIN −0.57 → TEST +1.02 is a TRAIN/TEST sign flip
(fails G1 even ignoring that it contradicts the frozen sign), and the per-year
profile shows the entire edge is 2026 (+3.72; 2024 −0.92, 2025 +0.19) — consistent
with the sweep-wide 2026 anti-continuation regime (cf. residual-xsmom revision),
not a stable mechanism. Crash-strip also flips it: +1.02 → −0.26 (top-20-day
dependent). Zero prior, wrong frozen sign, regime-local, tail-carried: KILL.

## Family verdict

**KILL — 0/6 alphas (0/16 looks) survive.** Dominant taxonomy: kill-type 1
(zero-info-gross / TRAIN-TEST sign instability) for A1, A2, A4, A5, A6; kill-type 3
(killed-by-tail) for the only G1 passer A3_post_crash_bounce (both holds) — pnl is
>100% concentrated in 20 of 969 TEST days, crash-strip goes negative, DSR ≤ 0.44.
No kill-type 2 (costs were never the binding constraint at 37–83 turns/yr) and no
kill-type 4 (all resid_sharpe ≈ test_sharpe; momentum/reversal overlap negligible).

Mechanism takeaway for the registry/graveyard: XS jump-frequency/recency/asymmetry
carries no cross-sectional information on this universe; the only live-looking thing
(buying recent-crash coins) is a fat-tail event lottery whose expectancy outside the
bounce days is negative net of costs. Anyone resurrecting this must condition on the
event itself (event-study, Tier-2 intraday entry), not hold a standing daily book.

No BLOCKED-DATA: panel complete through 2026-08-26.
