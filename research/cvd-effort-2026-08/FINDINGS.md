# FINDINGS — cvd-effort-2026-08

**Alpha Researcher (opus) · 2026-08-30 · PREREG frozen before any forward return was computed.**
Artifacts: `PREREG.txt` · `effort_study.py` · `out_run.txt` · `results.csv` (48 rows).

## VERDICT: **0 / 16 registered cells PROMISING → KILL (family-wide NULL)**

The first systematic test of spot-taker CVD in this lab. Order flow is genuinely
non-price data, and it was worth the look — but on BTC, on the daily grid, over
2020-01 → 2026-06, **no CVD condition produced a tradable conditional edge**. The
single cell that cleared the frozen pass-bar died in the kill-only battery: at k=5
a pure-price low-volatility filter reproduces 98% of it, and at k=20 the "edge" is
relative underperformance of a still-POSITIVE mean, which a one-asset TS book
cannot monetise (shorting it: Sharpe −0.43, ann −20.0%).

**The cleanest single number: over the 16 registered cells the smallest
block-bootstrap p is 0.0074, against a Bonferroni threshold of 0.05/32 = 0.00156.
Nothing is significant after the campaign's own multiplicity budget.**

---

## 1. DATA COVERAGE — the brief was wrong, in our favour

The brief said `data_store/effort/` holds "~2020-05 → 2025-09" and that the
2025-09 end gives a natural holdout gap. **Verified actual store:**

| store | files | rows | range | note |
|---|---|---|---|---|
| `data_store/effort/BTCUSDT/1d` | 78 | 2373 | **2020-01-01 → 2026-06-30** | daily grid COMPLETE, 0 missing bars |
| `data_store/effort/BTCUSDT/4h` | 78 | 14237 | **2020-01-01 00:00 → 2026-06-30 20:00** | 1 bar missing vs full 4h grid |
| `data_store/binance/BTC/1d` | 80 | 2429 | 2020-01-01 → 2026-08-25 | price |
| `data_store/binance/BTC/4h` | 78 | 14230 | 2020-01-01 → 2026-06-29 16:00 | price |

Joined research sample: **1d 2373 bars, 4h 14230 bars.** Columns present:
`ts, cvd, cvd_delta, oi, oi_value, oi_delta, funding, ls_ratio, taker_ratio`.
Non-null (1d): `cvd`/`cvd_delta`/`funding` = 2373 (100%); `oi`/`oi_value`/`oi_delta`
= 2129 (OI starts 2020-09); `ls_ratio` 2110; `taker_ratio` 2001 (holes in 2020 and
2022 — not clean enough to use, and no registered cell uses it).

**There is no tail holdout gap** as the brief assumed: effort ends 2026-06-30, i.e.
~2 months before today. The live-forward gap is 2026-07-01 onward.

**Split declared in PREREG §1 and used:** TRAIN 2020-01-01..2023-12-31 (n=1461),
TEST 2024-01-01..2026-06-30 (n=912). Boundary = the lab's canonical `alpha_lib.TEST`
start and the ETF structural break. Both halves came out of ONE run of the frozen
script; no threshold was re-tuned after.

### Two data facts, measured BEFORE the freeze, that shaped the design

1. **CVD has a large secular negative drift.** P(20-bar Σcvd_delta < 0) = **0.850**
   on 1d (0.747 on 4h), 0.60–0.95 in *every* year. Spot takers are net sellers
   across a period in which BTC went up ~10×. Consequences, both measured
   pre-freeze and written into PREREG §4: P(Σ<0 | 20-bar high) = 0.713, so the
   literal E1 high-side condition is nearly unconditional; and
   P(Σ>0 | 20-bar low) = 0.023, so **the literal E1 mirror has 5 events in 6.5
   years and is untestable.** That is why the drift-adjusted `Z20` pair was
   registered alongside the literal pair, before any forward return existed.
2. **cvd_delta is ~65% a restatement of the bar's own return.** Contemporaneous
   corr(cvd_delta, ret) = **0.649** on 1d, 0.619 on 4h, stable 0.58–0.74 every
   year. This is why every cell is scored against a **price-only baseline**, not
   against the unconditional mean.

---

## 2. THE DECISIVE DESIGN CHOICE — `edge_vs_base`, not `edge_vs_unconditional`

"Price at a 20-bar high" is itself a breakout-momentum condition; "sign(M20)" is
itself a momentum condition. Scoring a CVD cell against the global mean measures
mostly the price condition. So each cell is scored against the same price
condition **without the flow filter**:

| family | price baseline |
|---|---|
| E1 high cells | all bars with `close >= ts_max(close,20)` |
| E1 low cells | all bars with `close <= ts_min(close,20)` |
| E2 | all bars (E2 has no price condition) |
| E3 | all bars with the same `sign(M20)` |

Pass-bar (frozen): |edge_vs_base| ≥ **13.0 bps** (= 2 × 6.5bps taker round trip)
AND sign(TRAIN) == sign(TEST) AND n ≥ 100 AND survives the phase breakdown.
Significance: stationary block bootstrap, block = 2k bars, 10 000 resamples,
reported but never a pass-gate on its own.

---

## 3. CONDITIONAL-RETURN TABLE — 16 registered cells, 1d grid

All figures in **bps**. `edge_vs_base` is the decisive column. `n_clu` = non-overlapping
event clusters (a new event only if ≥ k bars since the last) — the honest n.

| cell | k | n_raw | n_clu | cond_mean | base_mean | edge_uncond | **edge_vs_base** | TRAIN | TEST | hit | p_boot | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1a_high_negflow | 5 | 251 | 109 | 230.4 | 152.9 | 161.2 | **+77.5** | +89.2 | −12.1 | .56 | 0.025 | FAIL (P2) |
| E1a_high_negflow | 20 | 251 | 57 | 513.9 | 449.5 | 226.7 | **+64.4** | +179.0 | −278.1 | .56 | 0.547 | FAIL (P2) |
| E1a_low_posflow | 5 | **5** | 5 | −319.8 | −8.4 | −389.0 | −311.4 | +443.3 | −512.3 | .20 | 0.27 | **BLOCKED-N** |
| E1a_low_posflow | 20 | **5** | 4 | −1083.4 | −22.5 | −1370.5 | −1060.9 | −41.2 | −1360.8 | .00 | 0.03 | **BLOCKED-N** |
| E1b_high_zneg | 5 | 78 | 41 | 14.7 | 152.9 | −54.5 | −138.2 | −233.6 | −3.0 | .50 | 0.10 | **BLOCKED-N** (n<100) |
| E1b_high_zneg | 20 | 78 | 26 | −128.4 | 449.5 | −415.5 | −577.9 | −685.8 | −431.2 | .42 | **0.0074** | **BLOCKED-N** (n<100) |
| E1b_low_zpos | 5 | 67 | 35 | −176.2 | −8.4 | −245.4 | −167.8 | −25.9 | −316.8 | .39 | 0.13 | **BLOCKED-N** (n<100) |
| E1b_low_zpos | 20 | 66 | 23 | −201.9 | −22.5 | −489.0 | −179.4 | +35.8 | −417.1 | .35 | 0.46 | **BLOCKED-N** (n<100) |
| E2_thrust_up | 5 | 59 | 52 | −30.3 | 69.2 | −99.5 | −99.5 | −15.3 | −208.1 | .41 | 0.32 | **BLOCKED-N** (n<100) |
| E2_thrust_up | 20 | 59 | 40 | 108.7 | 287.1 | −178.4 | −178.4 | −18.4 | −372.0 | .39 | 0.30 | **BLOCKED-N** (n<100) |
| E2_thrust_dn | 5 | 80 | 57 | −66.8 | 69.2 | −136.0 | −136.0 | −175.8 | −75.0 | .49 | 0.21 | **BLOCKED-N** (n<100) |
| E2_thrust_dn | 20 | 80 | 41 | 297.1 | 287.1 | +10.0 | +10.0 | +118.1 | −125.4 | .50 | 0.95 | **BLOCKED-N** (n<100) |
| **E3_loweff_afterup** | **5** | **321** | 88 | 17.6 | 94.7 | −51.6 | **−77.2** | −80.1 | −62.5 | .51 | 0.20 | **COND-PASS → killed §5** |
| **E3_loweff_afterup** | **20** | **321** | 35 | 114.3 | 416.6 | −172.9 | **−302.4** | −336.7 | −207.2 | .46 | 0.12 | **COND-PASS → killed §5** |
| E3_loweff_afterdn | 5 | 113 | 43 | −8.7 | 32.0 | −77.9 | −40.7 | −181.9 | +72.8 | .59 | 0.76 | FAIL (P2) |
| E3_loweff_afterdn | 20 | 113 | 26 | −307.2 | 110.0 | −594.3 | −417.2 | −1075.6 | +83.9 | .46 | 0.25 | FAIL (P2) |

**Look count spent, honestly: 16 conditional cells = 16 two-sided tests = 32
one-sided directional looks.** Kill-only checks (§5) are not counted — by
construction they can only remove a survivor, never create one.

**Only 6 of 16 cells even reached n ≥ 100.** That is itself a finding (§6.3).

---

## 4. PER-HYPOTHESIS READ

### E1 — CVD/price divergence: **KILL** (literal), **BLOCKED-N** (drift-adjusted)

The literal brief hypothesis (`E1a_high_negflow`) fires 251 times, and its edge has
**the wrong sign**: a 20-bar high made on negative 20-bar flow *outperformed* the
plain 20-bar high by +77.5 bps (k=5). It then fails three ways:

- **sign-inconsistent**: TRAIN +89.2 → TEST −12.1 (k=5); +179.0 → −278.1 (k=20).
- **tail-driven**: crash-strip (drop the 20 largest |fwd|) turns +77.5 → **−38.7**
  bps at k=5 and +64.4 → **−159.7** at k=20. The sign *flips*. Kill-type 3.
- **mechanism**: exactly PREREG fail-mode 1. With P(Σcvd_delta<0)=0.85 the filter
  keeps 251 of 352 highs (71%), so the cell ≈ "BTC at a 20-bar high" = breakout
  momentum, and the residual is a handful of large 2020/2021 bars.

Its diagnostic TS Sharpe is the highest in the campaign (0.88 full, **1.26 TRAIN**,
**−0.10 TEST**) — a textbook TRAIN mirage, and the reason the phase breakdown was
mandatory. The breakdown (out_run.txt lines 102-116) shows the edge concentrated in
`H06-18@2020` (+183.7, n=53) and `H36-48@2016` (+165.0, n=15) and ~0 in the 2024
cycle (`H06-18@2024` −3.8, n=46). **Kill-type 3 + 1.**

The literal mirror is **BLOCKED-N: 5 events in 6.5 years**, exactly as pre-declared.
This is not a testing failure — it is the finding that CVD's secular negative drift
makes "spot takers net buying into a 20-bar low" an essentially non-existent state.

The drift-adjusted pair `E1b` is where the hypothesis's *intent* lives, and on the
registered 1d grid it is **BLOCKED-N (78 / 67 events, bar is 100)**. Its k=20 cell
carries the campaign's smallest p (0.0074) and a large negative edge (−577.9 bps) in
the hypothesised direction with consistent signs — but it does not meet the frozen
n bar and I am not moving the bar after seeing it. See §6.3 for what to do next.

### E2 — CVD thrust: **BLOCKED-N** on the registered grid

|z60(cvd_delta)| > 2 fires 59 (up) / 80 (down) times on 1d — below the n bar. No
verdict is claimed. The 4h kill-only view (§5, non-promotable) points to
**continuation, not fade**, in both tails, which is what this lab's corpus already
predicted (dump-on-volume, down-streak, post-crash-bounce — three independent
"extremes continue" kills). It has also decayed to nothing in TEST (§5.4).

### E3 — effort/result efficiency: **KILL** (the one survivor, killed in battery)

`E3_loweff_afterup` (price up over 20 bars, flow/price coupling in its bottom PIT
quintile) cleared all of P1–P4 at both horizons: |edge| 77.2 / 302.4 bps ≫ 13 bps,
sign-consistent (TRAIN −80.1/−336.7, TEST −62.5/−207.2), n = 321, and it is *not*
tail-driven (crash-strip: −65.9 at k=5, and −421.7 at k=20 — the edge gets
*stronger*, the opposite of the funding-carry/jump-response failure). The direction
is the hypothesised one: price rising on little flow underperforms.

Then the kill-only battery took it apart. See §5.

---

## 5. KILL-ONLY BATTERY — how the survivor died

**5.1 The "efficiency axis" is not an axis (kill-only 1).** Forward return by EFFR
quintile within the same M20>0 base, edge vs base in bps:

| | Q1 (lowest eff) | Q2 | Q3 | Q4 | Q5 (highest eff) |
|---|---|---|---|---|---|
| k=5 | **−143.6** | +61.7 | +12.9 | +75.1 | −0.3 |
| k=20 | **−503.2** | −22.8 | +267.6 | +314.2 | −42.0 |

Non-monotone, and Q5 ≈ baseline. The Wyckoff effort-vs-result mechanism predicts a
*gradient*: more effort per unit result should keep paying as you move up the axis.
It does not. Only the bottom tail differs — a single event class wearing an axis's
clothes.

**5.2 A pure-price volatility filter reproduces it (kill-only 3).** EFFR is
correlated with realized vol (Pearson +0.304, rank +0.307 vs `rv20`; +0.284 vs its
250-bar rank). Swapping `EFFR < 0.20` for a **price-only** `rv20-rank < 0.20`:

| | k=5 | k=20 |
|---|---|---|
| real cell edge_vs_base | −77.2 | −302.4 |
| low-realized-vol placebo | **−75.5 (98%)** | −116.0 (38%) |

At **k=5 the price placebo reproduces 98% of the edge** → PREREG §7b threshold (≥70%)
→ **KILL type 4, no incremental order-flow content**. At k=20 the placebo only
reaches 38%, so k=20 survives this check (and note the placebo is itself
sign-inconsistent TRAIN/TEST where the real cell is not — the flow version is the
better-behaved of the two).

**5.3 k=20 is real but unmonetisable on one asset (kill-only 4).** The conditional
mean stays **positive**: +114.3 bps per 20 days (vs +416.6 for the base). The "edge"
is *relative underperformance of a positive number*. On a single-asset TS book there
is no offsetting leg, so:

- **as a short**: TS Sharpe **−0.427** (TRAIN −0.221 / TEST −0.932), ann **−20.0%**.
  Cost ×1.5 −0.43, entry delay +1 bar −0.54. You cannot short a +1.1%/20d mean.
- **as a long-avoidance overlay** (2020–2026, 6.5 bps RT charged):

| overlay | Sharpe | ann | maxDD | exposure |
|---|---|---|---|---|
| buy-and-hold | +0.84 | +38.1% | −76.6% | 1.00 |
| franchise `close>SMA200` (the live book) | **+0.96** | +36.5% | −63.6% | 0.54 |
| franchise MINUS low-eff days | +0.85 | **+29.0%** | −60.6% | 0.46 |
| always-long MINUS low-eff days | +0.85 | +37.8% | −68.2% | 0.86 |

The only implementable form of this signal is "be less long", and **it makes the
live franchise worse** (Sharpe 0.96 → 0.85, ann 36.5% → 29.0%, for 3 points of
drawdown). It is not *statistically* redundant with the franchise
(corr of indicators = +0.064) — it is *economically* dominated by it.
**Kill-type 4 (redundant-with-franchise): the only decision it implies is the
exposure decision the franchise already owns, and owns better.** Explicitly NOT
type 1 (there is real gross relative information) and NOT type 3 (crash-strip
strengthens it).

**5.4 Phase breakdown (P4).** k=20 edge by halving band: −1038.4 (`H06-18@2020`),
−641.1, −502.1, −356.4, −76.9, −62.1, and +1140.7 (`H00-06@2020`, n=6) / +224.9
(`H36-48@2020`). 6 of 8 bands negative, so it is not one-band-only. By `btc_state`:
up −430.1 (n=190), down −151.7 (n=71), side +7.8 (n=60) — the effect lives in the
"up" state, which is mechanically where the M20>0 base lives. k=5 is more uniform
(down −41.5 / side −147.2 / up −44.4) but weaker. P4 is passed in the literal sense;
it is 5.1–5.3 that kill the cell.

**5.5 E3-specific placebo — the high-efficiency mirror.** `EFFR > 0.80` also
underperforms the base (−20.0 at k=5, −143.6 at k=20) and is **sign-inconsistent**
(k=20: TRAIN −537.8 → TEST +289.1). Combined with 5.1, the reading is that the
*middle* of the efficiency distribution outperforms both tails — a variance/regime
signature, not a directional effort-vs-result signal.

**5.6 Price placebo on E1/E2 (kill-only 2, `flow := bar return`).** Ratios are
erratic and often sign-flipped (−0.36, −6.69 for E1a; −1.10, −0.50 for E2_up), i.e.
these cells are not simple price shadows — but they are already dead on n or sign,
so this only rules out one explanation for corpses. The E3 price placebo is
**degenerate by construction** (with flow := ret, `corr(|ret|,|ret|) ≡ 1`), which is
why the high-efficiency mirror was pre-registered as E3's placebo instead.

---

## 6. WHAT THE PM SHOULD TAKE AWAY

**6.1 Multiplicity closes the case.** Smallest block-bootstrap p over the 16
registered cells = **0.0074**; Bonferroni threshold for the declared budget =
0.05/32 = **0.00156**. Not one cell clears it. No DSR was run because nothing
reached PROMISING (ceiling for this campaign was PROMISING anyway — single asset,
single venue's spot flow).

**6.2 "Extremes continue" survives a fourth independent test.** Every cell whose
sign is interpretable points to continuation rather than reversion: E2 up-thrust →
positive excess, E2 down-thrust → negative excess (4h, §6.3), E1a divergence at
highs → *out*performance. The lab's meta-lesson (dump-on-volume, down-streak,
post-crash bounce) now holds on order-flow data too, not just price data. Fade/
reversion hypotheses on BTC should carry a standing negative prior.

**6.3 The real methodological finding: the registered thresholds are too rare at
daily frequency.** 10 of 16 cells failed on n, not on economics. |z60|>2 gives 59–80
events in 6.5 years; `Z20`-sign at a 20-bar extreme gives 66–78. **A follow-up
campaign must pre-register 4h as the PRIMARY grid** (n = 369–487 for the same
cells). But temper the expected value — the 4h numbers were computed here as a
pre-declared kill-only confirmation, so **they are now PEEKED and any future
4h campaign's verdict ceiling is FORWARD-WATCH** (same rule the lab applied to the
hl-native-panel T2 lead). What the peek shows:

| cell (4h, kill-only, NON-PROMOTABLE) | k | n | edge_vs_base | TRAIN | TEST |
|---|---|---|---|---|---|
| E1b_high_zneg | 5 | 369 | +21.5 | +19.7 | +24.2 |
| E1b_high_zneg | 20 | 369 | +34.1 | +29.8 | +39.6 |
| E1b_low_zpos | 5 | 368 | +28.3 | +27.1 | +29.3 |
| E2_thrust_up | 20 | 389 | +24.3 | +37.4 | **+0.1** |
| E2_thrust_dn | 20 | 487 | −48.2 | −76.0 | **−3.5** |

Two things to note before anyone gets excited: (a) the E1b signs are **positive**,
i.e. *opposite* to the divergence hypothesis — weak flow at a 20-bar high predicted
*out*performance, so this would be a new hypothesis, not a confirmation; and (b) the
E2 continuation effect has decayed to **≈0 in the 2024-2026 half** (+0.1 / −3.5 bps)
while being large in TRAIN — the classic pre-ETF-only microstructure decay.

**6.4 What is NOT killed.** This campaign kills *Binance-spot CVD as a daily TS
signal on BTC*. It does not touch: perp/futures taker flow (where most crypto
aggression now lives and which this store does not contain), cross-sectional CVD
across coins, or the HL microstructure forward-collection started 2026-08-26. The
`cvd`/`cvd_delta` columns themselves are **CLEAN and validated for reuse** — grid
complete, no-lookahead by construction (`agg_trades_bar_delta` floors to the bar
open), contemporaneous corr with return stable 0.58–0.74 across all 6 years.

**6.5 Registry lines proposed** (PM to adjudicate; researcher runs no git):

| Corpse | Kill-type | Died of | Resurrect when | Source |
|---|---|---|---|---|
| CVD/price divergence TS (E1a literal, BTC 1d) | 3 + 1 | crash-strip flips the sign (+77.5 → −38.7 bps); TRAIN +89 → TEST −12; condition ≈ unconditional because P(Σcvd_delta<0)=0.85 | no | `cvd-effort-2026-08/` |
| CVD divergence at 20-bar lows (literal mirror) | — | **BLOCKED-N: 5 events in 6.5 yr** — CVD's secular negative drift makes the state non-existent | never (structural) | same |
| CVD thrust |z60|>2 TS, BTC 1d | — | **BLOCKED-N (59/80 events)**; 4h peek says continuation, decayed to ≈0 in TEST | 4h-primary PREREG, ceiling FORWARD-WATCH | same |
| Effort/result efficiency (Wyckoff on real flow) | 4 | k=5: pure-price low-vol filter reproduces 98%; k=20: relative-only (cond mean stays +114bps/20d), short loses (Sharpe −0.43), as a filter it degrades the franchise 0.96 → 0.85 Sharpe; EFFR quintiles non-monotone | no | same |

---

## 7. HONEST CAVEATS

1. `ts_sharpe_*` is a **diagnostic**, computed with an in-sample-selected sign, so it
   is biased upward; it exists only to trigger the mandatory |Sharpe| ≥ 0.7 phase
   breakdown, never to promote. Every triggered look was broken down (out_run.txt
   lines 98-201).
2. Overlap is severe at k=20 (321 raw events → 35 clusters for the E3 cell). The
   block bootstrap handles it for the p-value; means are unaffected but their
   effective precision is closer to the cluster count than the raw count.
3. The E1b / E2 verdicts are **BLOCKED-N, not KILL**. I did not lower the n bar after
   seeing the numbers, and no one should read those rows as evidence either way.
4. Spot Binance only. A null here does not kill "order-flow alpha" — only
   "Binance-spot CVD on BTC at daily frequency".
5. The vol placebo (§5.2) and the EFFR-proxy probe (§5.1) were not in the frozen
   cell list. They are kill-only by construction — they can explain a survivor away
   but can never promote anything — so they spend no look. Declared here explicitly
   rather than quietly folded in.
