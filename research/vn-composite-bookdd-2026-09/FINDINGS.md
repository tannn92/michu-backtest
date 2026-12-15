# FINDINGS — `vn-composite-bookdd-2026-09`

**Can a drawdown control computed on the BOOK ITSELF — a trailing stop, a volatility target,
or a moving average read on the book's own NAV — turn the Vietnamese BCTC quality-value
composite into something a retail spot account can hold?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. PREREG frozen BEFORE any signal→return*
*number of this campaign existed: `PREREG.md`, sha256*
*`04872d17740380135bac467116eedd045a32b8223128060c117e13e7b5e7f19b`. Single TEST execution →*
*`out_run.txt` + `results.csv` + `verdict.json` + `current_state.csv`; the run was repeated*
*once, deterministically, to fix a print format and add one pre-registered battery line —*
*`out_run_v1_displaybug.txt` is the original and `DISCLOSURES.md` §2a carries the diff.*
*Stage: **Tier-1 / STAGE 1**. michu has no VN venue; this authorises no config, no capital,*
*no paper track and no live change.*

---

## 0. HEADLINE

# ❌ VERDICT: **KILL** — kill-type **4** (redundant-with-franchise) **+ 2** (killed-by-fill)

**A control keyed to the book's own path does not rescue the composite either. The parent's
kill mechanism was never about the index: going to cash on *any* signal throws away the
selection edge, because the book's own drawdown carries no information about when the factor
stops paying.**

Frozen bar, scored mechanically on the three Arm-A primaries, net 35bps, against
**BM1 = buy-and-hold VN-Index + 1.5%/yr dividend** (TRAIN +14.30% / −26.3%, TEST +11.13% /
−39.6%). `L1` = the uncontrolled composite (TRAIN +17.01% / −34.6%, TEST +19.31% / −62.2%).

| # | criterion | **A1** stop −15% | **A2** vol-target 20% | **A3** NAV SMA200 |
|---|---|---|---|---|
| **P1** | TEST CAGR ≥ BM1 + 2.0pp | +10.91% **✗** | +12.25% **✗** | **+16.63% ✓** |
| **P2** | TRAIN CAGR ≥ BM1 − 1.0pp | +7.74% **✗** | **+15.21% ✓** | +6.57% **✗** |
| **P3** | maxDD ≤ BM1 in BOTH halves | −55.6% / −49.4% **✗✗** | −23.9% ✓ / −42.0% **✗** | −39.1% **✗** / −31.6% ✓ |
| **P4** | TEST excess > 0 ex-2020&21 | −15.33% **✗** | −6.13% **✗** | −8.07% **✗** |
| **P5** | still > BM1 at 70bps | +10.70% **✗** | +11.49% ✓ | +15.98% ✓ |
| **P6** | crash-strip ≥ matched null-strip | z **+1.44** ✓ | z **+3.16** ✓ | z **+2.55** ✓ |
| **P7** | DSR > 0.95 at n=20 | 0.003 **✗** | 0.006 **✗** | 0.019 **✗** |
| **P8** | not a low-vol tilt | 95% ✓ | 95% ✓ | 95% ✓ |
| **P9a** | ≥ 10pp of TRAIN maxDD saved | **−21.0pp ✗** | **+10.7pp ✓** | −4.5pp **✗** |
| **P9b** | FULL cost ≤ 2.0pp/yr vs `L1` | −8.85%/yr **✗** | −4.35%/yr **✗** | −6.79%/yr **✗** |
| | **score** | 3/11 | 6/11 | 5/11 |

No Arm-A primary passes P1..P9. **No cell of any arm passes even P1+P2+P3**, so PARKED is
not available under the frozen verdict rule either. DSR at the three lineage budgets
(n = 8 / 20 / 29): A1 0.019 / 0.003 / 0.002 · A2 0.032 / 0.006 / 0.003 ·
A3 0.077 / 0.019 / 0.011.

**Three sentences of substance:**

1. **The resurrection trigger's specific claim is TRUE for exactly one control, and it still
   is not enough.** The 20%/yr volatility target cuts the 7-week Apr-May 2014 mid-cap crash
   the index filter could not touch — TRAIN maxDD **−34.6% → −23.9%, +10.7pp saved**, for a
   TRAIN cost of only **1.80pp/yr** and **0.17%/yr** of trading (the index overlay saved
   **0.2pp** there and cost 6.83pp/yr) — and it is the only control that keeps the book above
   the index in TRAIN. But over the full sample it costs **4.35pp/yr**, because the
   composite's high-volatility periods *are* its high-return periods, so P1, P3-TEST, P4, P7
   and P9b all fail.
2. **The two path-triggered controls do the opposite of their purpose, and their remaining
   return is inside the fill bracket.** The −15% trailing stop makes the TRAIN drawdown
   **21.0pp DEEPER** (−55.6% vs −34.6%) by selling the 2014 crash and re-buying the recovery
   (22 stop hits, 44 switches, 2014 return −7.3% against the uncontrolled book's +30.0%);
   and under rule 7i's adverse leg — exit at the fill day's LOW, entry at its HIGH, on a book
   whose mean daily range is ±1.6-1.7% — **A1 falls to TEST −0.98% and A3 to TEST −1.63%**.
   Nothing about them is certifiable.
3. **The parent's kill mechanism generalises, and that is the finding worth keeping.**
   Measured on each control's own state, the composite's excess over its pool is **as large
   or larger while the control is in cash**: A2 TEST **OUT +15.95%/yr vs IN +11.64%**, A1
   TEST OUT +14.17% vs IN +11.59%, and A3 flips sign between halves (TRAIN OUT +18.82% vs IN
   +12.42%; TEST OUT +6.02% vs IN +15.42%). Cash discards the factor's carry no matter what
   triggers it — the failure was never the index, it was the *cash*.

**What this campaign does NOT kill.** Arm B — the composite on the pool with financials kept
and scored on B/M alone — is the strongest object in this lineage on every anti-artifact
axis: TEST **+27.45%** (+16.32pp vs BM1), crash-strip vs matched null-strip **z +5.52** (the
highest z the VN lane has produced), **ex-2020&21 −0.13%** against the composite's −5.70%,
83% of its excess surviving volatility residualisation, and DSR **0.580** at n=20 against the
composite's 0.387. It still fails the bar (TRAIN −2.77pp vs BM1 breaks P2, DSR breaks P7),
it is capped at PARKED by the pre-registered reproduction rule, and §5 shows what it really
is — **B/M on Vietnamese banks after 2019**, with a 3-name bank-only control book returning
TEST +45.27% and TRAIN +3.71%. But it is a *different question* from the one this campaign
asked, and it is the only lead here worth a PREREG.

---

## 1. THE MONEY TABLE (rule 7h — 100 triệu VND, net of every friction)

Window **2012-07-03 → 2026-08-28** (3,535 sessions; the composite cannot start in 2009
because B4 accruals need cash-flow statements VCI does not carry for VN mid-caps before
2012 — inherited from the parent, 11 of 66 rebalances skipped for |P_d| < 40 = 17%, under
the 25% that would have forced INCONCLUSIVE-POWER). TRAIN 7.3 yr · TEST 6.9 yr, every row on
the same window.

| TRAIN 2012-07 → 2019-10 | CAGR | vol | Sharpe | maxDD | 100tr → | vs BM1 |
|---|---|---|---|---|---|---|
| **L1 composite** (no control) | **+17.01%** | 22.3% | 0.82 | −34.6% | 311tr | +2.71 |
| A1 trailing stop −15% | +7.74% | 20.0% | 0.47 | **−55.6%** | 171tr | −6.56 |
| **A2 vol-target 20%** | **+15.21%** | 19.2% | **0.83** | **−23.9%** | 278tr | **+0.91** |
| A3 NAV SMA200 | +6.57% | 19.7% | 0.42 | −39.1% | 158tr | −7.73 |
| X1 A2 × Arm-B pool | +11.81% | 19.1% | 0.68 | −27.2% | 224tr | −2.49 |
| X2 A2 × index overlay | +8.47% | 15.9% | 0.59 | −28.3% | 180tr | −5.84 |
| B financials kept (B/M) | +11.53% | 22.1% | 0.60 | −34.5% | 220tr | −2.77 |
| C index SMA200 month-end | +12.12% | 18.7% | 0.71 | −34.6% | 229tr | −2.18 |
| *ref* index overlay on the BOOK (parent L2) | +10.18% | 18.7% | 0.61 | −34.8% | 202tr | −4.12 |
| *ref* index overlay on the INDEX (parent L4) | +7.05% | 13.4% | 0.58 | −31.1% | 164tr | −7.25 |
| **BM1 VN-Index + 1.5% div** | **+14.30%** | 16.2% | **0.91** | **−26.3%** | 263tr | 0 |
| Z1 pool EW (zero-line) | +1.87% | 21.3% | 0.19 | −35.9% | 114tr | −12.44 |

| TEST 2019-10 → 2026-08 | CAGR | vol | Sharpe | maxDD | 100tr → | vs BM1 |
|---|---|---|---|---|---|---|
| **L1 composite** (no control) | **+19.31%** | 29.4% | 0.75 | **−62.2%** | 332tr | +8.19 |
| A1 trailing stop −15% | +10.91% | 23.0% | 0.57 | −49.4% | 202tr | −0.22 |
| A2 vol-target 20% | +12.25% | 21.9% | 0.64 | −42.0% | 220tr | +1.12 |
| **A3 NAV SMA200** | **+16.63%** | 22.1% | **0.81** | **−31.6%** | 285tr | **+5.50** |
| X1 A2 × Arm-B pool | +17.61% | 21.6% | **0.86** | −43.9% | 301tr | +6.49 |
| X2 A2 × index overlay | +10.09% | 17.1% | 0.65 | −42.6% | 192tr | −1.04 |
| **B financials kept (B/M)** | **+27.45%** | 27.3% | **1.03** | −57.7% | **520tr** | **+16.32** |
| C index SMA200 month-end | +15.30% | 22.0% | 0.76 | −38.0% | 263tr | +4.17 |
| *ref* index overlay on the BOOK | +15.01% | 20.8% | 0.78 | −42.2% | 259tr | +3.88 |
| *ref* index overlay on the INDEX | +10.47% | 14.5% | 0.76 | **−16.5%** | 197tr | −0.66 |
| BM1 VN-Index + 1.5% div | +11.13% | 20.2% | 0.62 | −39.6% | 205tr | 0 |
| **BM2 E1VFVN30 actual ETF** | **+13.26%** | 22.0% | 0.68 | −42.3% | 233tr | +2.13 |
| Z1 pool EW (zero-line) | +6.61% | 26.1% | 0.38 | −64.3% | 155tr | −4.52 |

| FULL 2012-07 → 2026-08 | CAGR | Sharpe | maxDD | 100tr → | cost vs L1 |
|---|---|---|---|---|---|
| L1 composite | **+18.12%** | 0.77 | −62.2% | **1,034tr** | — |
| A1 trailing stop −15% | +9.27% | 0.52 | −55.6% | 347tr | **−8.85pp/yr** |
| A2 vol-target 20% | +13.77% | 0.73 | −42.0% | 611tr | **−4.35pp/yr** |
| A3 NAV SMA200 | +11.34% | 0.62 | −46.8% | 451tr | **−6.79pp/yr** |
| X1 A2 × Arm-B pool | +14.59% | 0.77 | −43.9% | 676tr | — |
| X2 A2 × index overlay | +9.25% | 0.62 | −42.6% | 346tr | — |
| B financials kept | +18.98% | 0.83 | −57.7% | **1,145tr** | — |
| C index SMA200 month-end | +13.65% | 0.73 | −38.0% | 602tr | — |
| BM1 VN-Index + 1.5% div | +12.75% | 0.75 | −43.6% | 539tr | — |

> **BM2 caveat (inherited):** the ETF's VCI history starts 2016-01, so only its **TEST** row
> is comparable to BM1. It matters: against the actually-buyable ETF (+13.26%), **A3's TEST
> edge shrinks from +5.50pp to +3.37pp and A2 turns negative (−1.01pp)** — the P1 threshold
> is benchmark-fragile, exactly as the parent warned.

**Control mechanics.** A1: 44 switches (3.14/yr), 22 stop hits, **0 blocked by T+2**,
80.8% invested, 0.55%/yr of trading cost. A2: 121 exposure changes (8.63/yr, but tiny ones),
0 blocked, mean exposure 82.1%, **0.17%/yr** — the cheapest control in the campaign by 3-8×.
A3: 110 switches (7.84/yr), 15 blocked, 69.8% invested, **1.37%/yr**. For comparison the
index SMA200 daily overlay: 85 switches, 68.2% invested, 1.06%/yr. Warm-up (controls INERT,
not in cash, per PREREG §4g): A2 from 2012-08-27, A1's SMA100 re-entry from 2012-11-20,
A3's SMA200 from 2013-04-18.

## 2. Q2 / P9 — DOES A BOOK CONTROL SAVE THE DRAWDOWN THE INDEX FILTER COULD NOT?

This is the question the parent's resurrection trigger asked, and it has a clean answer:
**one of the three controls does; the other two make it worse.**

The composite's TRAIN maxDD is the **7-week Apr–May 2014 mid-cap crash** (HD-981 rig crisis):
the index fell 15.3%, the book fell 34.6%, and a 200-day index average saved **0.2pp**.

| in the 2014-03-24 → 2014-08-05 episode | drawdown | what it did |
|---|---|---|
| BM1 VN-Index | −15.3% | — |
| L1 composite | −34.6% | the failure to be fixed |
| index SMA200 overlay on the book | −34.8% | **saved nothing** (the parent's kill) |
| A1 trailing stop −15% | **−39.4%** | sold into it, bought the bounce back |
| **A2 vol-target 20%** | **−23.9%** | **saved 10.7pp — P9a PASSES** |
| A3 NAV SMA200 | −34.8% | saved nothing (too slow, same as the index rule) |

**Why A2 works where the others cannot.** A volatility target is the only one of the three
that reacts to *risk* rather than to *loss*. The book's realised vol rose before and during
the 2014 crash, so exposure was already reduced when the drop came; a −15% trailing stop and
a 200-day average are both **triggered by the loss itself**, and on a 7-week crash they fire
near the bottom. That is the mechanism, and it is the one genuine advance this campaign
produces over the parent.

**Why it still fails.** P9b: the full-sample cost is **4.35pp/yr** (1.80pp in TRAIN,
**7.06pp in TEST**). The reason is structural and worth writing down: **on this book,
volatility and return are positively related.** Mean exposure is 82.1% overall, but the
composite's 29.4% TEST volatility against a 20% target means the control sat at roughly
two-thirds exposure through 2020-2021 and 2023 — the years the book made its money (2021
+138.3% uncontrolled vs +80.5% controlled). Vol-targeting a book whose good years are its
wild years is a systematic tax on the right tail.

And the trade is still worse than the franchise's own cheap version:

| | cost | drawdown bought | |
|---|---|---|---|
| index SMA200 on the **INDEX** (franchise #014, TEST) | **−0.66pp/yr** | −39.6% → **−16.5%** | 23.2pp |
| A2 vol-target on the **BOOK** (FULL) | −4.35pp/yr | −62.2% → −42.0% (TEST) | 20.2pp |
| A3 NAV SMA200 on the **BOOK** (FULL) | −6.79pp/yr | −62.2% → −31.6% (TEST) | 30.6pp |
| A1 trailing stop on the **BOOK** (FULL) | −8.85pp/yr | −34.6% → **−55.6%** (TRAIN) | **−21.0pp** |

That row-by-row comparison is what kill-type **4** means here: whatever a retail account
wants from drawdown control, it gets a **far better version of it from the index ETF** than
from any control on this stock book.

## 3. WHY CASH DISCARDS ALPHA — the parent's mechanism, now measured on the book's own state

The parent killed the index overlay with one table: the composite kept beating its own pool
*while the market filter said FLAT*, so going to cash discarded the factor's carry as well as
market beta. The obvious hypothesis was that a **book-keyed** control would not have that
problem. **It does.**

Composite excess over the EW pool, split by each control's own state (%/yr):

| control | TRAIN IN | TRAIN OUT | TEST IN | TEST OUT |
|---|---|---|---|---|
| A1 trailing stop | +15.32 (n=1,522) | +7.78 (n=299) | +11.59 (n=1,333) | **+14.17** (n=382) |
| A2 vol-target | +14.55 (n=1,775) | −3.80 (n=46) | +11.64 (n=1,506) | **+15.95** (n=209) |
| A3 NAV SMA200 | +12.42 (n=1,346) | **+18.82** (n=475) | +15.42 (n=1,122) | +6.02 (n=593) |
| C index month-end | +14.85 | +12.47 | +11.51 | **+13.45** |
| index SMA200 daily | +14.94 | +12.05 | +12.41 | +11.70 |

**In five of the ten half-by-control cells the factor pays MORE while the control is out.**
The only cell that goes the right way with any conviction is A3 on TEST (+15.42 IN vs +6.02
OUT) — and A3 reverses it in TRAIN (+12.42 IN vs +18.82 OUT), which is what
sign-inconsistency looks like. A2's TRAIN "OUT −3.80%" rests on **46 sessions**.

**The generalised statement, which is the campaign's most transferable result:** the
composite's excess over its universe is **not conditional on the book's own drawdown state**.
Whatever the trigger — market average, book average, book drawdown, book volatility — a
long/flat rule spends 18-32% of the sample in cash and pays for it with roughly the full
factor carry over that time. A drawdown control can only be cheap on a book whose bad periods
are *also* the periods it does not earn. This one is not such a book.

## 4. THE 7i FILL BRACKET — where A1 and A3 actually die (kill-type 2)

Friction *helps* a stop (T+2 blocks sells; a +1-session fill means you exit after the
bounce), so rule 7i requires a fill bracket. The book's own intraday range, measured EW over
the held target set, is **mean |high−close| 1.71% and |close−low| 1.60%** — a single VN
session is wider than a whole year of most of these controls' edge.

| | TRAIN CAGR / maxDD | TEST CAGR / maxDD |
|---|---|---|
| **A1** fill=CLOSE (frozen) | +7.74% / −55.6% | +10.91% / −49.4% |
| A1 fill=OPEN | +5.15% / −58.2% | +9.20% / −47.1% |
| **A1 fill=ADVERSE** | **+1.04% / −65.1%** | **−0.98% / −64.5%** |
| **A2** fill=CLOSE (frozen) | +15.21% / −23.9% | +12.25% / −42.0% |
| A2 fill=OPEN | +15.09% / −24.0% | +12.08% / −42.2% |
| **A2 fill=ADVERSE** | **+13.36% / −25.0%** | **+9.80% / −43.0%** |
| **A3** fill=CLOSE (frozen) | +6.57% / −39.1% | +16.63% / −31.6% |
| A3 fill=OPEN | +7.53% / −35.7% | +13.03% / −35.3% |
| **A3 fill=ADVERSE** | **−5.33% / −71.2%** | **−1.63% / −65.1%** |

**A1 and A3 are entirely inside the bracket.** At 3.1 and 7.8 switches/yr on a book with a
±1.6% daily range, an adverse fill costs 5-13pp/yr — more than the whole claimed benefit.
Under rule 7i's plain reading (lower bound ≤ 0 ⇒ nothing certified) **neither can be
certified even if it had passed the bar**. **A2 survives its own bracket** (TRAIN +13.36%,
TEST +9.80%, DD saving intact at +9.6pp TRAIN) because it trades small fractions of the book
rather than the whole of it — which is the second thing this campaign learned: *the size of
the trade the control makes matters more than how often it makes it.*

**And, unlike `wyckoff-vn-panel`, the result is NOT a T+2 artifact.** With the T+2 sell block
turned off: A1 and A2 are **bit-identical** (0 blocked sells in the whole sample — the
controls' holding periods are far longer than 2 sessions), and A3 moves by ≤1.1pp in either
direction (TRAIN +5.45% vs +6.57%, TEST +17.27% vs +16.63%, 15 blocked sells). The named
failure mode from the graveyard did not fire; the money here is not "being forbidden to cut
losses".

## 5. ARM B — the reproduction that survived more of the battery than anything else in the lane

**Reproduction (PREREG §0b-i, not evidence):** parent S3 published TRAIN +11.53% / TEST
+27.45% / TEST DD −57.7%; this run gives **+11.53% / +27.45% / −57.7%** — exact.

**The battery it never got:**

| test | Arm B | (for comparison, `L1`) |
|---|---|---|
| TEST excess vs BM1 | **+16.32pp** | +8.19pp |
| crash-strip vs matched null-strip (rule 7g) | stripped **+8.41%** vs null −8.36% ± 3.04 → **z +5.52** | +0.51% vs −12.37% → z +3.74 |
| **ex-2020&21 TEST excess** | **−0.13%** | **−5.70%** |
| ex-2021 | +8.63% | +1.22% |
| vol126 residualisation | keeps **83%** (rank-corr QV↔vol126 −0.155) | 95% (−0.065) |
| DSR n = 8 / 20 / 29 | **0.800 / 0.580 / 0.489** | (parent: 0.387 at n=12) |
| capacity ADV ≥ 5 tỷ | TRAIN +0.57% (−13.74pp), TEST +25.74% | TRAIN −0.04% (−14.34pp) |
| concentration (drop 5 most-held) | TEST +16.32 → **+11.95pp**, TRAIN −2.77 → −3.82pp | TEST +8.19 → +3.62pp, TRAIN turns negative |
| **P2 (TRAIN vs BM1 −1.0pp)** | **+11.53% vs 14.30% ⇒ FAIL by 2.77pp** | +17.01% ⇒ pass |

**And the bank-leg attribution that decides it (Q4).** The TEST long leg is 373 non-financial
/ 165 bank / 22 broker name-slots, and the financial share of the leg **drifts monotonically
upward**: 7% (2013) → 19% (2017) → 31% (2021) → **44% (2023) → 45% (2026)**.

| sub-book (same leg, split) | TRAIN | TEST | TEST excess vs BM1 | ex-2020&21 |
|---|---|---|---|---|
| Arm B **financial-only** | +5.67% (−8.63pp) | **+36.18%** | +22.76% | **+3.65%** |
| Arm B **non-financial-only** | +12.00% (−2.31pp) | +23.40% | +12.98% | −0.86% |
| **bank-only control book** (B/M top-quintile of the financial subset, median **3 names**) | **+3.71%** (−10.59pp) | **+45.27%** | +29.65% | **+7.59%** |

**Answer to Q4: no, the lift is not "long banks in 2020-21" — it is "long cheap banks from
2019 onward", which is a different and harder objection.** The financial leg keeps a positive
excess after stripping 2020 and 2021 (+3.65%, and +7.59% for the bank-only book), which is
more than the non-financial half manages (−0.86%). But the same leg **loses 10.6pp/yr to the
index across TRAIN**, the book that carries the effect is **three names wide**, and the
composition drift means the object being tested in 2023-2026 is not the object tested in
2013-2016. That is one regime, one sector, one re-rating (VN banks de-rated through 2018-19
and re-rated after), measured once. **It is a lead, not a book** — and by the pre-registered
reproduction rule (§0b-i) it could not have exceeded PARKED here in any case.

## 6. ARM C — inside the noise band (Q5 answered)

**Reproduction:** parent L3 published TRAIN +12.12% / TEST +15.30% / DD −34.6%, −38.0%; this
run gives **+12.12% / +15.30% / −34.6%, −38.0%** — exact.

The parent noted that month-end checking looked better than daily on almost every axis and
was "the only cell that beats BM1's −39.6% drawdown". **The check-day shift shows that is
calendar luck:**

| offset from month end | −3 | −2 | −1 | **0 (primary)** | +1 | +2 | +3 |
|---|---|---|---|---|---|---|---|
| TEST CAGR | +12.88% | +13.45% | +14.80% | **+15.30%** | +16.94% | +17.23% | +14.80% |
| TEST Sharpe | 0.696 | 0.700 | 0.749 | **0.759** | 0.813 | 0.827 | 0.664 |
| TEST maxDD | −40.9% | −42.2% | −38.5% | **−38.0%** | −38.6% | −39.0% | −42.0% |

The primary's Sharpe **+0.759 sits inside the [+0.664, +0.827] band** of the other six
anchors ⇒ reported as **INSIDE NOISE** by the frozen rule. Worse for the parent's
observation: **−38.0% is the shallowest drawdown of all seven anchors** (band −42.2% to
−38.5%), i.e. the single fact that made L3 look like it cleared the DD bar is the luckiest
day of the month. Arm C's ex-2020&21 excess is −10.09%, and it fails P2 by 2.18pp.
`monthend-overlay`'s **NOT-ADOPTED** stands, and this is a second, independent confirmation
of its own C-e "could not distinguish cadence from noise" finding.

## 7. CROSS CELLS — does the book control ADD to the index overlay, or replace it? (Q3)

Best Arm-A by the frozen TRAIN-Sharpe rule = **A2** (+0.83 vs A1 +0.47, A3 +0.42).

| | TRAIN | TEST | FULL 100tr → |
|---|---|---|---|
| L1 composite alone | +17.01% / −34.6% | +19.31% / −62.2% | 1,034tr |
| A2 alone | +15.21% / −23.9% | +12.25% / −42.0% | 611tr |
| index overlay alone (on the book) | +10.18% / −34.8% | +15.01% / −42.2% | 522tr |
| **X2 = A2 × index overlay (stacked)** | **+8.47% / −28.3%** | **+10.09% / −42.6%** | **346tr** |

**Answer to Q3: it neither adds nor replaces — it compounds the cost.** Stacking the two
controls gives a TEST drawdown (−42.6%) no better than either alone while giving up
2.16pp/yr against A2 and 4.92pp/yr against the index overlay, and it ends below the plain
index (BM1 539tr vs 346tr). Two risk overlays on one long-only book is one overlay too many.

**X1 (A2 on the Arm-B pool)** is the best-looking controlled cell in the campaign — TEST
+17.61%, Sharpe **0.86**, crash-strip z **+4.68**, ex-2020&21 **−2.90%** — and it still fails
P2 (TRAIN −2.49pp) and P3 (TEST DD −43.9%). It inherits Arm B's cap.

## 8. SENSITIVITY GRID — reported in full, selected from never (PREREG §10)

| cell | TRAIN (vs BM1) / DD | TEST (vs BM1) / DD | DD ≤ BM1 both |
|---|---|---|---|
| **A1 θ = 10%** | +5.95% (−8.35) / −44.4% | +18.65% (+7.52) / −37.9% | ✗ |
| **A1 θ = 15% PRIMARY** | +7.74% (−6.56) / −55.6% | +10.91% (−0.22) / −49.4% | ✗ |
| A1 θ = 20% | +12.01% (−2.29) / −38.2% | +10.39% (−0.74) / −54.4% | ✗ |
| A1 θ = 25% | +11.68% (−2.63) / −36.7% | +12.15% (+1.02) / −46.7% | ✗ |
| A1 re-entry at next rebalance | +10.50% (−3.81) / −33.5% | +3.08% (−8.05) / −49.3% | ✗ |
| A2 target 15% | +12.22% (−2.09) / **−21.5%** | +9.57% (−1.55) / **−33.3%** | **✓ (the only one)** |
| **A2 target 20% PRIMARY** | +15.21% (+0.91) / −23.9% | +12.25% (+1.12) / −42.0% | ✗ |
| A2 target 25% | +17.20% (+2.89) / −29.1% | +13.93% (+2.81) / −49.7% | ✗ |
| A3 NAV SMA100 | +6.79% (−7.52) / −31.6% | +12.57% (+1.44) / −45.0% | ✗ |
| A3 NAV SMA150 | +9.08% (−5.22) / −31.4% | +13.03% (+1.90) / −38.3% | ✗ |
| **A3 NAV SMA200 PRIMARY** | +6.57% (−7.73) / −39.1% | +16.63% (+5.50) / −31.6% | ✗ |
| cost 25/35/50/70 on A1 | +8.01 / +7.74 / +7.34 / +5.66 | +11.31 / +10.91 / +10.44 / +10.70 | monotone in TRAIN |
| cost 25/35/50/70 on A2 | +15.42 / +15.21 / +14.90 / +14.49 | +12.47 / +12.25 / +11.93 / +11.49 | monotone ✓ |
| cost 25/35/50/70 on A3 | +7.57 / +6.57 / +5.62 / +7.15 | +15.61 / +16.63 / +16.59 / +15.98 | **non-monotone** |
| A2 delay +1 session | +13.95% (−0.36) / −24.2% | +12.29% (+1.17) / −42.4% | ✗ |
| L1 delay +1 session | +16.87% (+2.56) / −34.5% | +18.84% (+7.72) / −62.8% | ✗ |
| ADV ≥ 5 tỷ: L1 | **−0.04%** (−14.34) / −41.3% | +17.58% (+6.46) / −62.2% | ✗ |
| ADV ≥ 5 tỷ: A2 | −1.64% (−15.94) / −38.3% | +10.63% (−0.50) / −42.0% | ✗ |
| ADV ≥ 5 tỷ: Arm B | +0.57% (−13.74) / −34.9% | +25.74% (+14.61) / −57.7% | ✗ |
| Arm C offsets −3..+3 | see §6 | see §6 | ✗ |
| B7 drop-5-most-held (NONFIN) | +12.58% (−1.72) / −33.6% | +14.74% (+3.62) / −63.4% | ✗ |
| B7 drop-5-most-held (Arm B) | +10.48% (−3.82) / −36.5% | +23.08% (+11.95) / −57.7% | ✗ |

**Reading.** (i) **The A1 threshold ladder is a mess, and that is informative**: −10% is the
best TEST cell (+7.52pp) and the second-worst TRAIN cell, −15% is the worst TEST cell, −20%
and −25% sit in between with drawdowns of −54.4% and −46.7%. A parameter whose sign flips
between adjacent settings and between halves is noise with a knob. (ii) **A1's alternative
re-entry rule is worse on TEST by 7.8pp** — the exit is not the problem, the re-entry is
unsolvable. (iii) **A2's ladder is monotone in every direction** (higher target → more
return, deeper drawdown, in both halves) — the only control in the campaign that behaves like
a *parameter* rather than like a *fit*. (iv) The single cell in the whole grid that clears
"drawdown ≤ index in both halves" is **A2 at a 15% target** (−21.5% / −33.3%) — and it pays
2.09pp in TRAIN and 1.55pp in TEST for the privilege, ending below the index in both halves.
That is the honest shape of the trade-off, and it is not a book. (v) **Capacity kills
everything**: at ADV ≥ 5 tỷ VND the composite returns −0.04%/yr in TRAIN against the index's
+14.30%, controlled or not. (vi) A3's cost non-monotonicity (70bps beats 50bps) is a symptom
of a 7.8-switch/yr rule whose fills land on different days at different cost levels — noted,
not defended.

## 9. BATTERY, QA AND HONESTY ITEMS

1. **Reproductions are exact** on `L1`, Arm B and Arm C to the last printed digit (§1, §5,
   §6), and the last-bar composite top-20 reproduces the parent's list name-for-name. The
   machinery is the parent's machinery.
2. **Simulator/control QA in the same run.** Oracle(+21d) decays monotonically with lag
   (+94.2% → +87.7% → +71.8%). `bdd_lib.apply_state` reproduces the parent's
   `qvo_lib.apply_overlay` **bit-identically** on random states (`qa_synth.py` check 1), and
   check 10 proves the state→P&L map is exactly `state[j−2]`. **The `extra_delay=−1`
   "same-close cheat" probe fired on A2 and A3 (cheat is *worse* than honest) and this is
   NOT a leak** — with `extra_delay=−1` the position earning `ret[j]` is `state[j−1]`, still
   strictly causal, so the probe only measures whether acting one session sooner helps, and
   on a book that mean-reverts at a one-day horizon it does not. The PREREG named this probe
   as a certification test; it is not one for this design. Disclosed in full in
   `DISCLOSURES.md` §3 rather than quietly reframed.
3. **Multiplicity (rule 7j).** 8 declared independent looks (arms × primaries + cross cells
   + the bank-only control), with the A1/A2/A3 ladders, the cost bracket, the delay cell, the
   capacity cell and the seven Arm-C offsets explicitly **not** counted as trials because
   they change neither signal nor universe. DSR reported at n = 8 (this campaign),
   **n = 20 (the frozen bar: + the parent's 12)** and n = 29 (+ the grand-parent's 9). The
   Arm-A primaries' daily excess-vs-BM1 Sharpes are +0.0015 / +0.0068 / +0.0171 against an
   expected-max-from-luck of **+0.0670** at n=20: the controls are an order of magnitude
   inside the multiplicity noise. Only Arm B (+0.0720) is above it at all.
4. **Zero-line (rule 7g) applied on both sides.** Every null is a 50-seed random draw from
   the *same* pool run through the *same* control on its *own* NAV. Two facts follow that a
   naive reading would have got backwards: (a) the controls make a **random** book worse too
   (null TEST excess: plain −4.51%, A1 −6.08%, A2 −7.99%), so a positive crash-strip z for a
   controlled arm is measuring the composite's **selection**, not the control's value; and
   (b) crash-stripping a long-only VN book costs ~8pp/yr by construction, so "stripped > 0"
   would have been a false kill for `L1` (+0.51%) and a false pass elsewhere.
5. **No post-hoc look was added.** Everything here comes from the frozen run; there is no
   `g2_extra.py`. The two known-in-advance arms are labelled as reproductions throughout, and
   the one contaminated choice in the fresh arm (the −15% threshold, chosen knowing where the
   book's drawdowns are) was declared in PREREG §0b-iii before the run and is bounded by the
   full ladder in §8.
6. **PREREG §0c held up as written.** Its arithmetic said P2 needed a TRAIN cost ≤ 3.71pp/yr
   (A2 cost 1.80 ⇒ passed; A1 9.27 and A3 10.44 ⇒ failed), and it predicted P4 could only
   improve through 2022 and never through 2025. Outcome: every control's ex-2020&21 excess is
   **worse** than the uncontrolled book's −5.70% (A1 −15.33, A2 −6.13, A3 −8.07), because the
   cash periods did not line up with the index's declines. The pre-registered ceiling
   ("realistic ceiling is PARKED") turned out to be optimistic.
7. **Restatement survivorship** is inherited and undismissable on free VN data.
8. **Last bar is 2026-08-28.** Anyone acting on §11 must re-check the tape.

## 10. REGISTRY / GRAVEYARD LINES (PM to adjudicate)

- **NEW GRAVEYARD ENTRY — `vn-composite-bookdd` (book-level drawdown control on the VN BCTC
  composite): KILL, kill-type 4 + 2.** Three controls read on the book's own NAV (trailing
  stop −15%, vol-target 20%/yr, NAV SMA200), all with T+2 and a +1-session fill: 0/3 on the
  frozen bar, and **no cell of any arm reaches even P1+P2+P3**. Mechanism: (i) the parent's
  kill generalises — the composite's excess over its pool is **as large or larger while the
  control is in cash** (A2 TEST OUT +15.95%/yr vs IN +11.64%), so the failure was the *cash*,
  not the index; (ii) loss-triggered controls invert on a 7-week mid-cap crash — the −15%
  stop makes the TRAIN drawdown **21.0pp deeper** (−55.6% vs −34.6%); (iii) rule 7i: A1 and
  A3 lose all remaining return in the adverse fill bracket (TEST −0.98% / −1.63%) on a book
  with a ±1.6% daily range. **Not a T+2 artifact** (0 blocked sells for A1/A2). **The one
  positive result, worth keeping:** a **20%/yr volatility target is the only control that
  saved the 2014 crash the index filter could not** (TRAIN maxDD −34.6% → −23.9%, +10.7pp,
  for 1.80pp/yr in TRAIN and 0.17%/yr of trading) — P9a PASSES — but it costs 4.35pp/yr over
  the full sample because the book's high-vol years are its high-return years.
  **Resurrection trigger: none for long/flat or exposure-scaling control of this book.** The
  only untested control family left in the parent's list is a **beta cap** (hedge market beta
  rather than cut exposure), and VN retail cannot short or use derivatives — the user's own
  constraint — so it is **BLOCKED-BY-VENUE**, not open.
- **DIRECTION CLOSURE (lab rule, `ARCHITECTURE.md` RESEARCH MEMORY).** "The VN BCTC composite
  as a **BOOK**" is now **0/N for the second consecutive campaign** with the same mechanism
  (`vn-quality-value-overlay` 0/12 on the index overlay; this campaign 0/8 on book-level
  control). **PM should close the direction.** What survives is unchanged and is a *signal*,
  not a book: the composite separates good from bad inside the pool (+12.7%/yr vs a random
  draw, crash-strip z +3.74, 95% intact after vol-residualisation) and loses to VN-Index
  outside 2020-21.
- **APPEND TO the `vn-flow-fundamental` B2/B3/B4 line (status unchanged, PARKED /
  TRANSFERS-AS-SIGNAL):** no risk overlay of any kind — index-keyed or book-keyed — makes the
  composite holdable; the cheapest drawdown control available to this owner remains #014 on
  an index ETF (−0.66pp/yr for 23.2pp of drawdown).
- **APPEND TO `monthend-overlay` NOT-ADOPTED:** second independent confirmation of its own
  C-e finding. On the VN composite the month-end anchor's TEST Sharpe (+0.759) is **inside**
  the [+0.664, +0.827] band of the six neighbouring check days, and its −38.0% drawdown — the
  one number that made it look like it cleared the DD bar — is **the best of all seven
  anchors**. Calendar luck.
- **NEW LEAD, needs its own PREREG — `vn-value-financials` (B/M on VN banks/brokers).**
  Arm B is the strongest object the VN lane has produced on the anti-artifact axes:
  crash-strip **z +5.52** vs matched null, **ex-2020&21 −0.13%** (vs the composite's −5.70%),
  83% surviving vol-residualisation, DSR **0.580 @ n=20** (vs 0.387). It fails P2 (TRAIN
  −2.77pp) and the attribution shows the lift is the **financial leg from 2019 onward**
  (financial-only TEST +36.18%, ex-2020&21 **+3.65%**; a **3-name** bank-only book TEST
  +45.27% but TRAIN +3.71%). That is one sector, one re-rating, one regime, measured once —
  a hypothesis with a mechanism (a de-rated banking sector re-rating on credit normalisation)
  and a clean pre-registrable test (bank B/M vs bank momentum vs bank ROE, PIT, with the
  2013-2018 window as TRAIN). **Prior: medium-low. It is not a promotion of Arm B.**
- **DATA fact (inherited, re-confirmed):** VN cash-flow statements on VCI do not support an
  accruals factor before **2012Q2** on the liquid top-100; any VN campaign needing CFO must
  declare a 2012 start.

---

## 11. CHO CHỦ TÀI KHOẢN (tiếng Việt — nghiên cứu, **KHÔNG phải khuyến nghị mua bán**)

**Câu hỏi đặt ra kỳ này.** Lần trước đã kết luận: rổ ~15 cổ phiếu chọn theo ba tiêu chí báo
cáo tài chính (rẻ theo sổ sách, sinh lời gộp cao, lợi nhuận có tiền mặt đi kèm) thì **chọn cổ
phiếu tốt thật**, nhưng ôm cả rổ thì sụt tới **−62%**, và luật SMA200 đọc trên **CHỈ SỐ**
không cứu được. Kỳ này thử một loại luật khác: **cắt sụt dựa trên chính đường vốn của rổ**,
tức là nhìn tiền của mình đang lời/lỗ/dao động ra sao, chứ không nhìn VN-Index.

Ba luật, mỗi luật quyết định ở giá đóng cửa hôm nay, đặt lệnh phiên sau, có tính T+2 và phí
thật 35 điểm cơ bản một vòng:

- **Luật 1 — cắt lỗ trượt −15%:** NAV rổ rơi 15% từ đỉnh gần nhất → bán sạch; mua lại khi NAV
  vượt lên trên trung bình 100 phiên của chính nó.
- **Luật 2 — khống chế biến động 20%/năm:** mỗi cuối tháng tính độ biến động 60 phiên của rổ,
  giữ tỷ trọng = 20% ÷ độ biến động (tối đa 100%), phần còn lại để tiền mặt.
- **Luật 3 — SMA200 đọc trên NAV rổ** (thay vì đọc trên VN-Index).

### 11.1 Trả lời: KHÔNG luật nào biến rổ này thành cuốn sổ ôm được. Nhưng có 3 bài học đo được

| | 2012-2019 | | 2019-2026 | | 100tr → sau 14 năm |
|---|---|---|---|---|---|
| | lãi/năm | sụt tối đa | lãi/năm | sụt tối đa | |
| **Rổ trần (không luật)** | **+17,0%** | −34,6% | **+19,3%** | **−62,2%** | **1.034tr** |
| Luật 1 — cắt lỗ −15% | +7,7% | **−55,6%** | +10,9% | −49,4% | 347tr |
| Luật 2 — vol-target 20% | +15,2% | **−23,9%** | +12,3% | −42,0% | 611tr |
| Luật 3 — SMA200 trên NAV rổ | +6,6% | −39,1% | +16,6% | −31,6% | 451tr |
| **Chỉ mua chỉ số (+1,5% cổ tức)** | +14,3% | −26,3% | +11,1% | −39,6% | 539tr |

**Bài học 1 — ĐỪNG đặt lệnh cắt lỗ theo phần trăm cho cả danh mục cổ phiếu midcap VN.**
Đây là kết quả gây bất ngờ nhất và nó rất rõ: cắt lỗ −15% làm **sụt tối đa giai đoạn 2012-19
SÂU HƠN 21 điểm phần trăm** (−55,6% thay vì −34,6%). Lý do đo được: cú sập tệ nhất của rổ là
tháng 4-5/2014 (khủng hoảng giàn khoan HD-981) — **7 tuần rồi hồi hết trong 5 tháng**. Luật
cắt lỗ bán gần đáy rồi mua lại sau khi giá đã hồi. Năm 2014 rổ trần **+30,0%**, rổ có cắt lỗ
**−7,3%**. Trong 14 năm luật này chạm ngưỡng 22 lần, đảo trạng thái 44 lần. Và nếu khớp lệnh
ở mức xấu (bán ở giá thấp nhất phiên, mua ở giá cao nhất phiên — hoàn toàn có thật với biên
độ ±1,6%/phiên của rổ này) thì **toàn bộ phần lãi còn lại biến mất** (2019-26 còn −1,0%/năm).

**Bài học 2 — thứ duy nhất có tác dụng là giảm tỷ trọng khi rổ BIẾN ĐỘNG MẠNH, không phải khi
rổ ĐÃ LỖ.** Luật 2 là luật duy nhất cứu được đúng cú sập mà luật SMA200 trên chỉ số bó tay:
tháng 4-5/2014 sụt **−23,9% thay vì −34,6%** (cứu 10,7 điểm %), phí giao dịch chỉ
**0,17%/năm**, và 2012-2019 vẫn nhỉnh hơn chỉ số (+15,2% vs +14,3%). Khác biệt về cơ chế:
biến động **tăng trước** khi giá sập, còn cắt lỗ và đường trung bình chỉ phản ứng **sau khi**
đã lỗ. **Nhưng cái giá là 4,35%/năm trên toàn kỳ**, vì trên rổ này **năm nào lãi to cũng là
năm nào dao động mạnh**: 2021 rổ trần +138%, rổ có luật 2 chỉ +80,5%.

**Bài học 3 — luật rẻ nhất vẫn là SMA200 đọc trên CHỈ SỐ, thực thi bằng ETF.** So sánh trực
tiếp trên cùng giai đoạn 2019-2026: luật đó lấy đi **0,66%/năm** và kéo sụt tối đa từ −39,6%
xuống **−16,5%**. Không luật nào trên rổ cổ phiếu tới gần con số đó: rẻ nhất trong ba luật
trên đây vẫn lấy **4,35%/năm** để cắt 20 điểm %.

**Và một điều nữa: đừng chồng hai luật lên nhau.** Chạy đồng thời luật 2 trên rổ **và**
SMA200 trên chỉ số: 100tr chỉ còn **346tr** sau 14 năm — thua cả việc chỉ mua chỉ số (539tr),
mà sụt tối đa (−42,6%) không hề nông hơn khi chạy riêng lẻ.

### 11.2 Một phát hiện phụ đáng chú ý — nhưng CHƯA phải luật để dùng

Bản có **giữ ngân hàng / chứng khoán / bảo hiểm** (chấm riêng nhóm này bằng P/B) cho
2019-2026 **+27,5%/năm** so với chỉ số +11,1%, và — khác hẳn rổ chính — **bỏ hai năm 2020-21
ra thì vẫn hoà** (−0,1%/năm, trong khi rổ chính là −5,7%/năm). Nhưng: giai đoạn 2012-2019 nó
**thua chỉ số 2,8 điểm %/năm**, và khi tách ra thì phần lãi nằm ở **chân ngân hàng**
(rổ chỉ-ngân-hàng, trung vị **3 mã**, 2019-26 +45,3%/năm nhưng 2012-19 chỉ +3,7% so với chỉ số
+14,3%). Tức là: **"mua ngân hàng rẻ theo P/B" là câu chuyện của riêng giai đoạn sau 2019**,
đo được đúng một lần, trên một ngành, với rổ 3 mã. Nó là **giả thuyết đáng đăng ký kiểm chứng
riêng**, không phải kết luận. Đừng dồn tiền theo nó.

### 11.3 Trạng thái tại phiên cuối cùng có dữ liệu (**2026-08-28** — phải tự kiểm lại bảng giá)

**Đây chính là ví dụ sống của cả campaign: chỉ số nói VÀO, còn rổ cổ phiếu nói RA.**

| tín hiệu | trạng thái 28/08/2026 | từ ngày |
|---|---|---|
| VN-Index 1.832,12 vs SMA200 1.781,83 (**+2,82%**) | **LONG** (luật ngày, mới lật 26/08) | 26/08/2026 |
| SMA200 trên chỉ số, đọc **cuối tháng** | **ĐỨNG NGOÀI** (đọc ở phiên cuối tháng 7) | 04/08/2026 |
| Luật 1 — cắt lỗ −15% trên NAV rổ (rổ đang **−17,13%** dưới đỉnh) | **ĐỨNG NGOÀI** | 15/07/2026 |
| Luật 2 — vol-target: biến động 60 phiên của rổ **22,0%/năm** | tỷ trọng hiện **1,00**; kỳ chốt cuối tháng tới ≈ **0,91** | 02/07/2026 |
| Luật 3 — NAV rổ vs SMA200 của chính nó (**−10,81%**; vs SMA100 −6,75%) | **ĐỨNG NGOÀI** | 24/04/2026 |

- **Rổ đang giữ theo kỳ cơ cấu 30/06/2026 (14 mã):**
  DBC · HAH · HDG · HSG · IDC · NKG · OIL · PC1 · PLX · PNJ · PVD · PVT · VGC · VSC
- **Nếu chấm điểm lại tại phiên 28/08/2026** (rổ 66 mã đủ dữ liệu), **15 mã điểm cao nhất**:
  **PVT · HSG · TCM · VSC · DBC · HDG · HAH · NKG · IDC · OIL · PLX · PVD · PC1 · HHV · VGI**
  (top-20 và điểm chi tiết từng chỉ tiêu: `current_state.csv`)

**Nhắc lại cho rõ:** campaign này kết luận **KILL** cho chính cuốn sổ đó. Ba tiêu chí BCTC vẫn
là **bộ lọc chất lượng tốt để so giữa các mã** — chúng hơn việc bốc ngẫu nhiên 15 mã trong
cùng 100 mã thanh khoản tới +12,7%/năm và qua mọi bài kiểm tra chống-ngẫu-nhiên — nhưng
**không** phải hệ thống để dồn tài khoản, và **không có luật cắt sụt nào sửa được điều đó**.
Danh sách trên là sản phẩm phụ mang tính tham khảo, không phải khuyến nghị mua.

---

## 12. RANH GIỚI (what this campaign cannot claim)

Not engine-validated (no Tier-2; `run_from_config` has no VN instrument), not a
recommendation, not a config or capital change, not fresh OOS for the composite / Arm B /
Arm C, not survivorship-free at the level of restatements. The book-level intraday marks in
§4 are an EW proxy over the target set, not a true NAV path — the bracket is a bracket. The
whole drawdown story rests on **one fast mid-cap crash (2014) and two slow bears** in the VN
sample. Last available session: **2026-08-28**.
