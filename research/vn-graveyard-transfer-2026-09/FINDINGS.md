# FINDINGS — campaign `vn-graveyard-transfer-2026-09`

**Do crypto-dead XS alphas transfer to Vietnamese equities?**

*Alpha Researcher (fable), 2026-09-02. PREREG frozen BEFORE any VN factor number existed:*
*`PREREG.md`, sha256 `d3512c999daa68d471c825e8d19aa4c6f63701548f1851fbfa0fcb578b9557a8`*
*(2026-09-02T10:27:17Z, re-verified after the run: `shasum -c` OK).*
*TEST run, single execution: `out_run.txt` + `results.csv`. Post-TEST diagnostics*
*(downgrade-only): `g2_extra.py` → `out_g2_extra.txt`. Protocol log: `DISCLOSURES.md`.*
*Stage: **Tier-1 / STAGE 1**. Nothing here is engine-validated. michu has **no VN venue**;*
*this authorises no config, no capital, no live change.*

---

## 0. HEADLINE

**0 of 9 corpses transfer as a tradeable book. 2 clear BAR-A (information exists), and the
better of the two dies on DSR while the other turns out to be a low-volatility tilt wearing
a momentum label.**

The result that actually matters is not in the pass column. It is this:

> **In 3 of the 9 looks (L2, L5, L7) the DECLARED leg is indistinguishable from a random
> draw while its MIRROR is catastrophically negative — and the same shape governs the
> volatility half-split (§3).** The Vietnamese cross-section carries a lot of
> information — and essentially all of it is about **which stocks to avoid**. That is the
> exact signature Bali-Cakici-Whitelaw predict for a retail market with binding short-sale
> constraints: lottery stocks are overpriced, nobody can short them, so the mispricing can
> only be *avoided*, never *harvested*. **VN forbids the leg where the alpha lives.**

| The avoid-side, TEST 2019-10 → 2026-08, annualised, net of 35bps RT | book CAGR | vs EW-UNIV | vs VN-Index |
|---|---|---|---|
| Highest-`max20` quintile ("vé số") | **−2.91%** | −11.35% | −12.39% |
| Furthest-from-52w-high quintile | **−2.21%** | −10.65% | −11.69% |
| High-volatility **half** of the universe (≈50 names) | +1.37% | −7.07% | −8.11% |
| Lowest-`upfrac20` quintile | +0.98% | −7.45% | −8.49% |
| *(reference)* EW-UNIV / VN-Index | +8.44% / **+9.47%** | — | — |

Panel: **1,608 VN equities × 5,636 sessions, 2004-01-05 → 2026-08-28**, all venues
(HSX 403 / HNX 299 / UPCOM 741 / DELISTED 165), 18% of series end early (survivorship
control). 195 monthly rebalances 2009-06-30 → 2026-08-28.
**TRAIN 2009-06-30 → 2019-10-17 · TEST 2019-10-17 → 2026-08-28, run once.**

---

## 1. VERDICT PER CORPSE

Bars are the frozen ones (PREREG §7). `z` = position in the 50-seed random-quintile null.
**Every verdict below carries the kill-type the PREREG demands.**

| # | Corpse (crypto kill) | TRAIN ex / z | TEST ex / z | vs index | **VERDICT** | kill-type |
|---|---|---|---|---|---|---|
| **L1** | BAB low-beta (type 1) | +0.83% / +1.87 | −4.40% / −0.17 | −5.43% | **STILL-DEAD** | **1** sign-inconsistent |
| **L2** | MAX lottery (type 1) | +2.05% / +2.43 | +1.94% / +1.62 | +0.91% | **STILL-DEAD** (book) | **1** long leg ≈ null |
| **L3** | limit-up count (VN-native) | −0.92% / +1.08 | −6.28% / −0.70 | −7.32% | **STILL-DEAD** | **1** |
| **L4** | Amihud illiquidity (type 4) | −11.67% / −3.81 | −9.68% / −1.66 | −10.72% | **STILL-DEAD** | **4** ×2 gates fired |
| **L5** | 52-week-high (type 1) | +16.05% / +8.80 | **+4.98% / +2.48** | **+3.94%** | **TRANSFERS-AS-SIGNAL** | — (BAR-B fails on DSR) |
| **L6** | `clv10` — the lab's only LIVING series | −1.56% / +0.79 | −2.27% / +0.43 | −3.31% | **INCONCLUSIVE** (TRAIN dead band) → **failed replication** | — |
| **L7** | upfrac20 (type 1) | +0.34% / +1.65 | +1.93% / +1.62 | +0.89% | **STILL-DEAD** (book) | **1** long leg ≈ null |
| **L8** | mom-in-low-vol (type 1) | +10.93% / +6.47 | **+5.43% / +2.61** | +4.39% | **TRANSFERS-AS-SIGNAL, but REDUNDANT-WITH-LOW-VOL** | **4** |
| **L9** | limit-down bounce (types 1+3) | −0.77% / +1.02 | −3.03% / +0.20 | −4.07% | **STILL-DEAD** | **1** dump-continues (5th) |
| D3 | Tết flow (declared power-capped) | — | +3.56% mean, t=+2.78, n=18 | +2.59% vs matched control | **INCONCLUSIVE-POWER** | — |

**Tally: 0 TRANSFERS · 2 TRANSFERS-AS-SIGNAL (1 of them redundant) · 6 STILL-DEAD ·
1 INCONCLUSIVE · 1 INCONCLUSIVE-POWER.**

---

## 2. THE TWO THAT CLEARED BAR-A, AND WHY NEITHER BECOMES A BOOK

### L5 `NEARHIGH_52w` — clears all four BAR-A criteria, then dies on multiplicity

| BAR-A (frozen) | value | |
|---|---|---|
| A1 `z_TEST ≥ 2` | **+2.48** | ✓ |
| A2 sign + dead band | TRAIN +16.05% vs μ_null −3.29%, gap 19.3% ≫ σ 2.20% | ✓ |
| A3 cost bracket 25/35/50 | +5.60% / +4.98% / +4.05% (and ×2 = 70bps: +2.82%) | ✓ |
| A4 crash-strip vs **matched null** | strip −4.37% vs μ_null_strip **−7.39%** (σ 3.39%), z **+0.89** | ✓ |

| BAR-B (frozen) | value | |
|---|---|---|
| B1 vs VN-Index: TEST > +1.0%/yr, TRAIN > 0 | +3.94% / **+0.63%** | ✓ (TRAIN is a hair above zero) |
| B2 cost ×2 | +2.82% | ✓ |
| B3 delay +1 session | +4.89% | ✓ |
| **B4 DSR > 0.95** | **0.066** at n=20 · **0.008** at n=152 | ✗ **FAIL** |

**Why B4 fails, stated plainly:** the TEST excess Sharpe is **+0.29** (daily SR_hat 0.0185),
while the expected *maximum* Sharpe from 20 zero-alpha trials is **0.87** (sr0 0.0548).
The observed edge is **inside the multiplicity noise** — and the daily excess t-stat agrees:
**+0.76**. `z = +2.48` and `t = +0.76` are not in conflict; they answer different questions.
**z** says "this selection beats a random 20-name draw from the same universe over the same
path" (it removes construction luck but the market path is common to all seeds). **t** says
"the excess is small relative to its own daily volatility". Both are reported because a
campaign that quoted only the first would be selling a stronger claim than it owns.

Not momentum (R2 rank-corr vs `mom(252,21)` = **+0.450**, gate is 0.8), so this is a genuine
George-Hwang anchoring result and not the already-dead 12-1 factor. Per-year excess vs
EW-UNIV: TRAIN **8/10** years positive, TEST **4/7** (worst 2023 **−23%**).
**Capacity caveat:** on the top-**60** most liquid names the excess collapses to **+1.35%**
(vs +7.68% on top-150) — the effect lives in the *less* liquid tail of the top-100.

### L8 `MOM_IN_LOWVOL` — passes the frozen interaction bar, fails the honest control

The frozen INTERACTION BAR compared the conditioned book to its own **unconditioned base**
(plain 12-1 momentum), as the interactions PREREG prescribes: **+5.43% vs −9.44% = +14.87%**,
a clear pass. But **both legs of the double sort cleared A1/A2** (declared z +2.61, mirror
z +2.20), which can only mean the *conditioner* is doing the work. Measured directly (E2):

| book | TRAIN ex | TEST ex |
|---|---|---|
| low-vol **half** (≈50 names, EW, **no momentum ranking at all**) | +6.65% | **+5.90%** |
| L8 = top-quintile of momentum **within** that half | +10.93% | **+5.43%** |
| L8 mirror = bottom-quintile of momentum within that half | −1.00% | +4.00% |
| high-vol half (≈50 names, EW) | −7.23% | −7.07% |

**The conditioner alone beats the conditioned book on TEST (+5.90% vs +5.43%): ranking by
momentum inside the low-vol half SUBTRACTS 0.47%/yr.** L8 is a low-volatility tilt with a
momentum label. Verdict **REDUNDANT-WITH-LOW-VOL, kill-type 4** — and low-vol was already
adjudicated KILL on VN for the actionable claim (`opus5-sweep/vn-factors` F3).
L8 also fails BAR-B outright: vs VN-Index it is **−4.49% in TRAIN** and +4.39% in TEST
(sign flip), and DSR **0.080 / 0.010**.

**⚠️ Gate defect, disclosed:** R2 printed `rank-corr(L8, mom) = +1.000 →
REDUNDANT-WITH-KILLED-MOMENTUM`. That is **degenerate by construction** — L8's signal *is*
`mom(252,21)`, only its ranking pool differs — so the gate measured nothing. The E2 table
above is the meaningful test and it reaches the same destination by a valid route.

---

## 3. WHAT ACTUALLY TRANSFERS: THE AVOIDANCE FAMILY

Three looks share one shape — declared leg ≈ null, mirror strongly negative — and the
volatility half-split and the Amihud result belong to the same mechanism (rows 3 and 5 have a
different shape and are listed to show where the family's boundary is):

| look | declared TEST ex | mirror TEST ex | **spread** | mirror z |
|---|---|---|---|---|
| L5 nearhigh | +4.98% | **−10.65%** | **15.63 pp** | −1.93 |
| L2 MAX | +1.94% | **−11.35%** | **13.29 pp** | −2.13 |
| (E2) low-vol vs high-vol half | +5.90% | **−7.07%** | **12.97 pp** | — |
| L7 upfrac | +1.93% | **−7.45%** | **9.38 pp** | −1.03 |
| L4 amihud (mirror = liquid) | −9.68% | −3.31% | −6.37 pp | — |

The mechanism is one mechanism, not five. **G2g settles it:** L4's Amihud result is
reproduced at **146%** by the matched pure-price control `mean(|ret|, 20)` — Amihud in VN is
**volatility wearing a liquidity name** (the `|ret|` numerator dominates the turnover
denominator), which is why its "illiquidity premium" came out *negative*. `D1` agrees:
rank-corr(`max20`, `ivol126`) = **+0.548**. What VN punishes is **realised volatility and
lottery-shape**, and it punishes it consistently across TRAIN and TEST.

**The dissociation worth recording:** low **volatility** pays (+5.90% TEST, +6.65% TRAIN),
low **beta** does not (L1: TEST **−4.40%**, sign-flipped, and its risk-adjusted bar BAR-A′
fails — Sharpe gap −0.13 TEST / −0.07 TRAIN, even though maxDD *is* shallower in both
halves). Beta is correlation-scaled volatility; in VN the payoff is attached to the
**idiosyncratic** part, not to market exposure. So the **Frazzini-Pedersen leverage-constraint
story — the single best ex-ante argument in this campaign — does NOT deliver**, even though
VN has the constraint in a stronger form than the market the theory was written for.

---

## 4. THE FIVE-TIME CONFIRMATION: DUMPS CONTINUE, EVEN UNDER A CIRCUIT BREAKER

L9 was admitted on the strongest VN-specific mechanism available: a ±7% limit **forbids the
shock from completing**, and VN margin desks **force-sell into a market with no bid**. If
"post-crash bounce" ever had a home, it was here. D2 (`out_g2_extra.txt`), entry at the close
of *t+1*, against a **date-matched base rate** of the same eligible universe:

| run length | n | +5d excess (lift) | +10d excess (lift) | +21d excess (lift) |
|---|---|---|---|---|
| 1 lock | 5,254 | −0.58% (**0.853×**) | −0.71% (0.933×) | −0.60% (0.852×) |
| 2 locks | 937 | −0.57% (0.904×) | −0.90% (0.901×) | −0.12% (0.922×) |
| **3+ locks** | **212** | **−2.86% (0.688×)** | **−4.16% (0.714×)** | **−3.42% (0.815×)** |

**Every cell negative, every lift below 1.0, and monotone in run length — the deeper the
forced-selling cascade, the worse the forward return.** Truncation by `min_obs`: 0–8 events
per cell, printed. The weekly-horizon variant is **−11.14%/yr (z −2.98)**, the worst number
in the campaign.

This is the **fifth** independent confirmation of "extremes continue" (after dump-on-volume,
down-streak, jump-response A3 and the `crash-event` campaign) — and the first one in a market
whose microstructure was specifically chosen because it *breaks the crypto kill-mechanism*.
The lesson generalises further than the lab could previously claim: **continuation after a
crash is not an artifact of unbounded 24/7 markets.**

---

## 5. THE LAB'S ONLY LIVING SIGNAL DID NOT REPLICATE

`A1_clv10_wk` is the sole survivor of the 134-look alpha-factory campaign (FORWARD-ONLY,
DSR 0.577). On VN, with an ATC call auction that should make closing pressure *sharper* than
a continuous tape:

* monthly: TRAIN −1.56% (z +0.79), TEST −2.27% (z +0.43) → **INCONCLUSIVE by the frozen
  dead-band rule** (|TRAIN − μ_null| = 1.73% < σ_null 2.20%);
* **horizon-matched weekly** (the crypto survivor's own hold): TEST **−8.00%**, z **−1.19**,
  turnover 44.6×/yr;
* mirror monthly −5.85%, mirror weekly not run (not declared).

By the letter of the pre-registration this is INCONCLUSIVE, not a kill, and I am not going to
launder it into one. **Read as evidence, though, it is a failed out-of-market replication,
and it should lower the prior on `clv10_wk`.** PM adjudication requested: the crypto series
remains FORWARD-ONLY on its own forward criterion, but the registry should record that its
first independent cross-market test came back negative at the matched horizon.

---

## 6. BATTERY — every look, every declared variant (`out_run.txt` §5)

TEST excess vs EW-UNIV. **No variant may promote a KILL; none was allowed to.**

| look | cheap25 | **base35** | exp50 | ×2 (70) | top60 | top150 | tercile | delay+1 |
|---|---|---|---|---|---|---|---|---|
| L1 BAB | −4.06% | **−4.40%** | −4.89% | −5.56% | −8.15% | −11.48% | −1.00% | −3.61% |
| L2 MAX | +2.81% | **+1.94%** | +0.66% | −1.03% | +1.93% | −2.55% | +1.11% | +1.89% |
| L3 limit-up | −5.65% | **−6.28%** | −7.21% | −8.44% | −7.22% | +0.48% | −3.19% | −5.92% |
| L4 amihud | −9.04% | **−9.68%** | −10.63% | −11.89% | −3.30% | −2.46% | −4.06% | −9.60% |
| **L5 nearhigh** | +5.60% | **+4.98%** | +4.05% | +2.82% | **+1.35%** | +7.68% | +2.10% | +4.89% |
| L6 clv10 | −1.43% | **−2.27%** | −3.52% | −5.16% | −4.67% | −3.61% | −1.18% | −4.55% |
| L7 upfrac | +2.96% | **+1.93%** | +0.41% | −1.60% | +3.01% | +2.01% | −1.22% | +1.77% |
| **L8 mom-in-lowvol** | +5.84% | **+5.43%** | +4.83% | +4.03% | **−2.02%** | +2.78% | *n/a* | +6.12% |
| L9 limit-down | −2.30% | **−3.03%** | −4.11% | −5.54% | −1.47% | −2.59% | +1.74% | −2.61% |

*L8's tercile cell is structurally undefined, not a failure: a tercile book needs 2×33 names
ranked inside a ~50-name half. Reported as `n/a`, not as a number.*
**L2 and L7 flip sign at 70bps RT** — whatever little they have is a cost story (kill-type 2
would apply if they had cleared A1). **L8 collapses to −2.02% on the top-60 universe**, the
same capacity signature as L5.

**Redundancy gates (§4 of `out_run.txt`):** R1 lowvol overlap — L1 51.0%, L2 50.4%,
L3 25.2%, all below the 70% threshold → **clear** (so L1/L2/L3 are genuinely distinct from
the dead low-vol factor; they failed on their own merits). R2 — L5 +0.450, L7 +0.129
→ clear; L8 degenerate (§2). R3 — L4 amihud vs −turnover **+0.838 → ATTENTION-SCREEN-
RESTATEMENT** fired, exactly as the NOT-BLIND declaration promised it might. R4 — L9 overlap
with the dead 1-week-reversal quintile 24.7% (distinct; it failed on its own).

---

## 7. NULL, ORACLE AND THE ZERO LINE THAT CHANGED THE ANSWERS

**This campaign's most reusable number: the true zero line is deeply NEGATIVE.**

| null (50 seeds, random 20-name quintile of the same PIT universe) | TRAIN | TEST |
|---|---|---|
| CAGR excess vs EW-UNIV, hist=252 | **−3.29%** (σ 2.20%) | **−3.80%** (σ 3.54%) |
| annualised daily excess | — | −3.40% (σ 3.37%) |
| **same, after dropping the top-20 days** | — | **−7.39%** (σ 3.39%) |

A 20-name quintile carries a **−3.3 to −3.8%/yr** concentration handicap against the 100-name
EW book — five times the −0.71%/yr the parent campaign measured on its HOSE-shaped pool,
because this universe reaches into UPCOM. **Scoring against 0 would have manufactured six
false kills.** And the crash-strip line is the sharper lesson: **stripping the top 20 days
costs the average RANDOM book −3.98%/yr**, so *a negative crash-strip is the null's normal
behaviour*. A4 read against 0 would have failed every look including the honest ones; read
against its matched null, L5 and L8 pass at z +0.89 / +1.15.

**Simulator QA (ported from `vn-factors/qa_sim.py`), all pass:** NULL not positively biased
(t = −1.66, no look-ahead); **ORACLE +357%** CAGR (the signal reaches P&L — a silent no-op
would have faked nine kills); LAG-SHIFT monotone degrading (+0/+1/+5/+21d);
COST monotone decreasing across the frozen bracket; independent weight-based accounting
replication corr **0.9987** (parent campaign: 0.9983).

**Benchmark levels, which reframe every TRAIN number:** EW-UNIV compounded at **−6.90%/yr in
TRAIN** while VN-Index made **+8.52%/yr**; in TEST they nearly agree (**+8.44%** vs
**+9.47%**). So the parent campaign's "EW-UNIV is a contaminated benchmark" finding is
overwhelmingly a **TRAIN-era** phenomenon, and L5's spectacular TRAIN excess of +16.05% vs
EW-UNIV is worth only **+0.63%/yr vs the index**. The null-referencing is what keeps this
from mattering — `z` is computed against random draws from the same universe, so the
benchmark's own level cancels out. That design choice earned its keep.

**D4 survivorship reference:** EW buy-and-hold of *today's* 30 most liquid names, held from
2009, returns **+18.55%/yr vs the index's +8.90%** — a **+9.65%/yr hindsight gift, larger
than every effect measured in this campaign.** (Parent campaign: +8.7pp. Independently
reproduced on a 1,608-name panel.)

---

## 8. THE `filled_share` COLUMN — the confound the provider change created

SSI **omits** each symbol's non-trading sessions where VCI padded them flat; the panel
reindexes to the VNINDEX calendar and forward-fills (close carried, **volume 0**,
**H = L = C**). **20.3% of all stock-days are FILLED**, rising from 2% (2004) to
**27% (2026)** as the panel reaches deeper into UPCOM.

A filled day has `ret = 0`, which **dampens `vol126` and `beta126` for thinly traded names**
— so L1's low-beta leg and L8's low-vol half could have loaded on ILLIQUID rather than
DEFENSIVE names. **Measured, per look, in `results.csv`:** the held books' trailing-126d
filled share is **0.05% – 0.22%** for every one of the 18 monthly books. The ≥1bn VND
turnover screen removes the confound almost entirely — **the books hold names that trade
essentially every session.** The confound is real in the panel and absent from the results,
which is the only way to know it was worth checking.

---

## 9. LIMITS AND WHAT I AM NOT CLAIMING

1. **Not a recommendation to buy anything.** The two BAR-A passes fail BAR-B; DSR 0.066/0.080.
2. **Not engine-validated.** No Tier-2, no `run_from_config` VN instrument, no michu implication.
3. **The avoid-side finding is not a short strategy** — VN retail has no borrow. It is an
   exclusion rule for a long-only book, and its value is bounded by what the excluded names
   would have cost you.
4. **One TEST period, one split.** TEST is 6.9 years covering exactly one boom-bust
   (2020-2022) plus 2023-2026. L5 loses 23% in 2023 alone.
5. **Adjusted-price artifacts survive:** 96 panel-wide sessions with |ret| > 50%, **5 inside
   the eligible universe** (2007-2010 bonus-issue adjustment gaps: PPC, BMC, SD7, SD3, SHN);
   0 above 100% eligible; scale/splice trip-wire 0 eligible. Small, disclosed, not corrected.
6. **Exchange membership is today's, not point-in-time**, so the ±5/7/10/15% band assignment
   is approximate for names that changed venue; the DELISTED bucket is given the narrowest
   (HSX) schedule, which errs conservative. 1.68% of stock-days print beyond their band by
   >2% (ex-dividend adjustments and venue misassignment mixed together).
7. **`UPCOMINDEX` does not exist in any source** — no UPCOM-specific benchmark is available.
8. **D3 Tết is not a result.** t = +2.78 on n = 18 with a matched-control excess of +2.59%
   looks tempting and was **capped at INCONCLUSIVE-POWER in the pre-registration precisely so
   that it could not be promoted after the fact.** The lab has killed the calendar direction
   twice. Next observation: **2027-02-06**.

---

## 10. PROPOSED REGISTRY / GRAVEYARD LINES (PM to adjudicate)

**GRAVEYARD — new rows:**

| Corpse | Kill-type | Died of | Revive when |
|---|---|---|---|
| BAB / low-beta **on VN equities** | 1 | Sign-flip TRAIN +0.83 → TEST −4.40; risk-adjusted bar fails on Sharpe though DD improves. **The leverage-constraint mechanism is present in VN and still does not pay** — what pays is idio-vol, not beta | no |
| MAX-lottery **long-only leg** on VN | 1 | z +1.62 < 2, flips sign at 70bps. **Mechanism confirmed on the mirror (−11.35%) — VN forbids that leg** | only as an exclusion rule inside another book |
| Limit-up-count lottery proxy (VN-native) | 1 | TEST −6.28%; `nlimup20` rank-corr with ivol only +0.235 — it misses the volatility dimension that carries the effect | no |
| Amihud illiquidity on VN | 4 | R3 attention gate (+0.838) **and** G2g price control (146% reproduced) both fired. Amihud in VN = volatility, not liquidity | no |
| `upfrac20` long leg on VN | 1 | z +1.62; flips at 70bps. The "price limit moves information into the frequency channel" mechanism shows only on the mirror | no |
| mom-in-low-vol (I1) on VN | 4 | Conditioner alone beats the conditioned book (+5.90% vs +5.43%): the momentum rank subtracts 0.47%/yr. Redundant with the already-killed low-vol | no |
| Post-limit-down bounce on VN | 1 | **Fifth** "dumps continue": every horizon, every run length, lift 0.688-0.933×, monotone in cascade depth (n=212 at 3+ locks) | no |

**ALPHA-INDEX — new/updated rows:**
* **`vn/nearhigh252` — TRANSFERS-AS-SIGNAL.** Clears BAR-A 4/4 including a matched-null
  crash-strip; fails BAR-B on DSR (0.066 @ n=20). Not momentum (+0.450). Capacity-limited
  (+1.35% on top-60). pnl series saved for the Portfolio Constructor.
* **`ohlc/A1_clv10_wk` — append: FIRST INDEPENDENT CROSS-MARKET TEST RETURNED NEGATIVE.**
  VN monthly INCONCLUSIVE (dead band), **horizon-matched weekly −8.00%/yr (z −1.19)**.
  Verdict unchanged (FORWARD-ONLY on its own forward criterion) but the prior is weaker.
* **`vn/lowvol-half` — observation, not a candidate.** Low-vol half +5.90%/+6.65% vs
  high-vol half −7.07%/−7.23%: a ~13pp/yr spread, same sign both halves, the most robust
  number in the campaign. It is an exclusion rule, and low-vol as a *book* is already dead.

**New standing lab rule proposed (this campaign's methodological product):**
> **A crash-strip must be read against a crash-stripped NULL, not against zero.** Stripping
> the top-20 days costs the average random long-only book −3.98%/yr here. Any campaign that
> read A4-style criteria against 0 has been failing honest looks.

**AGENDA / data requests:**
* **VN30 / VNDiamond point-in-time index membership** (effective dates, adds/drops). This
  campaign's best untested idea is BLOCKED-DATA on it: `second-listing`'s crypto kill-reason
  was verbatim *"perp cung co giãn"* (elastic supply) — **VN equity float is fixed** and the
  quarterly reviews force index funds to trade. The property that killed it is absent in VN.
* Tết forward-observation ticket, next occurrence **2027-02-06**, window −10/+5 sessions,
  pre-registered here, verdict capped.

---

## 11. DISCLOSURES

1. **PREREG frozen and hash-verified before and after the run.** No look was added, dropped,
   re-signed or re-parameterised. `DISCLOSURES.md` D-1…D-7 is the full protocol log.
2. **⚠️ Accidental partial peek (D-2):** during a code-path validation on the *incomplete,
   calendar-broken* store, one column (25bps, 9 values) was seen through a mis-sized `cut`.
   The PREREG was already hashed; nothing was changed. Recorded, not repeated.
3. **The frozen bar was under-implemented in code and completed by hand.** `verdict_for()`
   auto-checks only A1+A2; A3 (cost bracket) and A4 (crash-strip) were applied from the
   printed grid and from `g2_extra.py`. Every "BAR-A-PASS" printed in `out_run.txt` is
   therefore an **A1+A2** verdict; §1 above is the full four-criterion adjudication.
4. **A4's frozen text had a scale mismatch** — it compares a *stripped daily-excess* number
   to a *CAGR-difference* null. Fixed by measuring the stripped statistic across the same 50
   null seeds (E1). This is the conservative direction relative to the alternative naive
   reading (vs 0), which would have failed both survivors.
5. **R2 is degenerate for L8 by construction** (§2); the E2 control replaces it.
6. **L4 was declared NOT-BLIND before the run** (its direction was known from
   `vn-factors`' published turnover finding). Its two mechanical gates both fired, which is
   what the declaration was for.
7. **D3 Tết dates are hardcoded** Gregorian conversions (2009-2026); a ±1 day error is
   immaterial to a 16-session window.
8. **Provider split:** SSI 1,436 symbols / VCI 331 (all indices, 131 liquidity-gap patches,
   40 SSI-empty). One liquid name (NNQ) still has a >10-session hole. See
   `research/alpha-lab/DATA.md` §2b and `_meta/verify_20260902.json`.
9. `results.csv` = the 20 declared signed series, nothing else. Nothing written to
   `data_store/`; no `hlbot/` or `configs/` file touched; no commit.

---

## 12. CHO CHỦ TÀI KHOẢN — PHẦN TIẾNG VIỆT (nghiên cứu, KHÔNG phải khuyến nghị mua bán)

**Câu hỏi anh đặt ra:** những alpha đã chết trên coin, đem sang chứng khoán VN có sống không?

**Trả lời một câu: 9 cái thử, 0 cái thành một rổ đáng bỏ tiền. Nhưng có một thứ chuyển giao
rất mạnh — và nó nằm ở vế "TRÁNH", không phải vế "MUA".**

### Cái transfer thật: tránh cổ phiếu "vé số" và biến động cao

Số thật, giai đoạn TEST 2019-10 → 2026-08, đã trừ phí 0,35%/vòng, so với VN-Index +9,47%/năm:

| Nhóm cổ phiếu | Lợi nhuận/năm nếu ôm nhóm này |
|---|---|
| Nhóm có **phiên tăng mạnh nhất 20 phiên qua** cao nhất (đúng nhóm "sóng") | **−2,91%** |
| Nhóm **xa đỉnh 52 tuần nhất** (đúng nhóm "đang rẻ, đang chiết khấu sâu") | **−2,21%** |
| Nửa **biến động cao** của thị trường (≈50 mã) | +1,37% |
| Nửa **biến động thấp** | +14,34% |
| VN-Index (cứ mua ETF chỉ số mà ôm) | **+9,47%** |

Chênh lệch giữa nửa biến động thấp và nửa biến động cao là **~13 điểm %/năm, và nó giống
nhau ở CẢ hai giai đoạn 2009-2019 lẫn 2019-2026.** Đây là con số vững nhất trong toàn bộ
nghiên cứu này.

**Vì sao?** Sách vở (Bali-Cakici-Whitelaw) nói: ở thị trường mà nhà đầu tư cá nhân chiếm đa
số và **không ai được bán khống**, cổ phiếu "vé số" bị định giá quá cao và **không có cách
nào sửa** — không ai bán khống được để kéo giá về. Nên mispricing chỉ có thể **né**, không
thể **kiếm tiền từ nó**. VN đúng y như vậy: 85-90% retail, không có bán khống. Kết quả đo
được khớp hoàn hảo với lý thuyết: **vế xấu thì xấu rất đều, vế tốt thì chỉ bằng thị trường.**

### Bốn điều cụ thể

1. **Đừng đua mã vừa có phiên tăng dựng đứng.** Nhóm này thua VN-Index **12,4 điểm %/năm**.
2. **"Bắt đáy" sau chuỗi sàn là sai — và càng sàn nhiều càng sai.** Đo 212 lần có **từ 3
   phiên sàn trở lên** trong 5 phiên: 10 phiên sau đó kém mặt bằng chung **−4,16%**, tỷ lệ
   thắng chỉ bằng **0,71 lần** nhóm đối chứng. Với 1 phiên sàn cũng vẫn âm (lift 0,85×).
   Đây là lần thứ **năm** lab đo được "đã rơi thì rơi tiếp" — và lần này trên chính thị
   trường có **trần sàn + bán giải chấp**, tức là nơi đáng lẽ phải có hồi phục nhất.
3. **Mã gần đỉnh 52 tuần tốt hơn mã xa đỉnh — nhưng đừng dùng làm chiến lược.** Chênh lệch
   15,6 điểm %/năm giữa hai đầu là thật, nhưng riêng vế mua chỉ hơn index **+3,94%/năm** và
   **không qua được kiểm định thống kê chống dò tìm (DSR 0,066)**. Nghĩa là: với 20 phép thử,
   một chiến lược vô dụng cũng có thể ra con số đẹp như thế. Coi đây là **quy tắc lọc**, không
   phải hệ thống giao dịch. Riêng năm 2023 nó thua rổ chuẩn **23%**.
4. **Beta thấp KHÔNG bằng biến động thấp.** Rổ "beta thấp" thua **−4,40%/năm**; rổ "biến động
   thấp" hơn **+5,90%/năm**. Nếu anh chọn cổ phiếu phòng thủ, hãy nhìn **độ dao động của
   chính cổ phiếu đó**, đừng nhìn mức độ nó nhúc nhích theo VN-Index.

### Hai điều tôi phải nói thẳng

* **Tự xây rổ khó thắng index.** Trong giai đoạn 2009-2019, rổ đều tay 100 mã thanh khoản
  nhất **lỗ 6,9%/năm** trong khi VN-Index **lãi 8,52%/năm**. Index VN ăn nhờ vài mã siêu vốn
  hoá, và bất kỳ rổ chia đều nào cũng thua.
* **"Quà nhìn lại" +9,65%/năm.** Nếu backtest bằng cách mua 30 mã thanh khoản nhất *hôm nay*
  rồi giả vờ đã nắm từ 2009, kết quả ra **+18,55%/năm** so với index **+8,90%**. Chênh lệch
  đó **không kiếm được trong thời gian thực** — nó lớn hơn mọi hiệu ứng đo được ở đây. Bất kỳ
  ai khoe backtest cổ phiếu VN mà không xử lý chuyện này thì con số của họ là ảo.

### Một hướng thú vị nhưng CHƯA được phép kết luận

Chuỗi **10 phiên trước Tết đến 5 phiên sau Tết**: VN-Index trung bình **+3,56%**, 15/18 năm
dương, cao hơn cửa sổ 16 phiên thông thường **+2,59%**. Nghe rất hay — nhưng **chỉ có 18 lần
quan sát**, và tôi đã **khai trước khi chạy** rằng với n=18 thì dù kết quả thế nào cũng
**không được phép kết luận**. Lab này đã giết hướng "mùa vụ/lịch" hai lần rồi. Ghi lại để
theo dõi tiếp, lần quan sát kế: **06-02-2027**. **Không phải khuyến nghị.**

### Việc này KHÔNG cho phép làm gì

Không có mã nào để mua, không có cấu hình nào được bật, michu không có kênh giao dịch VN.
Toàn bộ phần trên là thông tin cho tài khoản cá nhân anh tự bấm, và phần đáng dùng nhất
của nó là **danh sách nhóm cần tránh**, không phải danh sách cần mua.
