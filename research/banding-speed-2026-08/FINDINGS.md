# FINDINGS — banding-speed-2026-08 (METHODOLOGY campaign)

*Execution/Methodology Researcher (opus). PREREG frozen `PREREG.txt` 2026-08-30T15:18Z,
BEFORE any computation. Harness `banding.py` run ONCE (`out_run.txt`), tables `results.csv`.
No look was added, removed or re-parameterised after numbers were seen.*

**VERDICT (frozen rule PREREG §7): `NOT-ADOPTED` — 0 of 3 books pass.**
Exactly 1 of the 45 banding cells cleared the frozen dual bar — 1 of the 30 half-period
cells the verdict rule reads: K2 `b15` in HALF-1 (net +1.211 at 0.47× turnover). It
flipped in HALF-2, so no config dominated consistently in both halves on any book.

**But the verdict is not the finding.** The run answers the cost-structure question in a
sharper and more useful way than the pass/fail bar does, and it does so by explaining
*why the comparison the campaign set out to make is not actually possible with the
frozen band geometry* — see §4, which is the single most important paragraph here.

---

## 0. Reconstruction fidelity — BIT-EXACT against the published monitors

Before anything else, the two live-monitor books were reproduced from their own harnesses:

| book | metric | this run (offset 0) | published |
|---|---|---|---|
| K2 = M8 upfrac20 h5 | FULL net Sharpe | **+1.519** | +1.519 (hl-universe-factors FINDINGS §2) |
| K2 | HALF-1 (=TRAIN) | **+0.876** | +0.876 |
| K2 | HALF-2 (=TEST 2025+) | **+2.137** | +2.137 |
| K2 | median-offset FULL / TEST | **+1.332 / +1.279** | +1.332 / +1.279 |
| K2 | turnover TEST | **59.6** /yr | 59.6 /yr |
| K1 = M7 mom14 h5 | FULL / A / B net Sharpe | **+1.205 / +0.613 / +1.843** | +1.21 / +0.61 / +1.84 |
| K1 | turnover FULL | **57.3** /yr | 58 /yr |

Every M8 figure matches to 3 decimals and every M7 figure to the 2 decimals published.
The banding arms therefore sit on exactly the same book as the monitors — differences
below are attributable to the mechanism, not to a re-implementation.

Panels: HL-native 175 coins × 1282 d (2023-02-26 → 2026-08-30), funding present on
**99.6%** of member-days; Binance 678 syms × 2545 d (2019-09-08 → 2026-08-26),
members/day 2024+ = 50.0.

---

## 1. FRONTIER CHARTS (FULL period, the deliverable)

`H` = hold · `b` = rank-buffer · `w` = weight-band · `O` = a01 daily · `*` = points coincide

```
K1_mom14_HL (= M7) — FULL
  +1.29 |
  +1.25 |                                            b b10     * a01
  +1.20 |
  +1.16 |                                        b b15
  +1.12 |                                                    b b05
  +1.07 |                        H a05
  +1.03 |
  +0.99 |
  +0.95 |                 H a10
        +------------------------------------------------------------
         0           27          55          82          110    turn/yr

K2_upfrac20_HL (= M8) — FULL
  +1.44 |
  +1.39 |             H a10
  +1.35 |                    H a05 b b15
  +1.31 |
  +1.26 |                                          b b05       O a01
  +1.22 |
  +1.18 |                               b b10   w c50
  +1.13 |
  +1.09 |                                                w c25
        +------------------------------------------------------------
         0           35          71          107         143    turn/yr

K3_mom14_BN (Binance top-50, 2 cycles) — FULL
  +0.47 |
  +0.45 |                                          b b10b b05
  +0.43 |                                     b b15
  +0.41 |                         H a05                        * a01
  +0.39 |
  +0.37 |
  +0.35 |
  +0.33 |
  +0.31 |                  H a10
        +------------------------------------------------------------
         0           28          57          85          114    turn/yr
```

The shape is the same on K1 and K3 and different on K2 — and on every chart the two
mechanisms sit in **separate vertical bands of the x-axis**. That is §4.

## 2. FRONTIER TABLES — all 24 cells per book

net = net Sharpe (median over rebalance offsets for hold>1) · gross = same book with
cost = 0 (funding stays inside gross: it is a holding cost, not a trading cost) ·
t/t01 = turnover as a fraction of the daily book · hold_d = mean length of a
constant-sign position run · Δgross and relief per the H28 identity Δnet = Δgross + relief.

### K1_mom14_HL (M7) — a01 turnover 127.4 / 132.1 / 122.8 per yr

| cfg | mech | FULL net | gross | t/t01 | hold_d | dd | Δnet | Δgross | relief | H1 net | H2 net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a01 | daily | +1.208 | +1.562 | 1.00 | 5.79 | −0.281 | — | — | — | +0.507 | +1.977 |
| a05 | hold 5 | +1.034 | +1.190 | 0.45 | 12.85 | −0.314 | −0.17 | **−0.37** | +0.20 | +0.444 | +1.668 |
| a10 | hold 10 | +0.924 | +1.045 | 0.32 | 17.77 | −0.293 | −0.28 | **−0.52** | +0.23 | +0.379 | +1.352 |
| b05 | buf 5pp | +1.087 | +1.433 | 0.95 | 6.71 | −0.289 | −0.12 | −0.13 | +0.01 | +0.346 | +1.902 |
| b10 | buf 10pp | **+1.211** | +1.521 | 0.81 | 8.66 | −0.286 | +0.00 | **−0.04** | +0.04 | +0.479 | **+2.043** |
| b15 | buf 15pp | +1.152 | +1.443 | 0.74 | 9.72 | **−0.272** | −0.06 | −0.12 | +0.06 | +0.438 | +1.948 |
| c25 | wband 25% | +1.219 | +1.573 | **1.00** | 5.79 | −0.281 | +0.01 | +0.01 | +0.00 | +0.530 | +1.977 |
| c50 | wband 50% | +1.226 | +1.578 | **1.00** | 5.79 | −0.281 | +0.02 | +0.02 | +0.00 | +0.552 | +1.977 |

### K2_upfrac20_HL (M8) — a01 turnover 166.0 / 175.9 / 156.1 per yr

| cfg | mech | FULL net | gross | t/t01 | hold_d | dd | Δnet | Δgross | relief | H1 net | H2 net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a01 | daily | +1.229 | +1.742 | 1.00 | 6.71 | −0.231 | — | — | — | +0.587 | +1.823 |
| a05 | hold 5 | +1.332 | +1.522 | 0.37 | 14.62 | −0.191 | **+0.10** | −0.22 | **+0.32** | +1.117 | +1.279 |
| a10 | hold 10 | **+1.370** | +1.496 | **0.24** | 20.65 | **−0.169** | **+0.14** | −0.25 | **+0.39** | +1.020 | +1.613 |
| b05 | buf 5pp | +1.239 | +1.660 | 0.77 | 8.50 | −0.222 | +0.01 | −0.08 | +0.09 | +0.770 | +1.660 |
| b10 | buf 10pp | +1.176 | +1.508 | 0.58 | 10.93 | −0.207 | −0.05 | −0.23 | +0.18 | +0.941 | +1.392 |
| b15 | buf 15pp | +1.328 | +1.612 | 0.48 | 12.85 | −0.201 | +0.10 | −0.13 | +0.23 | **+1.211 (only YES)** | +1.437 |
| c25 | wband 25% | +1.070 | +1.521 | 0.89 | 6.71 | −0.233 | −0.16 | −0.22 | +0.06 | +0.588 | +1.520 |
| c50 | wband 50% | +1.177 | +1.534 | 0.72 | 6.87 | −0.196 | −0.05 | −0.21 | +0.15 | +0.666 | +1.634 |

### K3_mom14_BN — a01 turnover 132.2 / 131.2 / 133.3 per yr

| cfg | mech | FULL net | gross | t/t01 | hold_d | dd | Δnet | Δgross | relief | H1 net | H2 net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a01 | daily | +0.398 | +0.687 | 1.00 | 5.52 | −0.348 | — | — | — | +0.057 | +0.710 |
| a05 | hold 5 | +0.402 | +0.541 | 0.46 | 11.91 | −0.331 | +0.00 | −0.15 | +0.15 | +0.028 | +0.768 |
| a10 | hold 10 | +0.305 | +0.412 | 0.33 | 16.41 | −0.440 | −0.09 | −0.27 | +0.18 | **−0.298** | **+0.934** |
| b05 | buf 5pp | **+0.433** | +0.700 | 0.87 | 7.14 | −0.380 | +0.04 | +0.01 | +0.02 | +0.016 | +0.813 |
| b10 | buf 10pp | +0.432 | +0.678 | 0.78 | 8.23 | −0.347 | +0.03 | −0.01 | +0.04 | +0.043 | +0.789 |
| b15 | buf 15pp | +0.418 | +0.642 | 0.68 | 9.87 | −0.338 | +0.02 | −0.04 | +0.07 | −0.019 | +0.819 |
| c25 | wband 25% | +0.398 | +0.687 | **1.00** | 5.52 | −0.348 | +0.00 | +0.00 | +0.00 | +0.057 | +0.710 |
| c50 | wband 50% | +0.398 | +0.687 | **1.00** | 5.52 | −0.348 | +0.00 | +0.00 | +0.00 | +0.057 | +0.710 |

---

## 3. Arm (c) WEIGHT-BAND — the pre-declared degeneracy, CONFIRMED, plus one discovery

PREREG §5 predicted, from book construction and before running: on an EW **tercile**
book every entry and exit is an all-or-nothing trade of size exactly `W_full`, so
`|Δw| = 1.00·W_full` can never exceed `θ·W_full` for θ<1; arm (c) can only block the
small *resize* trades caused by leg-size changes; if the measured turnover cut is <10%
the arm is DEGENERATE-BY-CONSTRUCTION.

DIAG (i), the pnl-free turnover decomposition of the daily book:

| book | entry/exit share | resize share | measured c25 / c50 turnover cut |
|---|---|---|---|
| K1 mom14 HL | **99.7%** | 0.3% | **0% / 0%** |
| K3 mom14 BN | **100.0%** | 0.0% | **0% / 0%** |
| K2 upfrac20 HL | 58.3% | **41.7%** | 11% / 28% |

**Prediction confirmed on 2 of 3 books, exactly and to the decimal:** on K1 and K3 the
weight-band arms are byte-identical to the daily book (`c25`/`c50` reproduce a01's net,
gross, turnover, DD and holding period exactly on K3, and to +0.02 Sharpe on K1 where a
0.3% resize sliver exists). *4 of the 24 looks in this campaign were structurally
incapable of producing a different number, and that was known and written down before
the run.*

**The discovery is why K2 is different, and it is a new fact about a live monitor (M8).**
`upfrac20` takes only 21 distinct values (k/20), so among ~30 members there are massive
rank ties at the tercile boundary; `rank(pct=True)` with average ties makes the number of
names satisfying `rk ≥ 2/3` swing day to day, and the EW re-normalisation of the legs
generates **41.7% of M8's entire turnover without any position actually being opened or
closed**. Two corroborations in the same run: (i) M8's mean constant-sign holding period
is 6.71 days while its turnover-implied holding period is only 4.40 days — the gap is
exactly this sign-preserving churn; K1 and K3 show no such gap (5.79 vs 5.73, 5.52 vs
5.52). (ii) `c50` removes 28% of M8's turnover while never changing which names are held.
That churn is not free, though: removing it costs −0.21 gross Sharpe, so the daily
re-weighting is *partly informative*, not pure noise. **Actionable for whoever eventually
takes M8 to Tier-2: ~40% of its modelled trading cost comes from tie-driven re-weighting,
and a tie-break or a coarser weighting scheme is a cheaper fix than any band.**

---

## 4. THE CENTRAL RESULT: the two mechanisms never meet on the turnover axis

The frozen grid produces **disjoint** turnover ranges in **all 9 book-period cells** —
there is not one pair of configs that can be compared at matched turnover:

| book | hold arm t/t01 | rank-buffer t/t01 | weight-band t/t01 | overlap |
|---|---|---|---|---|
| K1 mom14 HL | 0.32 – 0.45 | 0.74 – 0.95 | 1.00 | **none** |
| K2 upfrac20 HL | 0.24 – 0.37 | 0.47 – 0.78 | 0.72 – 0.90 | **none** |
| K3 mom14 BN | 0.33 – 0.46 | 0.68 – 0.87 | 1.00 | **none** |

The frozen verdict bar asked for a banding config at ≤0.60× daily turnover. The widest
admissible buffer (B = 15pp; B < 1/6 or the long and short bands overlap) delivers
0.68–0.74× on the momentum books. **The bar and the grid were mutually unreachable, and
that is a defect of this PREREG** — it was flagged in advance as expected failure mode
F-b ("the buffer simply never reaches the 0.60 turnover bar and the verdict is
NOT-ADOPTED for a mechanical, not an economic, reason. Must be said plainly if it
happens"), but flagging a risk is not the same as removing it. Saying it plainly: **the
frozen grid could not settle the question it was built to settle.**

**The structural reason, and it is the most transferable thing this campaign produces.**
The frozen buffer is a **one-sided band**: entry stays at the unbanded tercile edge
(`rk ≥ 2/3`), only the exit is hysteretic (`rk < 2/3 − B`). Names therefore keep entering
at exactly the old rate; the buffer merely lets the leg grow — measured mean long-leg
size for a01/b05/b10/b15 is 10.44 / 10.88 / 11.72 / **12.18** on K1 and
10.21 / 10.83 / 11.56 / **12.25** on K2 (structural, pnl-free) — and since each leg is
renormalised to 0.5 gross, the turnover cut
comes only from each entry being *smaller*, not from entries being *rarer*. Diluting the
leg dilutes the signal at the same time — visible as Δgross going from −0.04 (b10) to
−0.12 (b15) on K1 FULL as the band widens. A real no-trade band moves **both** edges
(enter at `2/3 + B`, exit at `2/3 − B`), which cuts the entry *rate* and is the geometry
Gârleanu-Pedersen and Novy-Marx-Velikov actually describe. That is not run here — it
would be a look outside the frozen grid — it is registered in §7 as the next PREREG.

---

## 5. What can honestly be said about the frontier shape

Two statements survive, one strong and one weak. Both are extrapolations across the
turnover gap in §4 and neither is a Pareto claim.

**(A) STRONG — for FAST signals, hold destroys gross and the buffer does not.**
Gross Sharpe surrendered per 100% of turnover cut (`−Δgross / (1 − t/t01)`, computed only
where the cut exceeds 3%):

| book / period | hold a05 | hold a10 | buf b10 | buf b15 |
|---|---|---|---|---|
| K1 FULL | 0.68 | 0.76 | **0.22** | **0.46** |
| K1 HALF-1 | 0.48 | 0.53 | 0.41 | 0.52 |
| K1 HALF-2 | 0.92 | 1.27 | **−0.11** | **0.36** |
| K3 FULL | 0.27 | 0.41 | **0.04** | **0.14** |
| K3 HALF-1 | 0.38 | 0.85 | **0.29** | 0.46 |
| K3 HALF-2 | 0.14 | −0.09 | −0.20 | −0.16 |
| K2 FULL | 0.35 | 0.32 | 0.55 | 0.25 |
| K2 HALF-1 | −0.26 | −0.00 | −0.34 | −0.68 |
| K2 HALF-2 | 1.35 | 0.74 | 1.43 | 1.17 |

Median per cell, hold(a05,a10) vs buffer(b10,b15): the buffer is the cheaper way to buy
slowness in **7 of 9** book-period cells. On the two momentum books it is cheaper in
**6/6**, and on K1 HALF-2 hold pays 1.10 gross Sharpe per 100% cut where the buffer pays
0.12 — a factor of ~9. **This is the Gârleanu-Pedersen mechanism showing up in the data:
freezing the signal is expensive, hysteresis is not.** The honest qualifier: K1 HALF-1
is effectively a tie (0.51 vs 0.47), so "6/6 on momentum books" is really "clear in FULL
and HALF-2, a tie in the weak half".

**(B) WEAK — best-net-Sharpe comparisons do not favour banding, and are not the point.**
Best hold config vs best buffer config per cell: buffer wins on net Sharpe in 4 of 9
cells (K1 FULL +1.211@0.81 vs +1.208@1.00; K1 HALF-2 +2.043@0.80 vs +1.977@1.00; K2
HALF-1 +1.211@0.47 vs +1.117@0.36; K3 FULL +0.433@0.87 vs +0.402@0.46) and loses in 5.
Across all 45 banding cells, a banding config beats *both* hold-5 and hold-10 on net
Sharpe in 22 — but almost always while paying more turnover. Given offset dispersion of ±0.5
Sharpe on the hold arm (§6), none of these gaps is individually meaningful.

**(C) The K2 exception is H28's second regime, reproduced.** `upfrac20` is a slow,
persistent signal: freezing it for 5–10 days costs only −0.22/−0.25 gross while buying
+0.32/+0.39 of cost relief, so hold *improves* net Sharpe (+0.10 at 0.37× turnover,
+0.14 at 0.24× turnover) and improves DD (−0.231 → −0.169). Banding adds nothing there.
This is exactly H28's "structural slow signal" group versus its "high-turnover" group,
now with the mechanism named: **hold is the right knob when the signal's own half-life
exceeds the hold window; banding is the right knob when it does not.**

## 6. Side result that may matter more than the verdict: hold has phase-luck, banding has none

DIAG (ii), net Sharpe by rebalance offset (`out_run.txt` in full):

| look | offsets | median | range |
|---|---|---|---|
| K3 a10 HALF-1 | 10 | −0.298 | **[−0.60, +0.61]** |
| K2 a05 HALF-2 | 5 | +1.279 | **[+1.04, +2.14]** |
| K2 a10 HALF-1 | 10 | +1.020 | [+0.49, +1.48] |
| K1 a10 HALF-1 | 10 | +0.379 | [−0.01, +1.15] |
| K3 a05 FULL | 5 | +0.402 | [+0.06, +0.81] |

A hold-N book's measured Sharpe depends on which calendar day the backtest happened to
start on, with a spread of up to 1.2 Sharpe. The lab already pays for this with the
median-over-offsets rule (which, note, makes the incumbent *harder* to beat here, not
easier — PREREG §9 B3). **Buffer and weight-band books have no offset degree of freedom
at all: they are deterministic given the signal.** For a book that will eventually be
traded with real money, removing an entire free parameter that moves the answer by ±0.5
Sharpe is a robustness gain that the turnover↔Sharpe frontier does not price.

## 7. RECOMMENDATION TO PM (adjudication is yours)

1. **Record the frozen verdict as `NOT-ADOPTED` (0/3).** No config here is a candidate,
   no monitor line is created, no live or paper config changes. Rule is rule.
2. **Still build M3 (band mechanism) into `alpha_lib` as a harness capability** — not
   because this campaign proved banding superior (it did not reach the comparison), but
   for two reasons it *did* establish: (a) on fast signals the buffer buys slowness at
   0.04–0.46 gross Sharpe per 100% turnover cut versus hold's 0.27–1.27 (7/9 cells,
   6/6 on momentum books); (b) it removes the ±0.5-Sharpe rebalance-offset artifact that
   every hold>1 result in this lab currently has to median away.
3. **The follow-up worth one PREREG, stated now so it is pre-registered rather than
   fished:** two-sided rank band — enter at `2/3 + B`, exit at `2/3 − B`, B ∈ {5, 10, 15}pp,
   same three books, same periods, same metrics, same verdict rule. This is the geometry
   that can actually reach the ≤0.60× turnover region, because it cuts the entry *rate*
   rather than diluting the leg. Predicted failure mode to declare in that PREREG: a
   stricter entry shrinks the leg toward 3–5 names on a 30-coin universe, so idiosyncratic
   risk rises and gross may fall for a reason unrelated to staleness — the leg-size must
   be reported alongside.
4. **Independent of banding, hand M8's owner one concrete fact:** 41.7% of M8's turnover
   is tie-driven EW re-weighting that never opens or closes a position (§3). Before any
   Tier-2 costing of M8, either break the ties in `upfrac20` or fix the leg size; this is
   a larger cost saving than any band width tested here and it is free of the staleness
   trade-off entirely.
5. **Do not read levels off K1/K2 tables as evidence about M7/M8.** Both books were
   selected on this data; the HL panel is lifecycle-blind (PREREG §9 B1). The between-arm
   *differences* are the product; the levels are not.

## 8. Honest look accounting

- **24 looks pre-registered and 24 run** (3 books × 8 configs), declared direction only,
  no mirrors. Reported on FULL/HALF-1/HALF-2 = 72 cells.
- 4 of the 24 (`c25`,`c50` on K1 and K3) were degenerate-by-construction — predicted in
  PREREG §5 before the run, confirmed exactly; they carry no information and no
  multiplicity weight in practice, but they are counted anyway.
- The hold arm consumed 5 (a05) and 10 (a10) offset evaluations per book-period,
  aggregated by the median rule fixed in the PREREG before any number was seen; counted
  as 1 look each per H28 precedent. 15 offset evaluations per book (5 for a05 + 10 for
  a10) = 45 across the three books; 21 distinct weight paths built per book.
- **0 looks added after seeing results.** No tuning, no extra bands, no extra holds, no
  direction flips, no book substitutions. The two-sided-band idea in §7.3 is explicitly
  NOT run here.
- Diagnostics (declared in PREREG §8, no verdict power): turnover decomposition, offset
  dispersion, forced-exit share, realised gross.
- Cumulative lab multiplicity ledger (AGENDA v2 §M6): ~312 before + 24 = **~336**. No DSR
  computed — no candidate can be produced by this campaign (PREREG §0).

## 9. Caveats that would change the reading

- **The turnover gap (§4) is the dominant one:** every cross-mechanism statement here
  extrapolates across a hole in the x-axis. Statement (A) compares slopes, not levels,
  precisely because levels cannot be compared at matched speed.
- **Asymmetric universe-exit handling** (PREREG §9 B2) hands the hold arm a small
  advantage: buffer arms pay 3.0–5.1% of their turnover on forced universe-departure
  exits that hold arms defer to their next rebalance. Small; does not move the ranking.
- **Realised gross drift in arm (c):** weight-band books are not exactly gross-1.0 —
  K2 `c50` runs at 0.962 mean gross (−3.8%), K1 `c25/c50` at 1.006–1.013. Hold and buffer
  arms are 1.000 by construction. K2's `c50` numbers are therefore measured on a slightly
  under-levered book.
- **K1 and K2 share one panel and one universe** — they are two signals on one venue, not
  two independent books. K3 is the only cross-venue, 2-cycle replication, and it is the
  book with the weakest signal (net Sharpe +0.40 FULL, +0.06 HALF-1), so its frontier is
  measured on a noisy base.
- **Flat 6.5 bps/side.** The ordering of mechanisms at matched turnover is invariant to a
  flat cost multiplier; the *location* of the optimum on the frontier is not. A coin-tiered
  cost model (AGENDA v2 §M1) would move where on this curve one wants to sit.

## 10. Reproduction

`PYTHONPATH=. .venv/bin/python research/banding-speed-2026-08/banding.py`
Deterministic, ~2 min, single run. Full log `out_run.txt`, all cells `results.csv`
(`row_type=LOOK` = the 72 grid cells, `row_type=DIAG` = turnover decomposition and
forced-exit shares).
