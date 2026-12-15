# FINDINGS — funding-dynamics (alpha-factory 2026-08)

PREREG frozen 2026-08-26; implemented literally, TEST run once (2026-08-29).
Family verdict: **0/6 KILL** (16/16 looks KILL). No TEST net Sharpe reached 0.8,
so no crash-strip/per-year diagnostics were triggered (threshold never met).

## Data & coverage (the PREREG-declared source, verified)

- Source: Binance fapi `/fapi/v1/fundingRate`, fetched fresh 2021-01-01 -> 2026-08-29
  into `scratch/funding/` (cached JSON per symbol), exactly as declared. The local HL
  funding store was NOT used — it starts 2023-05 and would leave TRAIN 2021-2023
  mostly uncovered; fapi covers the full window.
- Universe: 70 symbols (panel coins with real trading <= 2021-06-30, top-70 by median
  trailing-30d dollar-vol over the full sample). **25/70 delisted-in-sample** and
  included while trading (LUNA, MATIC, FTM, EOS, BTT, WAVES, KEEP, DODO, LEND, MKR,
  BZRX, SRM, YFII, OCEAN, UNFI, HNT, LINA, SXP, BAKE, TOMO, AKRO, BLZ, OMG, REN, STMX).
- Funding coverage: **69/70 symbols** returned fapi history (only LENDUSDT empty —
  delisted 2020, pre-window). Range 2021-01-01 -> 2026-08-29. Symbols with funding at
  year-end: 2021: 68 · 2022: 62 · 2023: 62 · 2024: 59 · 2025: 47 · 2026: 48.
- PIT membership: top-50 ADV30 (shift-1) among the 70 covered coins via canonical
  `alpha_lib.build_base` on the subset panel; members/day ~50 TRAIN, ~48 TEST.
- Declared caveat stands: "listed before 2021-07" tilts the universe old-coin; the
  mom7 benchmark on this universe is TRAIN +0.28 / TEST -0.48.

## Ambiguity resolutions (most-literal readings, documented)

- Daily funding f = sum of ALL settle events per UTC day (8h normally; includes the
  occasional 4h/1h-cadence periods Binance switches hot symbols to).
- A5 eps = 1e-8 (funding magnitudes ~1e-4; eps is negligible, pure div-by-zero guard).
- "Weekly variant of best 2": best 2 by TRAIN net Sharpe (best direction per alpha)
  -> A1 and A4; hold=7 in the canonical harness.
- Lag: `ls_returns` shift-1 = PREREG "signals lagged 1 day, trade next close".

## Verdicts per alpha (net, hold=1; both directions reported)

| Alpha | dir + TRAIN/TEST | dir - TRAIN/TEST | resid_sh (best) | Verdict / kill-type |
|---|---|---|---|---|
| A1 funding momentum m3-m14 | -1.93 / -1.02 | +0.66 / -0.97 | -0.96 | KILL — **type 1 zero-info-gross (TEST)**: gross TEST ~0.0 either way; TRAIN gross edge (fade-funding-momentum +1.34) vanished OOS; 197%/yr turnover adds ~13%/yr cost drag |
| A2 funding volatility std14 | -0.32 / +0.47 | -0.17 / -1.05 | +0.52 | KILL — **type 1 zero-info-gross (TRAIN)**: TRAIN gross -0.09 ~0, TEST gross +0.79 net +0.47 sign-inconsistent w/ TRAIN and far below gate |
| A3 funding-return disagreement | -1.69 / -3.26 | -1.00 / -1.48 | -1.50 | KILL — **type 1 (info is NEGATIVE both dirs)**: discrete {-1,0,1} signal; both directions lose gross AND net in both periods — "funding disagrees with price" resolves in favor of neither leg; echoes dump-on-volume "continuation not reversion" |
| A4 funding self-percentile 90d | -1.10 / -1.70 | -0.15 / -0.49 | -0.43 | KILL — **type 2 costs/fill**: the − direction (long funding-cold-vs-own-history) is the family's ONLY sign-consistent gross edge (gross +0.44 TRAIN / +0.71 TEST) but 201%/yr turnover (~13%/yr drag) fully consumes it; net negative both periods |
| A5 funding reversal speed | -1.26 / -0.52 | -0.64 / -2.49 | -0.61 | KILL — **type 2 costs/fill + sign-inconsistent**: gross TEST +1.05 (dir +) is the family's largest gross number but 298%/yr turnover ~19%/yr drag -> net -0.52, and TRAIN gross is -0.30 (wrong sign) so it fails regardless of costs |
| A6 funding acceleration | -0.93 / -1.55 | -0.64 / -0.74 | -0.70 | KILL — **type 1 zero-info-gross**: gross small-negative both dirs both periods; 233%/yr turnover does the rest |
| A1 weekly (hold=7) | -0.45 / +0.02 | -0.10 / -0.96 | -0.03 | KILL — de-costing to 72%/yr turnover just moves it to zero, not to edge |
| A4 weekly (hold=7) | -0.51 / -1.05 | +0.13 / +0.25 | +0.31 | KILL — the A4− gross edge survives weekly costs only as net +0.25, nowhere near gate |

(Gross Sharpes from `scratch/gross_diag.py` — cost=0 recomputation of the SAME 6
portfolios for taxonomy assignment only; no new alphas, no tuning.)

## Multiplicity

16 looks total: 6 alphas x 2 directions + 2 weekly variants x 2 directions — exactly
the frozen budget. The gross diagnostic re-prices existing looks at cost=0 (not new
looks). No sub-variants, no parameter changes, nothing tried and discarded off-book.

## Family read & anomalies

1. **Funding derivatives carry no deployable XS information on this universe.** The
   family-wide signature — both directions of most alphas net-negative — is the cost
   signature of ~200-300%/yr turnover on ~zero-info signals (gross of + = −gross of −,
   then both pay ~13-19%/yr in costs).
2. The one honest gross edge (A4−: long coins whose 3d funding sits low in its own
   trailing 90d percentile, gross +0.44/+0.71 sign-consistent) is a slow mean-reversion
   whisper fully below cost at daily rebalance and still tiny (net +0.25) at weekly.
   This is consistent with — not additive to — the killed funding-carry story: funding
   coldness vs own history overlaps level-lowness; not worth a follow-up look.
3. A3's strong NEGATIVE information (fading funding-vs-price disagreement loses -3.26
   TEST) means disagreement resolves as continuation; but the mirror direction also
   loses net (-1.48) because the discrete signal churns 200%/yr, and even gross the
   mirror is only +1.13 TEST vs -0.42-gross TRAIN — sign-inconsistent, not salvageable
   under the frozen list.
4. No momentum redundancy anywhere: all |corr_mom| <= 0.23, all |beta_mkt| <= 0.02 —
   these signals are genuinely orthogonal, they just have no (net) alpha.
5. LUNAUSDT is in-universe through May-2022 with funding served by fapi — the crash
   period is honestly represented, not survivorship-trimmed.

Prior-art gate respected: nothing here reduces to funding-level ranking; the closest
(A4 self-percentile) is self-relative by construction and died on costs anyway.
