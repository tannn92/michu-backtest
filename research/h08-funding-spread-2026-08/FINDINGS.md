# H08 FUNDING-SPREAD — FINDINGS (2026-08-29)

PREREG frozen at commit 4559835, implemented literally. Run: `harness.py` → `out_run.txt`,
`results.csv` (RESULTS_COLUMNS + `fund_pnl_share`/`price_pnl_share`), `coverage_hl.csv`.

**VERDICT: 0/10 looks pass. FAMILY KILL.** The HL−Binance funding spread does NOT convert
into an HL-only book, and the mechanism is now measured: shorting HL-rich coins collects
real funding carry but loses ~2× more on price. S1 (spread) ≈ S3 (HL level) — the spread
carries little information beyond the HL funding level, and neither has usable information.

## 1. Coverage report (STEP 1, mandatory — backfill known-incomplete)

- Store: **175 coins**, all with data; hourly rates; overall span 2023-05-12 → 2026-08-29.
- First-date distribution (all 175): min 2023-05-12, median **2024-04-08**, max 2026-07-11.
  Buckets: 68 coins start ≤2023-12, 52 start in 2024, **55 start only in TEST (2025+)**.
  The incompleteness is dominated by SHORT HISTORY (late listing or backfill start), not
  holes: fill (n_hours/span) min 0.943, median 1.000.
- Stale tails (backfill gaps, not delistings verified): **AVAX stops 2024-07-04**,
  BNB stops 2026-07-10, HYPER 2025-07-14. Everything else runs to ≥2026-08-26.
- Binance fapi cache: 69 symbols, 2021-01-01 → 2026-08-29 (read-only, as declared).
- **Matched universe (literal strip-USDT map, HL∩Binance-funding∩panel): 33 coins.**
  k-prefixed HL coins (kPEPE, kSHIB, kBONK, kFLOKI, kLUNC, kNEIRO) have no literal +USDT
  match (Binance uses 1000-prefix) → excluded per the literal mapping rule, documented.
- Of the 33: 11 have HL funding from ≤2023-06-01, 30 from ≤TRAIN-end, 3 only in TEST
  (ZEC 2025-10, XMR 2026-01, AXS 2026-01).
- Effective breadth: members/day (PIT top-50 ∩ matched) ≈ 19; member-days with BOTH
  funding series ≈ **16/day TRAIN, 18/day TEST** → terciles of ~5-6 names per leg. Thin
  but honestly supportable for the declared split; stated up front as a breadth caveat.
- HL member-days with full 24 hourly samples: **98.4%** (partial days: book uses the
  literal sum of available hours per PREREG).

## 2. Results — one line per look (10 looks, all KILL)

| look | dir | hold | TRAIN | TEST | resid | fund_share | kill-type |
|---|---|---|---|---|---|---|---|
| S1_spread_level | + | 1 | +0.30 | −0.60 | −0.60 | −8.7* | sign-flip / noise + cost bleed |
| S1_spread_level | − (prior) | 1 | −0.90 | −1.05 | −1.05 | −0.9* | **prior refuted: negative BOTH splits** |
| S2_spread_delta3 | + | 1 | −1.06 | −1.61 | −1.61 | 0.8* | zero-info; turnover ~395/yr → ~26%/yr cost |
| S2_spread_delta3 | − | 1 | −0.89 | −1.45 | −1.45 | −5.2* | zero-info; cost bleed |
| S3_hl_fund_level | + | 1 | +0.08 | −0.16 | −0.16 | −1.7* | flat/zero-info |
| S3_hl_fund_level | − (prior) | 1 | −1.01 | −0.91 | −0.91 | −1.1* | level-XS dies on real HL funding too |
| S1_spread_level_w5 | + | 5 | +0.22 | −0.23 | −0.24 | −4.5* | noise |
| S1_spread_level_w5 | − | 5 | −0.77 | −0.18 | −0.17 | 2.3* | negative both splits |
| S3_hl_fund_level_w5 | + | 5 | +0.11 | −0.52 | −0.52 | 1.6* | noise |
| S3_hl_fund_level_w5 | − | 5 | −0.50 | +0.33 | +0.33 | 0.7 | sign-flip; TEST ≪ 1 |

\* share = funding-pnl / (price+funding pnl) over TEST; unstable where the denominator is
near zero (most looks) — the signed sums in §4 are the honest decomposition.

Both directions negative for S1/S2/S3 daily = the classic zero-information + cost-bleed
signature. DSR reference (best look S3_w5−, n_trials=10+158): **DSR 0.04** — nothing.
mom7 benchmark on the same restricted universe: TRAIN +0.93, TEST +0.12.

## 3. S1 vs S3 redundancy adjudication (pre-registered question)

Does the SPREAD carry information beyond the HL funding LEVEL? **No.**

- Daily xs rank-corr(S1 signal, S3 signal): full **0.693** (TRAIN 0.792, TEST 0.595).
- pnl corr S1 vs S3, same direction: (+) full 0.741 / TEST 0.626; (−) full 0.722 / TEST 0.578.
- And S1's marginal difference from S3 is not value-adding anywhere: S1(−) TEST −1.05 is
  *worse* than S3(−) TEST −0.91.

→ **KILL redundant** per PREREG: S1 ≈ S3 in signal and pnl, and the shared component is
itself negative. The spread's residual (the ~30% of rank variance not shared) buys nothing.

## 4. Funding-vs-price decomposition (mechanism)

PREREG mandates decomposition for TEST ≥ 0.8 — **no look reaches 0.8**, so no candidate
decomposition is owed. Reported anyway for the two prior-direction looks (signed cumulative
sums of the already-computed book components; no new alphas/thresholds):

```
S1(−) TRAIN: price −0.456  funding +0.294  cost −0.155  → net −0.317
S1(−) TEST : price −0.220  funding +0.110  cost −0.188  → net −0.298
S3(−) TRAIN: price −0.506  funding +0.335  cost −0.140  → net −0.310
S3(−) TEST : price −0.288  funding +0.148  cost −0.149  → net −0.290
S1(+)/S3(+): mirror image — earns price, pays funding + cost → net ≈ 0 to −0.22
```

**The carry is REAL but PRICED.** Shorting HL-rich coins collects ~15-33% cumulative
funding — and loses ~2× that on price: high-HL-funding coins keep rallying (funding =
crowded-long ≈ momentum proxy). Long them (+) and the funding+cost eats the price gain.
This closes the loop on the graveyard H1: the HL-richer-than-Binance *phenomenon* is real
(reconfirmed here via positive funding collection), but on an HL-only book it is a fair
price, not an edge — the only way it ever paid was the banned two-leg cross-venue version.

## 5. G2 diagnostics (crash-strip, cost ×1.5, phase-breakdown)

Pre-registered trigger = TEST ≥ 0.8. **No look qualifies** (best TEST = +0.33), so no
crash-strip / cost×1.5 / phase-breakdown tables are owed or run — there is no positive
edge whose robustness could be tested. (Cost ×1.5 could only deepen the negatives:
daily-look turnover 130-400/yr already costs 9-26%/yr at 1×.)

## 6. Multiplicity & caveats (declared up front in PREREG)

- Honest look count: **10** (3 alphas × 2 dirs + best-2 weekly × 2 dirs), exactly as
  frozen; no additions or tuning after seeing numbers. DSR referenced at n_trials=10+158.
- Short split: TRAIN 2023-05-01..2024-12-31 / TEST 2025-01-01.. — ~1.7y + 1.6y, each
  covering only ~half a halving cycle → the pre-declared ceiling was PROMISING. Moot:
  result is a clean kill, and a kill this consistent (both directions, both splits, both
  holds, mechanism measured) does not need the longer sample to stand.
- Breadth: ~16-18 both-venue member names/day → tercile legs of ~5-6 coins; idiosyncratic
  noise is large, but the *decomposition* conclusion (carry < price loss, 2×) is a sum
  over 3.3 years and both alphas, not a Sharpe artifact.
- Binance-price-as-HL-proxy declared at Tier-1 (venue price gap ≪ funding gap).

## 7. Disposition

- **KILL family h08-funding-spread** — kill-types: prior-refuted (S1−), redundant-with-
  control (S1≈S3), zero-info+cost (S2), level-XS-dead-on-real-HL-funding (S3).
- Do NOT rebuild the two-leg cross-venue carry (PREREG ban stands; monitor already exists).
- Reusable takeaways: (a) the funding-accrual book extension (`book_returns`) is now a
  drop-in pattern for any future funding-aware campaign; (b) HL funding store coverage
  table in `coverage_hl.csv` (33-coin both-venue matched set; AVAX backfill hole from
  2024-07 needs a Data-role refresh before any future HL-funding campaign).
