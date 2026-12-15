# PHASE-LENS — FINDINGS (2026-08-29)

Diagnostic per frozen PREREG.txt (commit 3376f79). **Nothing here is validated alpha.**
Every tag below is PHASE-LOCAL-CANDIDATE (FORWARD-ONLY) by construction: the panel covers
~1.3 halving cycles, each band occurs 1-2 times, and this exercise burned 544 conditional
verdict looks. No config changes, no corpse revivals from backtest.

Run: `phase_lens.py` -> `out_run.txt`, `results_phase.csv` (2,482 rows).

## 0. Implementation notes / honesty box

- The PREREG's enumerated suspect list contains **32** signals (its "Tong 33" summary
  line is an off-by-one in the frozen text; the enumerated list governs) + 2 refs.
- Declared direction = as-oriented in each family's original harness ("as-defined");
  mirror = pnl x -1 (counted as its own look).
- Interpretation fixed BEFORE verdicts (header of phase_lens.py): an *occurrence* =
  contiguous band/state window with >=60 pnl-days; condition (b) demands **>=2
  occurrences, all positive**. Consequences: (1) `side` state has NO >=60d episode
  anywhere in-panel -> every side story fails (b) structurally; (2) `halving_band()`
  also emits H36-48@2016 (panel start -> 2020-05); where that slice has >=60 live
  pnl-days it counts as an occurrence, where not, H36-48 has only 1 occurrence and
  fails (b) (cost of strictness: e.g. A5_volmrd-mirror H36-48 SR 1.06 untagged).
- Sanity anchors: all 32 suspects reproduce legacy TRAIN/TEST same-sign/same-magnitude
  except **A6_hivol_reversal** TEST (canonical -0.54 vs legacy +0.22; TRAIN matches
  -1.48 vs -1.60) — known legacy-universe gap (vol-liq harness had no ADV shift-1 and
  min_periods=20). Its tags below carry that extra grain of salt.

## 1. PHASE-LOCAL-CANDIDATE tags — 41 of 544 looks (9 declared / 32 mirror)

**Read this count as an indictment of the rule's leniency, not as 41 discoveries.**
Three honest deflators before the tables:

1. **"Phase-local" vs "globally good in mirror"**: the frozen rule only bounds off-band
   Sharpe from below (>= -0.5). 18/41 tags have off-band SR **> +0.5** — those are
   "the mirror direction was good everywhere (and the factory only killed the declared
   side)", not phase-locality. Only **10/41 tags have off-band SR <= 0** (a true
   in-phase/out-of-phase contrast). Contrast tags are marked with *.
2. **Cluster structure**: most mirror tags load on ~2 underlying factors, not 30
   independent effects: (i) a *long-recent-vol / anti-quiet* complex (A3_quiet-m,
   A1_volratio-m, A5_volmrd-m, A6_hivol_reversal-m, REF_lowvol20-m, A1_jump_freq-m,
   B4_crashbounce-m) and (ii) a *short-term-continuation / anti-reversal* complex
   (B2_rev5rev-m = 5d momentum, A2_streak-m, A4_upfrac_cond-m, A2_post_jump_drift-m).
3. Several tags pass (b) on a barely-positive occurrence (e.g. B2_rev5rev-m H00-06:
   @2024 SR +0.19; A2_beta_migration H18-24: @2024 +0.43) — same-sign is a low bar.

Band windows (halving 2024-04-19; 30.4375d months; next halving assumed ~2028-04):

| band | @2024 window | next forward occurrence |
|---|---|---|
| H00-06 | 2024-04-19..2024-10-18 | ~2028-04..2028-10 (@2028) |
| H06-18 | 2024-10-18..2025-10-16 | ~2028-10..2029-10 (@2028) |
| H18-24 | 2025-10-16..2026-04-19 | ~2029-10..2030-04 (@2028) |
| H24-36 | 2026-04-19..2027-04-19 | **LIVE NOW** (today = month ~28.4) |
| H36-48 | 2027-04-19..2028-04-18 | starts 2027-04-19 |

Per-occurrence Sharpes in parentheses (cycle order as in occ_detail of
results_phase.csv). dir: d=declared, m=mirror. * = off-band SR <= 0.

**H00-06 (11 tags)** — forward window ~2028-04:
| signal | dir | pooled SR | occurrences (@2020 / @2024) | off SR |
|---|---|---|---|---|
| A5_volmrd | m | 2.91 | +2.70 / +3.14 | +0.58 |
| A1_volratio_5_60 | m | 2.46 | +2.60 / +2.30 | +0.95 |
| A4_upfrac_cond | m | 2.00 | +3.03 / +0.97 | +0.92 |
| A1_jump_freq_30 | m | 1.51 | +1.98 / +1.12 | +0.16 |
| B2_rev5rev | m | 1.50 | +2.78 / +0.19 | +1.07 |
| A3_quiet | m | 1.48 | +1.94 / +0.98 | +1.10 |
| REF_lowvol20 | m | 1.35 | +1.53 / +1.16 | * -0.23 |
| A6_hivol_reversal | m | 1.34 | +2.22 / +0.47 | +0.89 |
| A1_upfrac20 | m | 1.20 | +0.69 / +1.78 | * -0.48 |
| B4_crashbounce | m | 1.13 | +1.03 / +1.23 | +0.45 |
| A5_idio_share | m | 1.03 | +0.91 / +1.17 | +0.30 |

Story: **the first 6 months after a halving are a chop/dispersion regime** — long
recently-volatile, long recently-down (anti-momentum), long high-idio, long high-vol
(mirror of low-vol ref). Coherent, and consistent with the R2 halving prior's "0-6
mediocre" leg — but 9/11 are the same two factor complexes.

**H06-18 (12 tags)** — forward ~2028-10..2029-10:
| signal | dir | pooled SR | occurrences | off SR |
|---|---|---|---|---|
| A1_clv10 | d | 2.20 | +2.59 / +1.75 | * -0.50 |
| A1_clv10_wk | d | 2.06 | +2.00 / +2.13 | * -0.01 |
| A1n_BAB_neutral | m | 1.84 | +2.87 / +0.77 | * -0.38 |
| A1_volratio_5_60 | m | 1.60 | +1.15 / +2.10 | +0.85 |
| B2_rev5rev | m | 1.53 | +2.05 / +0.97 | +0.88 |
| A2_streak | m | 1.35 | +1.01 / +1.69 | +0.27 |
| A3_quiet | m | 1.29 | +1.21 / +1.37 | +1.06 |
| A1_upfrac20 | d | 1.22 | +1.11 / +1.37 | * -0.20 |
| A6_hivol_reversal | m | 1.17 | +1.99 / +0.75 | +0.78 |
| A4_jump_asym_60 | d | 1.04 | +1.20 / +0.90 | +0.41 |
| I1_mom30_in_lowvol20 | d | 1.03 | +0.69 / +1.68 | * +0.02 |
| A4_divergence | d | 1.01 | +0.72 / +1.33 | * -0.17 |

Story: **months 6-18 (the "good" R2 band) are a trend/quality regime** — the DECLARED
directions of close-location-value (clv), up-day-fraction, volume-confirmed moves and
conditioned momentum work here and roughly nowhere else. This is the most interesting
cluster: 6 of the 10 genuinely phase-contrasting tags (*) live in this band, and
**A1_clv10 / A1_clv10_wk are the single best phase story of the whole exercise**
(pooled 2.2/2.1, both cycles >= +1.75, off-band <= 0).

**H18-24 (6 tags)** — the "3/3 cycles negative" prior band; forward ~2029-10:
| signal | dir | pooled SR | occurrences | off SR |
|---|---|---|---|---|
| A2_post_jump_drift | m | 2.32 | +0.47 / +3.43 | * -0.10 |
| A3_quiet | m | 2.24 | +1.97 / +2.54 | +0.89 |
| A4_upfrac_cond | m | 1.93 | +2.44 / +1.54 | +0.89 |
| A3_post_crash_bounce | d | 1.79 | +1.82 / +1.85 | +0.59 |
| A6_hivol_reversal | m | 1.38 | +2.92 / +0.92 | +0.80 |
| A2_beta_migration | d | 1.13 | +3.18 / +0.43 | +0.33 |

Story: late-bull/top band = fade-everything regime (anti-drift after up-jumps, crash
bounce, anti-quiet). A3_post_crash_bounce is notable for **two nearly identical
occurrences** (+1.82/+1.85) — it was also the factory's only mechanical PASS.

**H24-36 (4 tags) — band is LIVE NOW (until 2027-04-19)**:
| signal | dir | pooled SR | occurrences (@2020 / @2024 partial n=129) | off SR |
|---|---|---|---|---|
| A6_avolcorr | m | 2.93 | +2.16 / +4.49 | +0.48 |
| A2_streak | m | 1.99 | +1.60 / +2.89 | +0.30 |
| A2_post_jump_drift | m | 1.60 | +0.80 / +2.88 | * +0.00 |
| A1_volratio_5_60 | m | 1.11 | +1.44 / +0.95 | +1.12 |

Caveat: the @2024 occurrence is only 129 days old and **overlaps the current TEST
window** — its strength is partly the same 2026 sample that generated these suspects'
TEST numbers; the only clean forward test is the remaining ~8 months.

**H36-48 (6 tags)** — forward starts 2027-04-19 (occurrences = @2016 stub + @2020):
| signal | dir | pooled SR | occurrences (@2016 / @2020) | off SR |
|---|---|---|---|---|
| A4_upfrac_cond | m | 1.67 | +1.18 (n=62) / +1.75 | +0.97 |
| A2_beta_migration | d | 1.66 | +3.54 / +1.24 | +0.30 |
| B4_crashbounce | m | 1.20 | +4.07 / +0.60 | +0.41 |
| A3_turnover_trend | m | 1.18 | +1.93 / +1.02 | * -0.36 |
| A1_upfrac20 | m | 1.02 | +1.24 / +0.99 | * -0.48 |
| A5_idio_share | m | 1.00 | +0.69 / +1.07 | +0.29 |

Caveat: the @2016 occurrence is a 62-83-day stub with a ~15-coin infant universe —
the weakest occurrence evidence in the whole table.

**btc_state (2 tags)**:
- **B2_rev5rev [mirror] in `up`** (= plain 5d continuation in BTC uptrends): pooled
  1.71, n=1279, **all 6 episodes >= 0** (+2.95/+1.50/+0.00/+1.05/+2.01/+0.72),
  off +0.50. Trigger: BTC state is `up` TODAY (2026-08-26 panel end). The +0.00
  episode (2023-03..08) shows how thin "same sign" can be.
- **A4_upfrac_cond [mirror] in `down`** (fade quiet-up-day coins in downtrends):
  pooled 1.14, 4/4 episodes positive (+2.93/+1.41/+0.68/+0.96), off +1.04 — off-band
  is BETTER than in-band; not phase-local, just never-negative.

Structural note on `up`: it earns tags almost nowhere else because up-episodes are
many and genuinely inconsistent for almost everything (see section 2) — exactly what
the episode check was for.

## 2. Corpses with a SEDUCTIVE phase story that FAILED the rule (anti-self-deception)

76 looks had pooled band/state SR >= 0.8 without a tag. The most seductive, and the
condition that killed each (full list: grep `story-FAIL` in out_run.txt):

1. **A2_post_jump_drift [mirror] in `down`** — pooled SR **2.01**, all four
   down-episodes positive (+0.78/+1.19/+4.02/+3.22), n=807. Killed by **(d)**:
   off-state SR -0.63 — running the anti-drift book outside downtrends costs too much.
   The closest near-miss of the exercise; it stays untagged per the frozen rule (its
   H18-24/H24-36 halving tags partially capture the same effect).
2. **A1n_BAB_neutral [declared] band H18-24** — SR **1.62** (+3.51/+1.16). Killed by
   **(d)**: off -0.76. "Scaled BAB works at cycle tops" dies because waiting through
   the other ~3.5 years bleeds worse than -0.5.
3. **A2_amihud [declared] `side`** — SR **1.56** (off -0.24): "the illiquidity premium
   is real but only in sideways tape" — a perfect story for the TRAIN+0.87/TEST-1.01
   corpse. Killed by **(b)**: there is not a single >=60-day side episode in 6.5
   years; the story is untestable at this rule's granularity (every `side` story dies
   this way, incl. A1_clv10-m side SR 3.21, A6_nearhigh-m side 2.90, A3_ivol20-m 1.71).
4. **A1_clv10 [declared] state `up`** — pooled SR 1.18 over n=1279. Killed by **(b)**:
   episodes are +2.93/-0.85/-1.17/-0.81/+4.24/+0.90 — the pool is carried by two
   monster episodes (2020-21, 2024-25) and is NEGATIVE in three others. Textbook case
   for the per-episode check; same pattern kills A6_nearhigh-d, A6_nearhigh_wk-d,
   A1n-m, I1-d and A1_volratio-m in `up`.
5. **A3_turnover_trend [declared] band H18-24** — SR 1.29 (+2.16 @2024 but **-0.00**
   @2020). Killed by **(b)**: one-cycle wonder; its TEST-era strength is pure @2024.
   Same one-cycle-wonder kill: A4_divergence-m H24-36 (+2.28@2020 / -0.33@2024, also
   (d)), A5_gap10-m H06-18 (+2.71@2020 / -0.53@2024), A1_clv10_wk-d H18-24
   (-1.44@2020 / +2.34@2024), I2_mom30_in_hivolz both directions.
6. **A6_avolcorr [mirror] `down`** — SR 1.29, killed by **(b)**: down#9 = **-2.89**
   (Jan-Mar 2022) even though the other three episodes are +1.25/+2.28/+3.60.

## 3. Reference factors by phase — yes, the classics are themselves phase-shaped

REF_mom7 (declared, canonical TRAIN +0.15 / TEST +0.12 — flat overall):
- halving: H00-06 +0.52, H06-18 +0.30, H18-24 +0.08, **H24-36 +0.81**, **H36-48 -0.60**
- state: up +0.70, down +0.40, **side -1.62**

REF_lowvol20 (declared long-low-vol, TRAIN -0.22 / TEST +0.51):
- halving: **H00-06 -1.35**, H06-18 +0.56, H18-24 +0.09, H24-36 +0.30, H36-48 -0.55
- state: up +0.38, down +0.24, **side -2.07**

So: 7d XS momentum only really earns mid/late-cycle and dies in sideways tape and
pre-halving; low-vol is actively toxic right after a halving (its mirror is an H00-06
tag) and in sideways tape. **The reference factors swing +/-1.5+ Sharpe across phases
without any of it being tradeable knowledge yet** — which calibrates how easily a
suspect's phase table can look "structured" by luck. That the classic factors are
phase-shaped is the strongest argument that SOME phase structure is real; it is not
an argument that any specific suspect's band is.

## 4. Multiplicity statement

- Verdict looks burned: **544** (34 signals x 2 directions x [5 halving bands + 3
  states]) — on top of the ~200 full-sample looks the factory already spent on these
  same signals, and the per-bucket/episode stat rows (2,482 CSV rows) we eyeballed.
- 41 tags / 544 looks ~ 7.5% hit rate against a rule whose (b) only requires
  same-sign. With per-band SR volatility of the size section 3 shows for the refs, a
  substantial fraction of these tags are expected to be luck; the two-factor cluster
  structure (section 1) means the effective number of independent "discoveries" is
  closer to **~4-6 regime stories** than 41.
- Therefore, per PREREG: **every tag is FORWARD-ONLY**. Nothing gets a config change,
  a revival, or a verdict upgrade from this exercise. The only legitimate next step is
  writing forward-promote criteria at adjudication time and letting the live windows
  (H24-36 now -> 2027-04-19; H36-48 from 2027-04-19; `up`-state now) score themselves.

### Suggested adjudication shortlist (ranked by phase-contrast + occurrence quality)
1. **A1_clv10 / A1_clv10_wk declared, H06-18** — best contrast (*), both cycles strong.
2. **A2_post_jump_drift mirror, H18-24/H24-36 + down-state near-miss** — coherent
   "fade post-jump continuation late-cycle/downtrend" mechanism; H24-36 live now.
3. **A1_upfrac20 decl H06-18 + mirror H00-06/H36-48** — one coherent cycle-clock story
   (continuation mid-cycle, reversal at the edges) with * contrast on all three tags.
4. **A3_post_crash_bounce declared, H18-24** — twin occurrences +1.82/+1.85; already
   the factory's only mechanical PASS.
5. **A6_avolcorr mirror, H24-36** — biggest live-now pooled SR (2.93), but @2024
   occurrence overlaps TEST (see caveat).
