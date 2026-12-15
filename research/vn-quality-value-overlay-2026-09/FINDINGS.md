# FINDINGS — `vn-quality-value-overlay-2026-09`

**Can a composite of the three BAR-A Vietnamese fundamental signals, wrapped in the #014
SMA200 index overlay, become a book a retail spot account can actually hold?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. PREREG frozen BEFORE any signal→return*
*number of this campaign existed: `PREREG.md`, sha256*
*`871bb852f0ec65fc92a761862e48d6df43fa87edf19181524bec99c92162b2da`. TEST = a single*
*execution → `out_run.txt` + `results.csv` + `current_state.csv` + `verdict.json`. Protocol*
*log: `DISCLOSURES.md`. **No post-TEST look was added** (the whole battery is inside the one*
*run; there is no `g2_extra.py` in this campaign). Stage: **Tier-1 / STAGE 1**. michu has no*
*VN venue; this authorises no config, no capital, no live change.*

---

## 0. HEADLINE

# ❌ VERDICT: **KILL** — kill-type **4** (redundant-with-franchise) **+ 3** (killed-by-tail)

**The overlay does not rescue the composite, and the composite does not beat the index for a
reason you can hold on to.**

Frozen bar, scored mechanically on **L2 = composite × SMA200(VNINDEX) daily**, net 35bps,
against **BM1 = buy-and-hold VN-Index + 1.5%/yr dividend**:

| | criterion | value | |
|---|---|---|---|
| **P1** | TEST CAGR ≥ BM1 + 2.0pp | **+15.01%** vs 11.13% | ✓ |
| **P2** | TRAIN CAGR ≥ BM1 − 1.0pp | **+10.18%** vs 14.30% | **✗** |
| **P3** | maxDD ≤ BM1 in BOTH halves | TRAIN −34.8 vs −26.3 · TEST −42.2 vs −39.6 | **✗ ✗** |
| **P4** | TEST excess > 0 ex-2020&21 | **−9.97%**/yr | **✗** |
| **P5** | still > BM1 at 70bps | +13.40% vs 11.13% | ✓ |
| **P6** | crash-strip ≥ matched null-strip | −10.04% vs null −19.36% (sd 2.98), **z +3.12** | ✓ |
| **P7** | DSR > 0.95 at n=12 | **0.387** (n=4: 0.498 · n=21: 0.343) | **✗** |
| **P8** | not a low-vol tilt | vol126-residual keeps **95%** | ✓ |
| — | overlay contributes (maxDD better than L1 both halves) | TRAIN −34.8 vs −34.6 | **✗** |

**Three sentences of substance:**

1. **The overlay is a strictly worse deal on this book than on the index it reads.** It costs
   the composite **4.30pp/yr** of TEST return (6.83pp in TRAIN) to save 20.0pp of drawdown;
   on the index itself it costs **0.66pp/yr** to save 23.2pp. Interaction **−3.65%/yr**.
2. **The composite's drawdowns are the wrong shape for a 200-day filter.** Its TRAIN maxDD
   (−34.6%) is a **7-week** mid-cap crash in Apr–May 2014 in which the index fell 15.3% and
   the filter saved **nothing** (−34.8%). The overlay only paid in the two slow grinds
   (2018-2020: −39.3% → −29.0%; 2022: **−60.7% → −32.6%**).
3. **Outside 2020-21 the composite does not beat the index at all**: TEST excess vs BM1 falls
   from **+9.46%** → +1.22% (ex-2021) → **−5.70%**/yr (ex-2020&21). The parent campaign's E1
   warning survives compositing intact.

**What the campaign does NOT kill:** the composite's edge **over its own pool** is real,
clean and reproduces the quarantined parent E7 almost exactly. Against a random 20-name draw
from the same 100-name liquid universe it is +12.7%/yr on TEST, survives a crash-strip at
z +3.12, is 95% intact after volatility-residualisation, and clears DSR **0.985** against the
pool-with-the-same-overlay. **The Vietnamese index is simply a much harder benchmark than the
Vietnamese cross-section** — which is the zero-line lesson `vn-graveyard-transfer` already
wrote down, now measured in money.

---

## 1. THE MONEY TABLE (rule 7h — 100 triệu VND, net of every friction)

Window **2012-07-03 → 2026-08-28** (see §7-1: the composite cannot start in 2009 because B4
accruals need cash-flow statements VCI does not carry for VN mid-caps before 2012).
TRAIN 7.3 yr · TEST 6.9 yr. Every row is measured on the **same** window.

| TRAIN 2012-07 → 2019-10 | CAGR | vol | Sharpe | maxDD | 100tr → |
|---|---|---|---|---|---|
| **L1 composite** (no overlay) | **+17.01%** | 22.3% | 0.82 | −34.6% | **311tr** |
| L2 composite × overlay (daily) | +10.18% | 18.7% | 0.61 | −34.8% | 202tr |
| L3 composite × overlay (month-end) | +12.12% | 18.7% | 0.71 | −34.6% | 229tr |
| L4 index × overlay (franchise) | +7.05% | 13.4% | 0.58 | **−31.1%** | 164tr |
| **BM1 VN-Index + 1.5% div** | **+14.30%** | 16.2% | **0.91** | **−26.3%** | 263tr |
| Z1 pool EW (zero-line) | +1.87% | 21.3% | 0.19 | −35.9% | 114tr |
| Z2 pool EW × overlay | −0.63% | 17.6% | 0.05 | −41.7% | 96tr |

| TEST 2019-10 → 2026-08 | CAGR | vol | Sharpe | maxDD | 100tr → |
|---|---|---|---|---|---|
| **L1 composite** (no overlay) | **+19.31%** | 29.4% | 0.75 | **−62.2%** | **332tr** |
| **L2 composite × overlay (daily)** | +15.01% | 20.8% | 0.78 | −42.2% | 259tr |
| L3 composite × overlay (month-end) | +15.30% | 22.0% | 0.76 | **−38.0%** | 263tr |
| L4 index × overlay (franchise) | +10.47% | 14.5% | 0.76 | **−16.5%** | 197tr |
| BM1 VN-Index + 1.5% div | +11.13% | 20.2% | 0.62 | −39.6% | 205tr |
| **BM2 E1VFVN30 actual ETF** | **+13.26%** | 22.0% | 0.68 | −42.3% | 233tr |
| Z1 pool EW (zero-line) | +6.61% | 26.1% | 0.38 | −64.3% | 155tr |
| Z2 pool EW × overlay | +6.47% | 18.5% | 0.43 | −37.8% | 153tr |

| FULL 2012-07 → 2026-08 | CAGR | Sharpe | maxDD | 100tr → |
|---|---|---|---|---|
| L1 composite | **+18.12%** | 0.77 | −62.2% | **1,034tr** |
| L2 composite × overlay | +12.50% | 0.70 | −42.2% | 522tr |
| L3 composite × overlay month-end | +13.65% | 0.73 | −38.0% | 602tr |
| BM1 VN-Index + 1.5% div | +12.75% | 0.75 | −43.6% | 539tr |
| Z1 pool EW | +4.14% | 0.29 | −64.3% | 177tr |

> ⚠️ **The BM2 rows in the TRAIN and FULL blocks of `out_run.txt` span a different window**
> (the ETF's VCI history starts 2016-01), so their `vs BM1` column is meaningless. **Only the
> TEST row is comparable** — and it matters: against the **actual buyable ETF** the primary
> book's TEST edge is only **+1.75pp**, i.e. **P1 would have FAILED had BM2 been the frozen
> benchmark instead of BM1.** The verdict does not turn on this (P2/P3/P4/P7 fail either way),
> but the honest reading is that the P1 ✓ is benchmark-fragile.

## 2. Q3 — ATTRIBUTION: WHICH LEG CARRIES THE MONEY

TEST window, CAGR / maxDD:

| | no overlay | with overlay (daily) | what the overlay did |
|---|---|---|---|
| **composite** | +19.31% / −62.2% | +15.01% / −42.2% | **−4.30pp/yr for +20.0pp of DD** |
| **index** | +11.13% / −39.6% | +10.47% / −16.5% | **−0.66pp/yr for +23.2pp of DD** |
| interaction | | | **−3.65%/yr** |

**The answer to Q3 is: the composite carries the money, the overlay carries drawdown — but
the overlay carries drawdown *better and cheaper on the index than on the composite*.** A
retail account that wants the #014 drawdown benefit gets a far better version of it by
running the overlay on an index ETF (L4: −16.5% TEST maxDD for −0.66pp/yr) than by running
it on this stock book (L2: −42.2% for −4.30pp/yr). That is what kill-type 4 means here.

**Why the combination is inefficient — measured, not asserted (battery B4).** The composite's
excess over its own pool is essentially the *same* whether the market filter says LONG or
FLAT:

| | TRAIN | TEST |
|---|---|---|
| composite − pool while overlay says **LONG** | +14.94%/yr (n=1,284) | +12.41%/yr (n=1,126) |
| composite − pool while overlay says **FLAT** | +12.05%/yr (n=537) | +11.70%/yr (n=589) |

The factor keeps paying in the states the filter calls bad. So going to cash does not only
discard market beta (which is the point); **it discards the factor's own carry as well** —
the filter sits in cash for roughly a third of the sample (time-in-market 68.2%; 589 of the
1,715 TEST sessions). On the index book there is no factor carry to discard, which is
exactly why the overlay is nearly free there and expensive here.

## 3. WHY THE DRAWDOWN CLAIM FAILS — the episode table (B5)

Drawdown episodes defined on **BM1** (peak → −15% → recovery); the number under each book is
that book's own worst drawdown inside the same window.

| peak → trough → recovered | len | BM1 | L1 composite | **L2 with overlay** | L4 index+overlay |
|---|---|---|---|---|---|
| 2014-03-24 → 05-13 → 08-05 | 1.6mo | −15.3% | **−34.6%** | **−34.8%** | −15.5% |
| 2014-09-03 → 12-17 → 2015-07-13 | 3.5mo | −18.8% | −18.3% | −19.1% | −15.1% |
| 2015-07-14 → 2016-01-21 → 06-09 | 6.3mo | −17.6% | −20.7% | −15.6% | −16.8% |
| 2018-04-09 → 2020-03-24 → 2021-01-07 | 23.5mo | −43.6% | −39.3% | **−29.0%** | −32.8% |
| 2022-04-04 → 11-15 → 2025-07-11 | 7.4mo | −39.6% | **−60.7%** | **−32.6%** | −15.5% |
| 2026-01-13 → 03-23 → 05-07 | 2.3mo | −16.2% | −15.9% | −19.0% | −16.5% |

**The rule works exactly where `vn-etf-overlay` said it would and fails exactly where it said
it would.** Slow grinds (2018-2020, 2022): the overlay saved 10.3pp and **28.1pp**. Fast
drops (2014 spring — the HD-981 rig crisis; 2026): it saved **nothing**, and in 2026 it made
the drawdown 2.8pp **worse**. The composite's own worst episode is a fast one, which is why
P3 fails in TRAIN, and its 2022 peak-to-trough started months before BM1's did, which is why
L2's TEST maxDD (−42.2%) is deeper than the −32.6% it showed inside BM1's own 2022 window.

**A franchise-relevant by-product, and it is disconfirming: #014 on the VN-Index itself fails
T1 over 2012-2019** — L4 maxDD **−31.1%** vs buy-and-hold **−26.3%**, while costing 7.25pp/yr.
It passes overwhelmingly over 2019-2026 (−16.5% vs −39.6%). This is the *second* independent
VN window in which the overlay's drawdown claim fails on a chop regime (`vn-etf-overlay` §5
found the same on the 13.6-yr VN30 index over 2012-2016). **On Vietnam, #014's T1 is
window-conditional with n ≈ 2 slow bears; it should not be quoted as an unconditional claim.**

## 4. Q1 — DOES THE COMPOSITE BEAT THE INDEX? Yes on the tape, no on the mechanism

**L1 beats BM1 in both halves in money** (TRAIN +2.71pp, TEST +8.19pp) — the first VN
fundamental object in the lab to do that, and a genuine improvement over the parent's
single-factor books (B3 alone lost to the index in TRAIN). But:

**B3 year-strip — the whole advantage is two years.**

| | full TEST | ex-2021 | **ex-2020 & 21** |
|---|---|---|---|
| L1 composite excess vs BM1 | +9.46% | +1.22% | **−5.70%** |
| L2 (with overlay) | +3.60% | −5.64% | **−9.97%** |
| L4 index+overlay | −1.59% | −1.86% | −2.56% |

**Per-calendar-year vs BM1** (L1 wins 8/15 years, L2 6/15). The two facts a person must see:
2021 **+138.3%** (BM1 +37.8%) and 2025 **−0.2%** while the index did **+43.0%** — the
composite sat out the single best index year of the sample, and is **−10.4% YTD 2026** against
BM1 +3.7%.

**Capacity (S6) — the edge lives in the less liquid half of the top-100.** Raising the
liquidity screen from ADV ≥ 1 tỷ to ≥ 5 tỷ VND/day destroys TRAIN completely: **−0.04%/yr**
vs BM1 +14.30% (TEST survives at +17.58%). Same shape as `vn-graveyard-transfer` L5's
capacity collapse. A book that only works in the thinner names is a small-account book, and
it is fragile.

**Concentration (B7).** The most-held names on TEST are **PVT (27 of 28 TEST rebalances)**, DPM
(20), HAH (19), HSG (19), DCM (15). Dropping the five most-held names from the pool entirely
cuts the TEST edge vs BM1 from +8.19pp to **+3.62pp** and turns TRAIN **negative** (−1.72pp).
Under ARCHITECTURE G2-d that is a red flag, not a footnote.

## 5. WHAT SURVIVES — the composite as a SIGNAL (unchanged status, two new facts)

Against its own zero-line the object is strong and clean:

| test | result |
|---|---|
| TEST excess vs EW(pool) | **+12.70%/yr** (mean-daily +12.17%) |
| null (50-seed random 15-name draw from the same pool) | TEST −4.51% ± 3.41 vs BM1 |
| crash-strip vs **matched** null-strip (rule 7g) | −10.04% vs **−19.36%** ± 2.98 → **z +3.12** |
| vol126 residualisation (P8) | keeps **95%**; low-vol overlap 18.7% vs high-vol 15.5%; rank-corr(QV, vol126) **−0.065** |
| DSR vs the pool-with-the-same-overlay (context) | **0.985** at n=12 |
| DSR vs the INDEX (the frozen bar) | **0.387** at n=12 |
| book shape | 27 TRAIN + 28 TEST rebalances; **min 8 / median 15 / max 18 names**; turnover 3.47×/yr (a name replaced every ~3.5 months); 1 forced liquidation |
| E7 reproduction (PREREG §0b-1) | parent reported +12.65% vs pool / Sharpe 0.75 / −62.2% / 15 names / 3.4×; **this run: +12.70% / 0.75 / −62.2% / 15 names / 3.5×** ✓ |

**The two numbers that tell the whole story are the last two.** The composite beats a random
draw from its own universe by a margin that is statistically solid; it does not beat the
Vietnamese index by a margin that is. The gap between them is the mega-cap tilt of VN-Index —
the EW pool itself loses **4.52pp/yr to the index on TEST and 12.44pp/yr on TRAIN**.

## 6. SENSITIVITY GRID — reported in full, selected from never (PREREG §10)

TEST CAGR (vs BM1) / maxDD, and TRAIN the same:

| cell | TRAIN | TEST | DD ≤ BM1 both halves |
|---|---|---|---|
| **L2 PRIMARY** comp × SMA200 daily | +10.18% (−4.12) / −34.8% | +15.01% (+3.88) / −42.2% | ✗ |
| L3 comp × SMA200 **month-end** | +12.12% (−2.18) / −34.6% | +15.30% (+4.17) / **−38.0%** | ✗ (TEST ✓) |
| S1 z-score composite, no overlay | +19.16% (+4.85) / −29.8% | **+20.89%** (+9.76) / −61.3% | ✗ |
| S1 z-score × overlay | +10.83% (−3.47) / −34.9% | +17.21% (+6.08) / **−35.5%** | ✗ (TEST ✓) |
| S2 top-20 fixed, no overlay | +15.06% (+0.75) / −33.4% | +15.91% (+4.78) / −63.5% | ✗ |
| S2 top-20 × overlay | +7.50% (−6.81) / −33.6% | +12.59% (+1.46) / −38.5% | ✗ (TEST ✓) |
| S3 financials kept (B/M-scored), no overlay | +11.53% (−2.77) / −34.5% | **+27.45%** (+16.32) / −57.7% | ✗ |
| S3 financials kept × overlay | +6.26% (−8.05) / −34.7% | +20.79% (+9.66) / **−27.4%** | ✗ (TEST ✓) |
| S4 comp × SMA150 | +10.61% (−3.70) / −29.8% | +17.61% (+6.48) / −39.8% | ✗ |
| S4 comp × SMA250 | +9.36% (−4.95) / −34.8% | +14.01% (+2.88) / −36.6% | ✗ (TEST ✓) |
| S5 comp × SMA200(**VN30**) *(2012-11→)* | — | +17.94% (+6.81) / −39.8% | — |
| S6 ADV ≥ 5 tỷ, no overlay | **−0.04%** (−14.34) / −41.3% | +17.58% (+6.46) / −62.2% | ✗ |
| S6 ADV ≥ 5 tỷ × overlay | −4.03% (−18.33) / −41.8% | +14.45% (+3.32) / −42.2% | ✗ |
| S7 cost 25 / 35 / 50 / 70 bps (× overlay) | — | +15.48 / +15.01 / +14.32 / **+13.40** | monotone ✓ |
| S8 delay +1 session, no overlay | +16.87% (+2.56) / −34.5% | +18.84% (+7.72) / −62.8% | ✗ |
| S8 delay +1 × overlay(+1) | +8.71% (−5.59) / −34.5% | +13.24% (+2.11) / −44.0% | ✗ |

**Reading:** (i) **not a cost story** — the primary survives 70bps (P5 ✓) and delay+1; (ii)
**not a parameter artifact** — every overlay length and every weighting shows the same sign
pattern; (iii) **P3 fails in TRAIN in all 15 cells** — no variant makes the composite's
drawdown index-like in 2012-2019; (iv) the two cells that look best on TEST (S3 with banks
+16.32pp, S1 z-score +9.76pp) are *worse* than the primary in TRAIN, which is what a
sensitivity grid is for.

**A note on L3 (month-end).** It is better than the daily primary on almost every axis —
higher TEST return, shallower TEST drawdown (−38.0%, the only cell that beats BM1's −39.6%),
**26 switches instead of 85** and **0.32%/yr of cost instead of 1.06%**. `monthend-overlay`
adjudicated month-end **NOT-ADOPTED** globally because it fails in crypto; this run is another
data point for its own §2 finding that *month-end helps in equity indices*. It changes no
verdict here — L3 fails P2 and P3-TRAIN as well.

## 7. BATTERY, QA AND HONESTY ITEMS

1. **Window.** The composite's first usable rebalance is **2012-06-29**, not 2009: B4
   accruals need four quarters of cash-flow statements plus a year-ago balance sheet, and
   VCI's VN cash-flow coverage before 2012 is ~2-16 names per quarter. 11 of 66 rebalances
   (17%) are skipped for |P_d| < 40 — under the 25% that would have forced
   INCONCLUSIVE-POWER. **The parent's "ten years of losing to the index" is therefore tested
   over seven, and those seven (2012-2019) were a VN bull (BM1 +14.30%/yr).**
2. **Simulator QA (inside the same run).** oracle(+21d) reaches P&L and decays monotonically
   with lag: **+94.2% → +87.7% → +71.8%**. The overlay's same-close cheat fill beats the
   honest fill (**+18.58% vs +15.01%**) ⇒ no look-ahead. Cost is monotone across the bracket.
   The overlay was additionally unit-checked on synthetic data (`held == state.shift(2)`).
3. **Multiplicity (rule 7j).** 12 declared independent looks; DSR reported at n = 4 / 12 / 21,
   where 21 adds the parent campaign's 8 primary looks + E7 that produced the composite.
   **All three fail.** SR_hat of the primary's daily excess vs BM1 is **+0.0116** against an
   expected-max-from-luck of +0.0185 at n=12: the index-beating edge is inside the
   multiplicity noise even before the lineage is charged.
4. **Zero-line (rule 7g).** All excesses are read against a 50-seed random draw from the same
   pool, and stripped books against stripped nulls. The random draw loses **−4.51%/yr** to
   BM1 (plain) and **−5.67%** (with the same overlay); the stripped nulls are −12.37% and
   −19.36%. Reading "excess > 0" against zero would have flipped several conclusions.
5. **No post-hoc look was added.** Everything in this document comes from the single frozen
   run. §0b of the PREREG (the composite = parent's quarantined E7) was written before it.
6. **Restatement survivorship** is inherited and undismissable on free VN data: stored
   fundamentals are the latest restated version.
7. **Last bar is 2026-08-28.** Sessions 08-31 and 09-01 are absent from VCI and I cannot tell
   from the data whether that is the 2/9 holiday block or vendor lag.

## 8. REGISTRY / GRAVEYARD LINES (PM to adjudicate)

- **NEW GRAVEYARD ENTRY — `vn-quality-value-overlay` (composite × #014 on VN stocks):
  KILL, kill-type 4 + 3.** The index overlay delivers its drawdown benefit *worse and dearer*
  on a high-beta mid-cap stock book (−4.30pp/yr for +20.0pp) than on the index itself
  (−0.66pp/yr for +23.2pp), because the factor keeps paying while the filter sits in cash;
  and the book's worst drawdowns are fast mid-cap crashes a 200-day average cannot turn
  inside. **Resurrection trigger:** a drawdown control computed on the *book* (book-level
  trailing stop / volatility target / beta cap), not on the index — that is a different
  mechanism and needs its own PREREG.
- **APPEND TO `trend-overlay #014`:** on **VNINDEX 2012-2019 the overlay FAILS T1**
  (maxDD −31.1% vs hold −26.3%) while costing 7.25pp/yr, and passes decisively 2019-2026
  (−16.5% vs −39.6%). Second independent VN window where T1 fails on chop. **The VN DD claim
  is window-conditional, n ≈ 2 slow bears.**
- **APPEND TO the `vn-flow-fundamental` B2/B3/B4 line (status unchanged,
  TRANSFERS-AS-SIGNAL / PARKED-PROMISING):** the EW-rank composite (i) reproduces E7 exactly,
  (ii) **does** beat VN-Index in money in both halves of 2012-2026 (+2.71 / +8.19pp) — the
  parent's "loses to the index" objection does **not** survive compositing on this window —
  but (iii) **ex-2020&21 the excess vs the index is −5.70%/yr**, (iv) DSR vs the index is
  0.387 at n=12 while DSR vs its own pool is 0.985, (v) **capacity-limited**: at ADV ≥ 5 tỷ
  the TRAIN excess is −14.34pp, (vi) **concentration-dependent**: dropping the 5 most-held
  names halves the TEST edge and turns TRAIN negative.
- **DATA fact:** VN cash-flow statements on VCI do not support an accruals factor before
  **2012Q2** on the liquid top-100 (2-16 usable names/quarter in 2009-2011). Any VN campaign
  needing CFO must declare a 2012 start.
- **AGENDA candidate (needs its own PREREG):** book-level drawdown control for VN factor
  books — trailing-stop / vol-target / beta-cap on the book, benchmarked against this
  campaign's L2 as the incumbent to beat.

---

## 9. CHO CHỦ TÀI KHOẢN (tiếng Việt — nghiên cứu, **KHÔNG phải khuyến nghị mua bán**)

**Câu hỏi đặt ra:** lấy ba tiêu chí báo cáo tài chính đã qua vòng kiểm tra trước (cổ phiếu
**rẻ** theo sổ sách, **sinh lời gộp cao** trên tài sản, **lợi nhuận có tiền mặt đi kèm**),
gộp lại thành một rổ ~15 mã, rồi thêm luật SMA200 trên VN-Index để "cắt sụt" — có thành một
cuốn sổ mua được, thắng việc chỉ mua ETF chỉ số không?

**Trả lời: KHÔNG. Nhưng lý do thất bại có ích, và có một phần sự thật đáng giữ.**

### 9.1 Ba con số phải nhìn trước

1. **Rổ cổ phiếu (chưa có luật SMA200) thắng chỉ số cả hai nửa thời gian:** 2012-2019
   **+17,0%/năm** so với chỉ số **+14,3%**; 2019-2026 **+19,3%** so với **+11,1%**. 100 triệu
   thành **1.034 triệu** trong 14 năm, so với **539 triệu** nếu chỉ ôm chỉ số.
2. **Nhưng toàn bộ phần thắng đó nằm ở hai năm 2020-2021.** Bỏ hai năm ấy ra, rổ **thua chỉ
   số −5,7%/năm**. Năm 2021 rổ +138%; năm 2025 rổ **−0,2% trong khi chỉ số +43%**; 2026 tới
   nay rổ −10,4% còn chỉ số +3,7%.
3. **Sụt tối đa −62%** (chỉ số −40%). Thêm luật SMA200 chỉ kéo được xuống **−42%** — vẫn sâu
   hơn chỉ số — và **lấy mất 4,3%/năm lợi nhuận**.

### 9.2 Vì sao thêm SMA200 không cứu được (đây là phần đáng học)

- **Luật SMA200 chạy trên CHỈ SỐ thì rẻ; chạy trên rổ cổ phiếu thì đắt.** Trên chỉ số: mất
  0,66%/năm, đổi lại sụt tối đa từ −40% xuống **−16,5%**. Trên rổ cổ phiếu: mất **4,3%/năm**,
  sụt chỉ từ −62% xuống −42%.
- **Lý do đo được:** rổ cổ phiếu vẫn thắng phần còn lại của thị trường **ngay cả trong lúc
  luật bảo đứng ngoài** (+11,7%/năm trong giai đoạn FLAT, so với +12,4% trong giai đoạn LONG).
  Đứng ngoài tiền mặt không chỉ tránh được cú sập — nó **vứt luôn cái lợi thế chọn cổ phiếu**
  trong khoảng 1/3 số phiên.
- **Và cú sập tệ nhất của rổ lại quá nhanh:** tháng 4-5/2014 (khủng hoảng giàn khoan HD-981)
  chỉ số giảm 15% trong 7 tuần, rổ midcap giảm **−34,6%**, và trung bình 200 phiên **không
  kịp quay đầu** (bản có luật: −34,8%, tức tệ hơn). Luật này chỉ cứu được **gấu chậm**: nó
  cứu 10 điểm % ở đợt 2018-2020 và **28 điểm %** ở đợt 2022 (−60,7% → −32,6%).

### 9.3 Ba cảnh báo thực tế nữa

- **Chỉ sống ở nhóm thanh khoản vừa.** Nếu chỉ chọn trong nhóm khớp lệnh ≥ 5 tỷ/phiên, giai
  đoạn 2012-2019 rổ về **0,0%/năm** (chỉ số +14,3%). Tức là biên lợi thế nằm ở nửa **kém**
  thanh khoản của top-100 — hợp với tài khoản nhỏ, không hợp với tiền lớn, và dễ vỡ.
- **Phụ thuộc vào vài cái tên.** PVT có mặt **27/28 kỳ** cơ cấu, rồi DPM, HAH, HSG, DCM. Bỏ
  5 mã hay-giữ-nhất ra khỏi rổ: phần thắng chỉ số 2019-2026 tụt từ +8,2 xuống **+3,6 điểm %**,
  và 2012-2019 **thành âm**.
- **Không có mã ngân hàng/chứng khoán/bảo hiểm trong rổ chính** (họ không công bố lợi nhuận
  gộp nên không chấm được hai trong ba tiêu chí). Bản có ngân hàng — chấm ngân hàng chỉ bằng
  P/B — cho TEST cao hơn hẳn (+27,5%/năm) **nhưng TRAIN kém hơn**, nên nó là ô kiểm-độ-nhạy,
  không phải kết luận.

### 9.4 Thế thì dùng được gì?

**Điều đã được chứng minh vững nhất trong campaign này:** ba tiêu chí BCTC ấy **thật sự tách
được cổ phiếu tốt khỏi cổ phiếu xấu trong cùng một rổ**. So với việc bốc ngẫu nhiên 15 mã từ
đúng 100 mã thanh khoản đó, rổ composite hơn **+12,7%/năm** giai đoạn 2019-2026, và con số ấy
qua mọi bài kiểm tra chống-ngẫu-nhiên (bỏ 20 ngày lãi nhất vẫn hơn nhóm chứng z +3,12; không
phải "cổ phiếu ít biến động đội lốt": giữ 95% hiệu ứng sau khi trung hoà biến động).

**Cái không chứng minh được:** rằng nó thắng **VN-Index** — vì VN-Index được kéo bởi nhóm vốn
hoá lớn, mà **chính rổ 100 mã thanh khoản đều tay đã thua chỉ số 4,5-12,4%/năm** rồi.

**Cách dùng hợp lý, nói thẳng:**
1. **Nếu mục tiêu là "ít đau"** → dùng luật SMA200 **trên ETF chỉ số** (E1VFVN30/FUEVFVND),
   đúng như `vn-etf-overlay` đã kết luận. Đó là bản rẻ nhất của cùng một cơ chế.
2. **Nếu đang chọn cổ phiếu riêng lẻ** → ba tiêu chí này là **bộ lọc chất lượng tốt** để so
   giữa các mã trong cùng rổ; **không** phải hệ thống để dồn toàn bộ tài khoản, vì nó từng
   −62% và từng bỏ lỡ nguyên năm chỉ số +43%.
3. **Đừng ghép hai thứ trên với nhau** — đó chính là thứ campaign này vừa đo và vừa giết.

### 9.5 Trạng thái tại phiên cuối cùng có dữ liệu (**2026-08-28** — phải tự kiểm lại bảng giá)

- **VN-Index 1.832,12 · SMA200 1.781,83 · cao hơn +2,82% → trạng thái LONG**, mới lật LONG
  từ **2026-08-26** (2 phiên). Đây là vùng răng cưa, không phải đầu sóng.
- **Rổ đang giữ theo kỳ cơ cấu 30/06/2026 (14 mã):** DBC HAH HDG HSG IDC NKG OIL PC1 PLX PNJ
  PVD PVT VGC VSC.
- **Nếu chấm điểm lại tại phiên 28/08/2026** (rổ 66 mã đủ dữ liệu), 20 mã điểm cao nhất là:
  **PVT HSG TCM VSC DBC HDG HAH NKG IDC OIL PLX PVD PC1 HHV VGI REE DIG HPG ACV SAB**
  (chi tiết điểm + ba chỉ tiêu từng mã: `current_state.csv`).
- **Đây là sản phẩm phụ mang tính tham khảo, không phải khuyến nghị mua.** Campaign này kết
  luận **KILL** cho chính cuốn sổ đó.
