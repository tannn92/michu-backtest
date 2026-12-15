# FINDINGS — `vn-value-financials-2026-09`

**Do cheap Vietnamese financials — banks, brokers, insurers bought on high book-to-market —
outperform expensive ones inside their own sector, and is what is left after removing the
sector bet something a retail spot account could have held?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-05. PREREG frozen BEFORE any signal→return*
*number of this campaign existed: `PREREG.md`, sha256*
*`0c754c7b3a73e97c9bd32d9a3655f7d992f64c1f6a1581fa50293cafcf9623d8`. Single TEST execution →*
*`out_run.txt` (200-seed null) + `results.csv` + `verdict.json` + `current_state.csv`; one*
*post-TEST, downgrade-only addendum → `out_addendum_7k.txt`, disclosed in `DISCLOSURES.md` §5.*
*Stage: **Tier-1 / STAGE 1**. michu has no VN venue; this authorises no config, no capital, no*
*paper track and no live change.*

---

## 0. HEADLINE

# ❌ VERDICT: **KILL as a BOOK** — kill-type **3** (one regime, one half) · **the signal ceiling is FORWARD-ONLY**

### Kill-types 1, 2 and 4 are explicitly REFUTED here — a first for this lane.

**The cheap-financials sort is the cleanest signal-level result the VN lane has produced —
and it lives entirely in the half I already knew the answer to. TRAIN is dead flat, and TRAIN
could never have seen anything smaller than ~8%/yr. Meanwhile the part a retail account can
actually act on is not the selection at all: it is the sector, and the sector has been buyable
in one ticker since March 2020.**

| bar | criterion | number | verdict |
|---|---|---|---|
| **A1** | TEST z vs N1 ≥ 2.0 **and** TRAIN outside the dead zone | TEST **z +4.68** ✓ · TRAIN −0.04% vs null −0.21%, **z +0.05, INSIDE the ±3.92%/yr dead zone** | **✗** |
| **A2** | joint 7-control residual keeps ≥ 50% of the TEST excess | **61%** | ✓ |
| **A3** | best matched-count price-only book reproduces < 70% | **27%** (mom20; mom126 16%, mom252-21 −20%, lowvol126 −40%) | ✓ |
| **A4** | crash-strip ≥ matched null-strip | +11.29% vs −6.31% (sd 3.87) → **z +4.55** | ✓ |
| | | | **BAR-A 3/4** |

| bar | criterion | number | verdict |
|---|---|---|---|
| **B1** | beats BM-F **and** BM-I in money in **both** halves | TRAIN **+8.64%** vs pool +9.67% / index +12.47% ✗ · TEST +43.86% vs +21.02% / +11.13% ✓ | **✗** |
| **B2** | maxDD ≤ BM-I in both halves | TRAIN **−47.1%** vs −26.3% ✗ · TEST **−59.7%** vs −39.6% ✗ | **✗** |
| **B3** | TEST excess vs BM-I ex-2020&21 > 0 | **+5.90%/yr** | ✓ |
| **B4** | DSR > 0.95 at n = 16 | **0.506** (n=8: 0.797 · n=37: 0.200) | **✗** |
| | | | **BAR-B 1/4** |

**Three sentences of substance:**

1. **The selection edge is real in TEST, dead in TRAIN, and TRAIN had no power to see it.**
   TEST selection (book − EW financial pool) is **+17.48%/yr, z +4.68** against a null drawn
   from the *same* pool on the *same* dates at the *same* count; the mirror is symmetric
   (**−15.46%, z −3.53**); the crash-strip survives (**z +4.55**); a matched-count price-only
   book reproduces only **27%** — with its sibling (B/M on VN *non*-financials, −44%) the only
   small G2(g) numbers this lane has, against **91-445%** for every price-adjacent VN corpse;
   and it survives 70bps, the 7i adverse-fill
   bracket, a delay ladder, the statutory-lag PIT clock and a 5 tỷ ADV floor. TRAIN selection
   is **−0.04%/yr (z +0.05)** — but the null's own TRAIN dispersion is ±3.92%/yr, so **TRAIN
   could not have detected any edge below ≈ +7.6%/yr** (post-TEST addendum §2). The TRAIN
   failure is therefore a **power failure, not a refutation** — and equally, it is not evidence.
2. **What a retail account can act on is the sector, not the selection, and the sector needs
   no research.** In TEST the whole book beat the VN-Index by **+28.25%/yr** (annualised mean
   daily excess; **+32.73pp** as a CAGR difference), of which
   **+10.77pp is simply "own equal-weighted liquid financials"**; in TRAIN the sector bet was
   **−1.13%/yr** and the total was **−1.16%/yr**. The sector leg has been purchasable since
   2020-03-18 as **FUESSVFL**, and on the matched window it beat the index in money by
   **+1.68pp/yr** (100tr → **296tr** vs **270tr**; ann-mean daily excess +3.63%/yr) — at a
   **−53.2%** drawdown against the index's −39.6%; the remaining +4.71%/yr of the EW pool over
   the ETF is an equal-weight tilt, not stock picking.
3. **It is not a book, and the gap is not close.** It loses to the index across TRAIN
   (+8.64% vs +12.47%), carries **−47.1% / −59.7%** drawdowns against the index's −26.3% /
   −39.6%, holds a median of **6 names in TRAIN and 11 in TEST**, and its DSR at the direct
   parent's own budget is **0.506**. Strip 2020 and 2021 — the two years that gave +109.5pp and
   +66.8pp of selection — and the whole book beats the index by **+5.90%/yr** while still
   drawing down 60%.

---

## 1. THE MONEY TABLE (rule 7h — 100 triệu VND, net of every friction)

Common window **2013-04-02 → 2026-08-28** (3,348 sessions; TRAIN 6.5yr / TEST 6.9yr).
Frictions: lag 1, T+3→T+2 by date, price-limit locks, **35bps round trip** (0.1% transfer tax
inside the sell leg).

| cell | TRAIN CAGR | DD | TEST CAGR | DD | Sharpe TEST | 100tr TRAIN | 100tr TEST | 100tr FULL |
|---|---|---|---|---|---|---|---|---|
| **V1 `bm` (PRIMARY)** | **+8.64%** | −47.1% | **+43.86%** | −59.7% | +1.37 | 171 | **1,186** | **2,030** |
| V2 `bm ⊥ ROE` | −3.57% | −29.8% | +41.28% | −61.0% | +1.28 | 79 | 1,049 | 829 |
| V3 `bm within sub-sector` | +9.27% | −45.3% | +34.85% | −68.4% | +1.11 | 178 | 764 | 1,357 |
| V1 **mirror** (expensive) | +3.38% | −39.5% | +3.59% | −68.0% | +0.27 | 124 | 127 | 158 |
| V2 mirror | −1.77% | −23.2% | +2.76% | −68.3% | +0.24 | 89 | 120 | 107 |
| V3 mirror | +6.03% | −36.8% | +5.09% | −64.8% | +0.32 | 146 | 140 | 205 |
| **BM-F** EW financial pool | +9.67% | −37.6% | +21.02% | −63.7% | +0.80 | 182 | 366 | 666 |
| **BM-I** VN-Index TR +1.5% | **+12.47%** | **−26.3%** | +11.13% | **−39.6%** | +0.62 | **214** | 205 | 439 |
| BM-L1 PIT VNFINLEAD EW | — | — | +22.30% | −46.7% | +0.90 | — | 376 | — (from 2020-01-03) |
| BM-L2 hold **FUESSVFL** | — | — | +18.52% | −53.2% | +0.73 | — | 296 | — (from 2020-03-18) |

The **mirror is the mechanism check and it passes**: buying the *expensive* tercile of the same
pool turns 100tr into **127tr** over TEST while the cheap tercile turns it into 1,186tr, and the
mirror's TEST selection is **−15.46%/yr (z −3.53)** — an almost perfectly symmetric reflection
of the long leg's +17.48% (z +4.68). Whatever B/M is doing inside VN financials, it is doing it
in both directions.

---

## 2. THE CENTREPIECE — SECTOR vs SELECTION (PREREG §8)

```
book − BM_I   =   ( BM_F − BM_I )   +   ( book − BM_F )
   total            SECTOR BET          SELECTION
```

| look | half | total | = SECTOR BET | + SELECTION | selection share |
|---|---|---|---|---|---|
| **V1** | TRAIN | **−1.16%** | −1.13% | **−0.04%** | +3% |
| **V1** | TEST | **+28.25%** | **+10.77%** | **+17.48%** | **+62%** |
| V2 | TRAIN | −16.41% | −1.13% | −15.29% | +93% |
| V2 | TEST | +26.76% | +10.77% | +15.99% | +60% |
| V3 | TRAIN | −0.91% | −1.13% | +0.21% | −23% |
| V3 | TEST | +22.24% | +10.77% | +11.47% | +52% |

*(CAGR-difference form, V1: TRAIN −3.83% = −2.80% + −1.03%; TEST +32.73% = +9.89% + +22.83%.)*

**The frozen reading rule of §8 fires on TRAIN.** "If SELECTION ≤ 0 in either half, the answer
to Q1 is NO." TRAIN selection is −0.04%, so the answer is NO — with the honest qualifier that
TRAIN's minimum detectable effect is ≈ +7.6%/yr, i.e. TRAIN would also have said NO to a true
+5%/yr edge.

**And the sector half of the decomposition is the operationally important half**, because it is
the half that does not need this campaign:

| leg (TEST, from 2020-03-18 where the ETF exists) | ann-mean daily excess | in money, matched window |
|---|---|---|
| EW financial pool (BM-F) vs **FUESSVFL** | **+4.71%/yr** — an equal-weight tilt, not selection | — |
| **FUESSVFL** vs VN-Index TR | **+3.63%/yr** | **296tr vs 270tr**, CAGR +18.48% vs +16.80% = **+1.68pp/yr**, maxDD **−53.2%** vs −39.6% |
| V1 book vs the PIT **VNFINLEAD** EW basket | +19.53%/yr (from 2020-01-03) | — |
| V1 book vs holding **FUESSVFL** | +21.28%/yr | — |

A retail account that simply held the sector ETF from 2020 captured a *modest* part of this
campaign's headline — **+1.68pp/yr over the index in money** — with none of the book's
4-to-13-name concentration, but still with a −53% drawdown. The two statistics differ because
the ann-mean daily excess ignores compounding path: the ETF's excess is concentrated in up
moves and given back in the 2022 crash. **Both are reported; the money number is the one a
retail account experiences.**

---

## 3. WHY BAR-A FAILS — and why it fails on the one criterion that is a power question

| | TRAIN | TEST |
|---|---|---|
| V1 selection | **−0.04%** | **+17.48%** |
| N1 null mean (200 seeds) | −0.21% (sd 3.92%) | −1.31% (sd 4.01%) |
| z of the book | **+0.05** | **+4.68** |
| dead zone (rule 7e, ±1 sd) | **INSIDE** | outside |
| crash-strip vs matched null-strip (rule 7g) | — | +11.29% vs −6.31% → **z +4.55** |
| **minimum detectable effect at z = 2** | **+7.62%/yr** | +6.71%/yr |

Both halves are run against the **same-pool / same-dates / same-count** null, so the sector is
already netted out of both. The TRAIN half of this campaign covers 23 rebalances of a pool with
a median of 15 names and a book of 6; that sample cannot resolve anything below ~8%/yr, and the
observed value is zero.

**Per-look table (V1 decides; V2/V3 and the mirrors are mechanism evidence only):**

| look | TRAIN sel | z | dead | TEST sel | z | strip z | A2 keep | A3 G2(g) |
|---|---|---|---|---|---|---|---|---|
| **V1 `bm`** | −0.04% | +0.05 | **yes** | **+17.48%** | **+4.68** | +4.55 | 61% | 27% |
| V2 `bm ⊥ ROE` | **−15.29%** | −3.85 | no | +15.99% | +4.31 | +4.01 | 68% | 30% |
| V3 within-sub-sector | +0.21% | +0.11 | **yes** | +11.47% | +3.19 | +3.16 | 65% | 42% |
| V1 mirror | −5.32% | −1.30 | no | −15.46% | −3.53 | −3.65 | n/s | n/s |
| V2 mirror | −13.52% | −3.40 | no | −16.34% | −3.75 | −3.95 | n/s | n/s |
| V3 mirror | −2.96% | −0.70 | yes | −14.20% | −3.22 | −3.34 | n/s | n/s |

**Q4 answered — "cheap for a reason" is REFUTED as the explanation, and mildly INVERTED.**
V2 (B/M residualised on ROE) does not die where V1 lives: it keeps a TEST selection of +15.99%
(z +4.31) and its joint-residual retention is *higher* than V1's (68% vs 61%). And inside the
cheapest tercile, splitting the banks by `provisions / total operating income` gives
**HIGH-provision banks +45.63% vs LOW-provision +25.25%** TEST CAGR over 30 rebalances — the
credit-stress corner is the *paying* corner, which is the direction the mechanism in PREREG §2
predicted and the opposite of the "distressed value trap" objection. **But V2 also destroys the
TRAIN half (−15.29%, z −3.85)**, so this mechanism evidence sits on the same one-regime footing
as everything else here.

**Q5 answered — it is NOT a size or SOE tilt.** Residualising V1 on log market cap alone keeps
**83%** of the TEST excess; on the frozen SOE list alone, **91%**. The long leg's median size
rank inside its own pool ranges 0.29-0.58 (0.50 = the pool median), and its SOE share
(**12% → 5%** across the sample) is *below* the pool's 28% — the book does tilt away from the
state banks, but removing that tilt removes almost none of the result.

**Q6 answered — momentum does NOT explain it, for the first time in this lane.** Single-control
retention: mom20 **96%**, mom126 **93%**, vol126 82%, ROE 92%, prov/TOI 91%, SOE 91%, log-mcap
83%; **joint (all seven) 61%**. And the price-only replication books (rule G2(g)) reproduce
mom20 **27%**, mom126 16%, mom252-21 **−20%**, lowvol126 **−40%**. For comparison, the same
control in this lane's corpses: khối ngoại mua ròng **445%**, PEAD **116%**, earnings
timeliness **91%**, Amihud-VN **146%**. The one prior exception is this campaign's own sibling,
B/M on VN non-financials (**−44%**) — i.e. **the fundamental-value axis is the only VN axis that
has ever been orthogonal to price**, and this campaign is its second independent confirmation.
**"VN continues" is not the answer here.**

---

## 4. IS THE TEST HALF ITSELF ONE EPISODE? (post-TEST addendum §3)

| window | selection (book − BM-F) |
|---|---|
| TEST first half 2019-10-17 → 2023-03-24 | **+24.70%/yr** |
| TEST second half 2023-03-24 → 2026-08-28 | **+10.47%/yr** |
| 2020-2021 | **+40.43%/yr** |
| 2022-2023 | +3.00%/yr |
| 2024-2026 | +14.24%/yr |
| **TEST ex-2020&21** | **+7.98%/yr** (vs index +5.90%) |
| **TEST ex-2023-25** | +23.46%/yr (vs index +36.83%) |
| TEST ex-2021 | +15.61%/yr (vs index +20.33%) |

**Partially answered, and better than expected failure mode §13-1 predicted.** The selection
does *decay* across TEST but it does not vanish: it is positive in every sub-window and
**+7.98%/yr with 2020 and 2021 removed entirely**. That is the strongest ex-boom-years number
this lane has recorded (the composite's was −5.70%, Arm B's −0.13%). It is still **one credit
cycle measured once**, in the half whose answer I already knew before freezing (§0b-i).

---

## 5. PER-YEAR TABLE

| year | V1 book | BM-F pool | BM-I index | V1 − BM-F | V1 − BM-I | mean \|P_d\| | mean k_d |
|---|---|---|---|---|---|---|---|
| 2013 | −0.27% | −2.88% | +0.78% | +2.61% | −1.05% | 12.5 | 4.0 |
| 2014 | +47.70% | +33.35% | +9.73% | +14.35% | +37.98% | 17.0 | 5.8 |
| 2015 | −22.11% | +5.97% | +7.70% | **−28.07%** | −29.80% | 15.0 | 5.0 |
| 2016 | −8.36% | −10.26% | +16.55% | +1.90% | −24.92% | 13.3 | 4.3 |
| 2017 | +91.37% | +52.55% | +50.25% | +38.82% | +41.12% | 16.0 | 5.3 |
| 2018 | −10.62% | −4.77% | −7.96% | −5.85% | −2.66% | 18.5 | 6.2 |
| 2019 | −11.92% | −0.37% | +9.28% | −11.55% | −21.20% | 19.8 | 6.5 |
| **2020** | +176.40% | +66.87% | +16.60% | **+109.53%** | +159.79% | 21.5 | 7.2 |
| **2021** | +176.60% | +109.76% | +37.76% | **+66.84%** | +138.84% | 30.8 | 10.2 |
| 2022 | −44.58% | −50.43% | −31.78% | +5.85% | −12.80% | 31.0 | 10.2 |
| 2023 | +42.35% | +49.17% | +13.87% | −6.82% | +28.48% | 33.0 | 10.8 |
| 2024 | +25.31% | +14.80% | +13.79% | +10.51% | +11.51% | 34.0 | 11.5 |
| 2025 | +66.31% | +28.74% | +42.97% | +37.57% | +23.34% | 37.2 | 12.5 |
| 2026 | +1.38% | −1.91% | +3.66% | +3.29% | −2.29% | 37.7 | 12.3 |

The TRAIN column is not "flat", it is **violent and directionless**: +14.35, **−28.07**, +1.90,
+38.82, −5.85, −11.55 on a 4-to-6 name book. Seven years of that annualise to zero.

---

## 6. THE POOL — the fact that caps this campaign

**There were 9 to 19 liquid listed financials in Vietnam before 2018.** With the brief's
`min_pool = 20`, TRAIN would have kept **3 of 27 quarters** and the frozen
`>25% skipped ⇒ INCONCLUSIVE-POWER` rule would have fired before a single return existed. The
primary was frozen at `min_pool = 12` on that count table (PREREG §3b, §14; disclosed).

| | rebalances 2013+ | TRAIN kept | TEST kept | median \|P_d\| | median k_d |
|---|---|---|---|---|---|
| **primary (top-150, min 12)** | **51 of 55** | **23/27 (85%)** | **28/28 (100%)** | 22 | 7 (TRAIN 6 / TEST 11) |
| liquidity arm (min 20) | 29 | **3/27 (11%)** | 26/28 | 33 | — |

Pool composition (bank / broker / insurer, mean per quarter): 2013 **5.5 / 6.0 / 1.0** →
2019 13.0 / 4.8 / 2.0 → 2026 **22.0 / 14.7 / 1.0**. The object tested in 2013 is not the object
tested in 2026 — the pool nearly tripled and its bank share rose from 44% to 58%.

---

## 7. FULL SENSITIVITY GRID (PREREG §10 — run in full, reported in full, selected from never)

| cell | TRAIN CAGR | TEST CAGR | TEST DD | SELECTION TRAIN | SELECTION TEST | vs index TEST |
|---|---|---|---|---|---|---|
| **PRIMARY tercile · Q · top150 · min12** | **+8.64%** | **+43.86%** | −59.7% | **−0.04%** | **+17.48%** | +28.25% |
| width: quintile | +7.54% | +42.77% | −61.7% | −0.93% | +17.22% | +27.99% |
| width: half | +10.57% | +38.34% | −58.3% | +1.36% | +13.57% | +24.34% |
| width: top-5 names | +6.84% | +43.86% | −61.7% | −1.63% | +17.98% | +28.75% |
| pool: top-100 | +9.01% | +44.98% | −54.9% | +1.62% | +17.98% | +29.09% |
| pool: top-200 | +8.72% | +47.91% | −60.0% | +0.07% | +19.00% | +31.01% |
| min_pool 15 | +4.57% | +43.86% | −59.7% | −0.74% | +17.48% | +28.25% |
| **min_pool 20 (liquidity arm)** | **−3.56%** | +44.67% | −59.7% | −1.09% | +17.91% | +28.93% |
| rebalance MONTHLY | +7.77% | +47.83% | −58.7% | −0.10% | +18.77% | +31.18% |
| rebalance SEMI-ANNUAL | +10.74% | +42.07% | −59.2% | +0.80% | +16.51% | +27.12% |
| cost cheap25 | +8.77% | +44.02% | −59.7% | +0.01% | +17.54% | +28.36% |
| cost exp50 | +8.45% | +43.61% | −59.8% | −0.11% | +17.39% | +28.07% |
| **cost x2_70** | +8.18% | +43.28% | −59.9% | −0.22% | **+17.28%** | +27.84% |
| fill lag 0 | +9.17% | +44.98% | −58.6% | +0.19% | +18.09% | +29.04% |
| fill lag 2 | +8.76% | +43.14% | −61.5% | +0.11% | +16.94% | +27.75% |
| fill lag 3 | +8.24% | +44.56% | −60.7% | +0.07% | +17.50% | +28.77% |
| **sub-book: banks only** | **+13.42%** | +35.51% | −54.8% | **+1.33%** | **+11.01%** | +21.79% |
| sub-book: brokers only | +5.06% | +37.25% | **−81.0%** | −0.10% | +13.66% | +28.09% |
| sub-book: non-bank financials | +2.34% | +29.40% | **−81.0%** | −1.29% | +12.70% | +21.94% |

**Not one of the 19 cells has a TRAIN selection outside ±1.7%/yr** — the TRAIN zero is
structural, not a parameter accident. The **banks-only** sub-book is the direct test of the
lineage's "3-name bank book, TEST +45.27%" claim: run properly against its own pool it gives
a TEST selection of **+11.01%** — *less* than the full financial pool's +17.48%. **The lift is
not "cheap banks"; it is "cheap financials", and the brokers carry a large part of it** (at an
−81% drawdown).

---

## 8. BATTERY, QA AND HONESTY ITEMS

| # | test | result |
|---|---|---|
| B-5 | **concentration** — 37 distinct names ever held, 418 name-slots; top: MBB 46, SHB 46, SHS 27, VIX 26, HDB 22, MSB 20, VND 20, HCM 19, LPB 19, OCB 17 | **drop MBB+SHB+SHS**: TEST selection +17.48% → **+13.12%**, TRAIN −0.04% → **+5.47%**. Dropping the three most-held names *improves* TRAIN. Not a one-name story, but a 4-to-13-name one. |
| B-8 | **oracle(+21d)** | TEST CAGR **+73.9%** vs BM-F +21.0% — the simulator can express a signal |
| B-9 | **cheat-fill / lag ladder** | lag0 +18.27% ≥ lag1 **+17.48%** ≥ lag2 +16.98% (lag3 +18.00%) — decays into the future, as it must |
| B-10 | **rule 7i fill bracket** | CLOSE +43.86% · OPEN +42.96% · **ADVERSE +38.25%** (selection +17.48 / +17.17 / **+15.47**). Gaps on the book's own names on its own fill days: high +1.48%, low +1.95%, open −0.54%. **The lower end of the bracket is comfortably positive** — the rare VN look that is not killed by fill. |
| B-11 | **rule 7k turnover** | book **2.43×/yr**, BM-F 1.32×/yr, frozen null **5.45×/yr** ⇒ the frozen null over-churns 2.2×. Corrected post-TEST (§9). |
| B-12/13 | **composition / SOE / size** | bank share of the long leg 38% (2013) → 62% (2019) → **83% (2024)** → 76% (2026); SOE share 12% → **5%** vs pool 28%; median in-pool size rank 0.29-0.58 |
| B-14 | **prov/TOI split (banks in the cheapest tercile, 30 rebalances)** | HIGH provisions **+45.63%** vs LOW **+25.25%** TEST CAGR |
| B-16 | **sector benchmarks** | vs PIT VNFINLEAD EW +19.53%/yr; vs FUESSVFL +21.28%/yr; **BM-F vs FUESSVFL +4.71%/yr; FUESSVFL vs VN-Index +3.63%/yr** |
| B-17 | **statutory-lag PIT arm** (no `publish_date` anywhere) | TRAIN −0.04% · TEST **+18.33%** — the result does not come from the 2018+ publication clock |
| B-18 | **capacity ADV ≥ 5 tỷ VND** | 35 of 51 rebalances survive; TRAIN −1.78% · TEST **+16.11%** — unlike the composite (which died at this floor), this one does not |
| B-19 | **rule 7l** | within-date coefficient of variation of B/M in the pool = **0.56** ⇒ B/M is not a function of the date; the calendar null does not apply |
| G3 | **DSR (rule 7j)** | n=8 **0.797** · **n=16 (primary) 0.506** · n=37 **0.200**. SR_hat +0.1028 daily, sr0 +0.1024 |

**Honesty items, in descending order of how much they should worry the reader:**

1. **I knew the answer to the TEST half before freezing** (`vn-composite-bookdd` §5 Arm B:
   TEST +27.45%, fin-only +36.18%, bank-only +45.27%). The TEST z of +4.68 is the *third* look
   at that half. This is why the campaign was designed to be decided by TRAIN — and TRAIN is
   the criterion it fails.
2. **TRAIN has no power.** MDE ≈ +7.6%/yr against an observed −0.04%. "Nothing in TRAIN" and
   "no edge in TRAIN" are not the same statement, and this campaign can only make the first.
3. **The book is 4-13 names**, and 4-6 in the half that decides.
4. **The pool nearly tripled and changed shape** across the sample; the 2013 object and the
   2026 object are not the same object.
5. **Restatement survivorship** in book value (latest restated statements only; no free VN
   source has version history) — this biases B/M *toward* whatever was eventually reported.
6. `model_type` is the STATEMENT FORM, not an industry code: EVF (EVN Finance) files on the
   bank form and is therefore a "bank" here.
7. The 7i bracket is a pool-median cost approximation, not a per-name-per-day fill.

---

## 9. POST-TEST ADDENDUM — rule 7k done properly (downgrade-only, `out_addendum_7k.txt`)

The frozen null redraws every quarter and therefore turns over **5.45×/yr against the book's
2.43×/yr** — the exact error that let `vn-pead` print BAR-A 4/4 on a dead book. A **sticky
null** with the same draw rule and a retention rate calibrated to the book's realised turnover
(ρ* = 0.7 → **2.46×/yr**, the closest of a declared grid) gives:

| null | turnover | TRAIN μ | sd | z of book | TEST μ | sd | z of book | strip μ | z strip |
|---|---|---|---|---|---|---|---|---|---|
| N1 (frozen) | 5.45× | −0.21% | 3.92% | **+0.05** | −1.31% | 4.01% | **+4.68** | −6.31% | +4.55 |
| **N1b sticky ρ=0.7** | **2.46×** | **+0.44%** | 3.81% | **−0.12** | −1.09% | 3.69% | **+5.03** | −6.08% | +4.81 |

The correction moves TRAIN in the killing direction (z +0.05 → **−0.12**, still inside the dead
zone) and TEST slightly the other way. **No bar changes.** Recorded because rule 7k requires the
turnover comparison to be published, and because this is the first VN campaign in which the
frozen null over-churned in the direction that could have manufactured a PASS.

---

## 10. REGISTRY / GRAVEYARD LINES (PM to adjudicate)

### 10.1 The one place the frozen verdict table is ambiguous — flagged, not exploited

The harness's mechanical output is **KILL** (catch-all `else` branch). The frozen §9 table has
no explicit row for "BAR-A 3/4 whose sole failure is **A1**": row 3 grants PARKED only when the
sole failure is A2 or A3, row 4 says KILL at ≤ 2/4, and row 5 says a TRAIN-INCONCLUSIVE look
with a positive TEST is **capped at FORWARD-ONLY**. A cap is a ceiling, not a floor, so KILL
stands as written. **My recommendation to the PM, stated plainly: KILL as a BOOK (BAR-B 1/4 is
not ambiguous), and record the SIGNAL as FORWARD-ONLY** — its honest maximum under the
campaign's own rule, and the only verdict that a VN backtest can never improve, because the
pre-2018 pool does not exist.

### 10.2 GRAVEYARD row

| Corpse | Kill-type | Chết vì | Hồi sinh khi | Nguồn |
|---|---|---|---|---|
| **B/M value bên trong RỔ TÀI CHÍNH VN (ngân hàng/CTCK/bảo hiểm) làm SỔ long-only** | **3** (một chu kỳ, một nửa mẫu) — **types 1, 2 và 4 bị BÁC BỎ** | BAR-A 3/4, trượt **duy nhất A1**: selection TRAIN **−0,04%/yr (z +0,05)**, nằm trong dải chết ±3,92% — nhưng MDE của TRAIN là **+7,6%/yr** nên TRAIN là **thiếu power**, không phải bằng chứng phản bác. BAR-B **1/4**: thua index cả TRAIN (+8,64 vs +12,47%), DD −47,1/−59,7% vs −26,3/−39,6%, DSR **0,506** @n=16. Sổ rộng 4-13 mã (TRAIN 6). Thông tin ở TEST là THẬT và sạch nhất lane: z **+4,68** vs null cùng-rổ-cùng-ngày-cùng-số-lượng (7k sticky: +5,03), mirror đối xứng −15,46% z −3,53, crash-strip z +4,55, **G2(g) chỉ 27%** (cùng với B/M phi-tài-chính −44% là hai số G2g nhỏ duy nhất của lane; mọi xác VN cận-giá 91-445%), sống ở 70bps, bracket 7i ADVERSE +15,47%, PIT lag pháp định +18,33%, ADV 5 tỷ +16,11%, ex-2020&21 **+7,98%** vs rổ. Nhưng nửa TEST là nửa TÔI ĐÃ BIẾT ĐÁP ÁN trước khi đóng băng | chỉ bằng **forward** (2026-09 →) hoặc bằng một thị trường thứ hai có rổ tài chính ≥ 20 mã thanh khoản suốt 2005-2018 (VN không có: 9-19 mã trước 2018) | `vn-value-financials-2026-09/` |

### 10.3 ALPHA-INDEX row

| Alpha | Mô tả | Trạng thái | Gate | Nguồn |
|---|---|---|---|---|
| **VN financial-sector B/M (V1)** | Tercile rẻ nhất theo B/M trong rổ tài chính PIT top-150 (min 12 mã), EW, quý, 35bps, T+2, khoá biên độ. SELECTION (vs rổ tài chính EW) TEST **+17,48%/yr z +4,68**, TRAIN −0,04% z +0,05 (dải chết, MDE +7,6%) | **KILL làm SỔ · FORWARD-ONLY làm TÍN HIỆU** 2026-09-05 — trần theo luật đóng băng của chính campaign; không bao giờ nâng được bằng backtest VN | BAR-A 3/4 (trượt A1) · BAR-B 1/4 | `vn-value-financials-2026-09/FINDINGS.md` |
| **Quan sát: SECTOR BET tách khỏi SELECTION** | Rổ tài chính EW thắng VN-Index **+10,77%/yr** ở TEST và **−1,13%/yr** ở TRAIN; FUESSVFL (ETF, 2020-03→) một mình thắng index **+3,63%/yr**; rổ EW thắng ETF thêm +4,71%/yr (nghiêng equal-weight, không phải chọn mã) | **OBSERVATION 2026-09-05** — lần đầu lane VN tách được "đặt cược NGÀNH" khỏi "chọn MÃ"; phần dùng tay được là ngành, và ngành mua bằng 1 mã | — | §2 |
| ~~lead `vn-value-financials`~~ | mở bởi `vn-composite-bookdd` Arm B | **ĐÃ CHẠY → đóng** (dòng trên) | — | — |

### 10.4 Is the VN stock-picking lane now closed by the lab's own rule?

**Yes for BOOKS, and the rule is not close.** ARCHITECTURE's budget rule is *"một family 0/N
hai lần liên tiếp với cùng cơ chế → đóng hướng đó"*. On BAR-B (or its equivalent), VN
stock-picking books are now **0-for-8 consecutively**: `vn-factors` (mom/rev/lowvol),
`vn-graveyard-transfer` (9 corpses, 0 transfers as books), `vn-flow-fundamental`,
`vn-quality-value-overlay`, `vn-composite-bookdd` (0/8 cells), `vn-pead`,
`vn-earnings-timeliness`, and this one (1/4) — nine if `wyckoff-vn-panel` (KILL 2+3 on the
1,499-name VN panel) is counted, which it should be. Every one of them loses to the VN-Index in
at least one half, and every one draws down harder than it.

**No for the fundamental-value SIGNAL axis — but VN data can no longer settle it.** That axis is
now 3-for-3 at clearing the anti-artifact battery (`nearhigh252` SIGNAL-ONLY, B/M-on-
non-financials TRANSFERS-AS-SIGNAL, and this one at BAR-A 3/4 with the lane's best G2(g)). What
it has never had is a half of the sample with both power and independence: the VN financial
pool before 2018 is 9-19 names, and the post-2018 half is the half every one of these campaigns
already knew the answer to. **Further VN backtesting on this axis is budget spent for
information that cannot arrive.** The only two ways forward are (a) forward observation from
2026-09, and (b) a second market with a financial sector deep enough in 2005-2018 — neither of
which is a VN campaign.

---

## 11. CHO CHỦ TÀI KHOẢN (tiếng Việt — nghiên cứu, **KHÔNG phải khuyến nghị mua bán**)

### 11.1 Trả lời thẳng: luật "mua ngân hàng/chứng khoán rẻ theo P/B" **KHÔNG chuyển giao được**

BAR-A **trượt** (3/4). Theo đúng luật đóng băng trước khi chạy, campaign này **không đưa ra
danh sách mã để mua**. Lý do nói cho gọn:

1. **Nửa TRAIN 2013-2019 bằng 0.** Chọn mã rẻ trong rổ tài chính hơn rổ tài chính đúng
   **−0,04%/năm** trong 6,5 năm. Không âm, không dương — bằng không. (Ngay cả nếu có thật một
   lợi thế +5%/năm thì mẫu TRAIN cũng **không đủ nhạy để thấy**: ngưỡng nhìn thấy được là
   ~+7,6%/năm. Nên đây là "không biết", chứ không phải "chắc chắn không có".)
2. **Toàn bộ số đẹp nằm ở nửa 2019-2026** — đúng cái nửa mà lab **đã biết đáp án từ trước**
   (campaign trước đã in +27,45%/năm cho một biến thể). Không được tính là bằng chứng mới.
3. **Nó không phải cuốn sổ.** Sụt tối đa **−47%** (2013-19) và **−59,7%** (2019-26), trong khi
   VN-Index sụt −26% và −40%. Sổ chỉ có **4-13 mã**. Nửa TRAIN nó **thua VN-Index**
   (+8,64% vs +12,47%/năm).
4. Trước 2018 **cả sàn VN chỉ có 9-19 mã tài chính đủ thanh khoản**. Không có dữ liệu để trả lời
   câu hỏi này bằng backtest, và sẽ không bao giờ có.

### 11.2 Nhưng có MỘT phần đo được rõ, và nó **không cần chọn mã**

Tách phép cộng: `sổ − VN-Index = (rổ tài chính − VN-Index) + (chọn mã − rổ tài chính)`.

- **Phần "ngành"** (chỉ cần nắm cả rổ tài chính, không chọn mã): TEST **+10,77%/năm** hơn
  VN-Index. Nhưng TRAIN **−1,13%/năm** — tức là **cũng phụ thuộc chu kỳ**, không phải luật.
- Phần này **mua được bằng đúng 1 mã**: **FUESSVFL** (ETF SSIAM VNFIN LEAD, có giá từ
  18/03/2020). Từ đó tới 28/08/2026, **cùng cửa sổ**: FUESSVFL 100tr → **296tr** (+18,48%/năm),
  VN-Index TR 100tr → **270tr** (+16,80%/năm) — **hơn chỉ 1,68 điểm %/năm**, và **sụt tối đa
  −53,2% so với −39,6%** của chỉ số. (Con số "+3,63%/năm" trong bảng kỹ thuật là chênh lệch
  trung bình ngày, không phải tiền; tiền là 1,68 điểm %.)
- Rổ tài chính chia đều (EW) còn hơn ETF thêm **+4,71%/năm**, nhưng đó là hiệu ứng **chia đều**
  (ETF trọng số vốn hoá, bị VCB/BID/CTG áp đảo), **không phải** chọn mã rẻ.

**Kết luận dùng tay:** campaign này **không cho luật mới nào để dùng tay**. Nếu vẫn muốn đánh
cược vào ngành tài chính VN thì mua ETF ngành chứ đừng đi chọn mã P/B rẻ — nhưng ngay cả cược
ngành cũng chỉ hơn chỉ số **1,68 điểm %/năm** trong 6,5 năm tốt nhất của nó, **âm trong
2013-2019**, và sụt **−53%** năm 2022. Đổi lấy 1,68 điểm %/năm để nhận thêm 14 điểm % sụt giá
là một trao đổi tồi. Đây là mô tả quá khứ, không phải dự báo.

### 11.3 Hai quan sát phụ đáng ghi (CHƯA phải luật)

- **Ngân hàng trích lập DỰ PHÒNG NHIỀU lại là nhóm trả tiền**, không phải nhóm "rẻ vì có lý do":
  trong nhóm rẻ nhất, ngân hàng có `dự phòng/tổng thu nhập hoạt động` CAO đạt **+45,6%/năm** ở
  TEST, nhóm THẤP chỉ **+25,3%/năm** (30 kỳ). Đúng cơ chế đã viết trong PREREG — nhưng chỉ ở
  nửa TEST.
- **Không phải nghiêng theo quy mô hay theo "ngân hàng nhà nước".** Bỏ ảnh hưởng vốn hoá vẫn
  giữ 83% khoảng cách; bỏ ảnh hưởng SOE vẫn giữ 91%. Sổ ôm **5-12% mã nhà nước** trong khi rổ
  có 28% — nhưng gỡ cái nghiêng đó ra gần như không mất gì.
- **Chân "chỉ ngân hàng" YẾU HƠN chân cả rổ tài chính** (+11,01% vs +17,48% ở TEST). Câu chuyện
  "ngân hàng rẻ" mà campaign mẹ để lại **không đúng** — công ty chứng khoán gánh một phần lớn,
  với sụt tối đa **−81%**.

### 11.4 Trạng thái tại phiên cuối có dữ liệu (2026-08-28) — **chẩn đoán, không phải lệnh mua**

`current_state.csv` ghi đủ 40 mã tài chính trong rổ PIT top-150 với B/M, P/B, ROE,
dự phòng/TOI, vốn hoá và ADV60. Vì BAR-A trượt, **file này để đọc hiểu, không phải để mua**:
13 mã rẻ nhất theo B/M hôm đó là VAB, SHB, KLB, BVS, OCB, TPB, EVF, VFS, NAB, MSB, BVB, VIX,
VIB — trong đó **VAB 7,5 tỷ/phiên và KLB 7,3 tỷ/phiên** là mức thanh khoản mà một lệnh vài trăm
triệu đã làm lệch giá. Phải tự kiểm lại bảng giá và BCTC trước khi làm bất cứ điều gì.

---

## 12. RANH GIỚI (what this campaign cannot claim)

- Nothing here authorises a config, capital, a paper track or a live change. **michu has no VN
  venue.**
- It cannot claim a *factor*: one sector, one country, one credit cycle, 4-13 names.
- It cannot claim the TRAIN half refutes the effect — only that TRAIN could not see it.
- It cannot claim the TEST half is evidence at face value: I knew its answer before freezing.
- It cannot claim capacity beyond the ADV arm (free-float weights and real ETF AUM remain
  BLOCKED-DATA in this lane).
- It cannot certify a fill: the 7i bracket is a pool-median approximation on close fills.
- It cannot re-open "composite BCTC as a book", closed 0/N twice, nor "VN stock-picking book",
  now 0-for-8.
