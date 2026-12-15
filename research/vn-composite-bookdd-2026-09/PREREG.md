# PREREG — `vn-composite-bookdd-2026-09`

**Does a drawdown control computed on the BOOK ITSELF — a trailing stop, a volatility
target, or a moving average read on the book's own NAV — turn the Vietnamese BCTC quality-
value composite into something a retail spot account can hold, without throwing away the
selection edge?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. Stage: **Tier-1 / STAGE 1**.*
*This document is FROZEN (sha256 in `PREREG.sha256`) BEFORE any signal→return number of this*
*campaign exists. Everything below is a commitment: any deviation is a DISCLOSURE, not an edit.*
*michu has **no VN venue**. Nothing here authorises a config, capital, a paper track or a live*
*change. It is information for the owner's personal manual brokerage account only.*

---

## 0. PROVENANCE, AND THE THREE THINGS THAT MAKE THIS CAMPAIGN AWKWARD

### 0a. Where the ingredients come from

| Ingredient | Source campaign | Status there |
|---|---|---|
| The composite `QV` = EW-rank of (gpoa, bm, −accrual) on the NONFIN PIT top-100 pool, quarterly, top-quintile, T+2, price-limit locks, 35bps bracket, 50-seed null, crash-strip-vs-null-strip, TRAIN/TEST split, common window from 2012-06-29 | **`vn-quality-value-overlay-2026-09`** (`qvo_lib.py`, `harness.py`) — the direct parent | book **KILL** (type 4+3); the composite itself **PARKED** (beats its own pool +12.7%/yr TEST, z +3.12, DSR 0.985 vs pool; does NOT beat VN-Index for a reason one can hold: P2 TRAIN fail, P3 DD fail both halves, ex-2020&21 −5.70%/yr, DSR vs index 0.387) |
| `gpoa`, `bm`, `accrual` formulas + the PIT publication rule | `vn-flow-fundamental-2026-09` (`vnff_data.py`, `vnff_signals.py`) — the grand-parent | TRANSFERS-AS-SIGNAL / PARKED-PROMISING |
| top-100 PIT universe, `vn_sim` simulator, `Frictions`, T+2/T+3 hold array, split | `opus5-sweep-2026-08/vn-factors` | incumbent |
| VN panel builder (1,7xx names, per-exchange limit bands, FILLED sessions), null machinery, zero-line rule | `vn-graveyard-transfer-2026-09` (`vn_store.py`, `gy_factors.py`) | incumbent |
| SMA200 long/flat overlay machinery (`sma_state`, `monthend_state`, `apply_overlay`) | parent `qvo_lib.py` / franchise `#014` | #014 VALIDATED on crypto; **on VN the DD claim is window-conditional (T1 fails on VNINDEX 2012-19 and on VN30 2012-16)** |
| "month-end cadence is not a general improvement" | `monthend-overlay-2026-09` | **NOT-ADOPTED** (failed C-d; C-e inconclusive) |

**This campaign is the parent's own written resurrection trigger**, verbatim from its
FINDINGS §8: *"a drawdown control computed on the BOOK (book-level trailing stop /
volatility target / beta cap), not on the index — that is a different mechanism and needs
its own PREREG."* Nothing else in the parent was left open.

### 0b. THE AWKWARD PART — declared here, at the top, before any number

**(i) Arm B and Arm C are REPRODUCTIONS, not evidence.** The parent's frozen sensitivity
grid already published, and I have already read:

| cell | TRAIN CAGR | TEST CAGR | TEST maxDD |
|---|---|---|---|
| S3 financials kept, B/M-scored, no overlay (= my **Arm B**) | **+11.53%** | **+27.45%** | −57.7% |
| S3 financials kept × index SMA200 daily overlay | +6.26% | +20.79% | −27.4% |
| L3 composite × index SMA200 **month-end** (= my **Arm C**) | **+12.12%** | **+15.30%** | **−38.0%** |

Those numbers are known to me. Re-running them is a **reproduction check**, not an
out-of-sample result. What is new — and what actually decides those two arms — is the full
anti-artifact battery they never got (§11). **A result carried only by Arm B or Arm C is
capped at PARKED** (§9, verdict rule).

**(ii) The composite `L1` itself is inherited.** It is, up to a constant, the parent's `E7`,
which was itself a post-hoc look inside the grand-parent. Its numbers (TRAIN +17.01%, TEST
+19.31%, maxDD −34.6% / −62.2%, 100tr→1,034tr over 2012-2026, 15 names, turnover 3.47×/yr)
are known to me. `L1` appears here only as **the object being controlled and the base of the
attribution** — never as evidence of predictability.

**(iii) Arm A's PARAMETERS are chosen knowing where the book's drawdowns are.** This is the
one real contamination in the fresh arm and I will not hide it. From the parent I know:
the book's TRAIN maxDD is a **7-week** −34.6% mid-cap crash (Apr-May 2014, HD-981 rig
crisis) in which the index fell only 15.3%; its TEST maxDD is −62.2% (2022); the index
overlay saved 10.3pp in 2018-2020 and 28.1pp inside 2022, and **nothing** in 2014 and 2026.
Choosing a **−15%** trailing stop is therefore informed: it is a round number deliberately
set (a) wider than the book's ordinary quarterly noise and (b) well inside the −34.6% and
−62.2% episodes I know exist. **Mitigation, frozen:** the full ladder −10 / −15 / −20 / −25%
is reported in full and never selected from, and the same discipline applies to the
volatility target (15/20/25%) and the NAV moving average (SMA100/150/200).

### 0c. WHAT A DRAWDOWN CONTROL CAN AND CANNOT BE CREDITED FOR — arithmetic, frozen before the run

A long/flat (or long/partial-cash) control **removes exposure**. It cannot create return and
it cannot change which stocks the composite picks. So, using the parent's published numbers
as the base:

1. **P2 (TRAIN money) is reachable.** `L1` TRAIN CAGR is **+17.01%** vs BM1 **+14.30%**; the
   bar is BM1 − 1.0pp = **13.30%**. A control passes P2 iff its TRAIN cost is **≤ 3.71pp/yr**.
   (The index overlay cost 6.83pp — that is exactly why the parent failed P2.)
2. **P1 (TEST money) is reachable.** `L1` TEST is +19.31% vs a bar of 11.13% + 2.0 = 13.13%
   ⇒ the control may cost up to **6.18pp/yr** on TEST.
3. **P3 (drawdown) is the actual question.** The control must cut TRAIN maxDD from −34.6% to
   **≤ −26.3%** (≥ 8.3pp) *and* TEST maxDD from −62.2% to **≤ −39.6%** (≥ 22.6pp).
4. **P4 (ex-2020&21) is only partially reachable, and I say in advance which part.** `L1`'s
   ex-2020&21 TEST excess is −5.70%/yr. A cash control moves it **only** by (0 − r_BM1) on
   the days it is flat. It can gain a lot if its flat days sit inside the 2022 index
   collapse; it can gain **essentially nothing** from 2025, when the book returned −0.2%
   while the index returned +43.0% — being in cash that year improves the excess by 0.2pp
   and no more. **No control fixes a year in which the index runs and the book does not.**
5. **Nothing here fixes the composite's mega-cap-tilt problem** (the EW top-100 pool itself
   loses 4.5pp/yr to VN-Index on TEST and 12.4pp/yr on TRAIN), its **capacity** collapse at
   ADV ≥ 5 tỷ, or its **concentration** (PVT in 27 of 28 TEST rebalances). Those are
   properties of the selection, re-measured here for the new pools but not repairable by a
   risk overlay. A control that passes the bar while those remain true is still not a book
   the lab would promote past PARKED without the selection being fixed.

**Consequence, frozen:** the realistic ceiling of this campaign is PARKED unless P4 flips,
and P4 can only flip through the 2022 mechanism. I am stating that before I look.

### 0d. GRAVEYARD-CHECK (mandatory, `ARCHITECTURE.md` §A)

- **`vn-quality-value-overlay` — composite × index SMA200 = KILL 4+3.** *Different
  mechanism.* That control read the **index**; these read the **book**. The parent's own
  measurement of why it failed (the factor keeps paying +11.7%/yr over the pool *while the
  index filter sits in cash*, so cash discards alpha as well as beta) is precisely the
  argument for keying the control to the book instead.
- **`vn-etf-overlay` / franchise `#014` — SMA200 T1 fails on VNINDEX 2012-19 and VN30
  2012-16.** Read as a *prior*, not a result: a 200-day filter is weak on VN chop. Arm A3
  is the same functional form on a different series, so it inherits that prior; it is not
  exempt from it.
- **`wyckoff-vn-panel-2026-09` — KILL, and the sharpest warning in the lab for this
  campaign.** Its "+0.861R" was an **artifact of the T+2 lock**: the money came from being
  *forbidden to cut losses* (SL-DELAYED +0.54R vs SL-at-price −1.17R), and its stop of
  0.5×ATR ≈ 2.7% sat inside the 7% HOSE band so 77% of stops were swept. **Every arm here
  that sells on a stop is exposed to the same failure**, so the 7i LOW/OPEN/CLOSE fill
  bracket and an explicit "does the T+2 lock create the result?" probe are mandatory (§11).
  Note the difference that makes this worth running anyway: that campaign stopped
  **single stocks at 0.5×ATR**, this one stops a **15-name portfolio at −15% of NAV**, an
  order of magnitude wider than one session's band.
- **`vn-graveyard-transfer` zero-line fact:** an EW basket of ~20 VN names loses
  3.3-3.8%/yr to the EW top-100 pool by construction, and a random long-only book loses
  **−3.98%/yr** to *itself* under a crash-strip. Every excess is read against a matched
  null, never against 0 (rule 7g).
- **`vn-factors` F3 LOWVOL = KILL** on VN. Arm A2 (volatility target) is a *time-series*
  exposure rule on one book, not a cross-sectional low-vol tilt — but P8 re-tests the
  low-vol confound on the selection anyway.
- **`monthend-overlay` NOT-ADOPTED.** Arm C runs under that verdict as a declared
  reproduction with a prior of "no general improvement", and cannot be promoted by this
  campaign.

---

## 1. QUESTIONS (frozen)

**Q1 — Does any book-level drawdown control convert the composite into a holdable book?**
Scored mechanically on the frozen bar P1-P9 (§9), in money, net of 35bps, against
BM1 = buy-and-hold VN-Index + 1.5%/yr dividend.

**Q2 — Does the control save the drawdown the index overlay could not?** The parent's
specific failure was the 7-week Apr-May 2014 mid-cap crash (book −34.6%, index −15.3%,
overlay saved nothing). **P9** is exactly this claim: ≥ 10pp of TRAIN maxDD saved for
≤ 2pp/yr of full-sample return.

**Q3 — Does the book control ADD to the index overlay, or REPLACE it?** Cross cell X2 runs
both. If the two are redundant, the honest answer is "one mechanism, two clothes".

**Q4 — Does the enlarged pool (Arm B, financials kept and scored on B/M) survive the
battery it never got — and specifically, is its TEST lift just "long banks in 2020-21"?**

**Q5 — Is Arm C (month-end cadence of the index overlay) distinguishable from noise?**
Answered by the check-day shift band (session −3..+3 around month-end), not by its own point
estimate.

## 2. MECHANISM (Foundation-Analyst field — required before running)

**Why a book-level control could work where an index-level one did not.** The composite's
residual risk after selection is (a) **book-level beta** — 15 equal-weighted VN mid-caps
have beta > 1 to VN-Index — and (b) **mid-cap liquidity crashes** that are idiosyncratic to
the book and invisible to the index (2014: index −15.3%, book −34.6%). An index filter can
only see (a), and it sees it late. A control keyed to the book's **own path** reacts to both
by construction: whatever the cause, if the book is losing, exposure comes down; and it
re-enters on the **book's own** recovery rather than the index's, which is the specific
asymmetry the parent measured (the factor keeps paying +11.70%/yr over the pool while the
index filter says FLAT — a book-keyed rule is not in cash during those stretches unless the
*book* is falling).

**Why it may be nothing — three named ways, all pre-registered:**
1. **Whipsaw.** A stop on a mean-reverting mid-cap book sells low and re-buys high. The
   composite turns over 3.47×/yr already; adding a path-triggered exit adds trades at the
   worst possible prices. If A1's cost is > 3.71pp/yr in TRAIN, P2 fails and the mechanism
   is dead on arrival.
2. **The stop is a friction artifact.** T+2 blocks sells; a +1-session fill delay means the
   exit happens after the bounce. `wyckoff-vn-panel` showed a VN "edge" that was *entirely*
   the delay. The 7i bracket (§11-9) is the certification test: if the adverse leg
   (exit at the fill day's LOW, entry at its HIGH) removes the benefit, nothing is certified.
3. **Vol-targeting on a quarterly book is just more trades.** A2 rebalances exposure
   monthly on a book whose signal changes quarterly; the exposure path may be noise with a
   cost attached.

**And the structural limit, restated:** none of this addresses the reason the composite
loses to VN-Index outside 2020-21 (§0c-4/5). A control can make a book *holdable*; it cannot
make it *better than the index*.

## 3. DATA (inherited unchanged; no new data layer in this campaign)

- **Price panel**: `research/vn-graveyard-transfer-2026-09/vn_store.py` over
  `data_store/stock_vn` (read-only) — all venues (HSX/HNX/UPCOM/DELISTED), per-exchange
  price-limit bands, VCI zero-volume pre-listing pad dropped, SSI-omitted sessions
  reindexed as FILLED (close carried, volume 0, H=L=C). Master calendar = VNINDEX sessions.
- **Fundamentals**: `research/vn-flow-fundamental-2026-09/vnff_data.py` over
  `data_store/stock_vn_alt/financials`. PIT rule inherited verbatim: a fiscal period becomes
  usable on the first session **strictly after** its effective date = VCI `publish_date`
  when present (2018Q1+) else statutory lag (Q1/Q2/Q3 + 45 days, Q4 + 90 days).
  `created_date` never used. TTM = rolling 4 discrete quarters.
- **`model_type`** (DATA.md §2c) for Arm B's bank-leg attribution: 1/2/3 = non-financial,
  **101/102/103 = banks**, **89/90/91 = securities brokers**, **411/412/413 = insurers**.
  Read as-of with the *same* PIT searchsorted rule as every other fundamental field.
- **Index / ETF**: `data_store/stock_vn/{VNINDEX,VN30,E1VFVN30}` (×1000 to VND).
- **No foreign-flow data is loaded.** No new fetch, no write to `data_store/`, `configs/`,
  `hlbot/`. No network call.

### 3a. DATA GATE (identical to the parent's §3a; the TEST refuses to run below these)
| check | threshold |
|---|---|
| price-store symbol dirs | ≥ 1,400 |
| panel symbols / sessions | ≥ 1,500 / ≥ 5,500 |
| panel last session | == 2026-08-28 |
| financials dirs | ≥ 1,350 |
| FILLED share of stock-days | in [15%, 25%] |
| limit-UP / limit-DOWN share | both in [1%, 2%] |
| VNINDEX bars ≥ 5,000 and last == 2026-08-28 | yes |

## 4. UNIVERSE, POOL, SPLIT, WINDOW

**4a. Base universe (inherited, PIT).** At each rebalance date: eligible = 252 sessions of
history with ≥ 90% availability, median 60-session turnover ≥ 1e9 VND, close ≥ 1,000 VND;
take the **top 100 by median turnover**. Rebalance dates = last session of each calendar
quarter.

**4b. Pool `P_d` (PRIMARY, NONFIN).** Quarterly top-100 members that additionally have
(i) `model_type ∈ {1,2,3}` on their latest PIT statement and (ii) all three of `gpoa`, `bm`,
`accrual` finite. Screen order frozen: **top-100 first, then intersect**. A rebalance with
|P_d| < 40 is skipped.

**4c. Pool `P^ALL_d` (Arm B).** Quarterly top-100 members with **at least `bm` finite**,
financials included. A financial's composite score is `r_B3` alone (it has no
`gross_profit`/`net_sales`, so B2 and B4 are undefined) — this is what "kept, B/M-scored"
means, and it is implemented as `require_all=False` in the inherited `composite_frame`.

**4d. Cross-sectional statistics are computed on MEMBERS of the relevant pool only**
(checklist rule 1).

**4e. Split (asserted in code, aborts on drift).**
`vf.split_dates(calendar, first_monthly_rebalance)` ⇒
**TRAIN 2009-06-30 → 2019-10-17 · TEST 2019-10-17 → 2026-08-28.**

**4f. Common evaluation window (asserted in code).** = [first session on which the
always-invested composite book `L1` is invested, 2026-08-28]. The parent measured this as
**2012-07-03** (binding constraint: B4 accruals need four quarters of cash-flow statements
plus a year-ago balance sheet, and VCI's VN cash-flow coverage before 2012 is 2-16 names per
quarter). The harness asserts `W[0] == 2012-07-03` and aborts otherwise. Every book,
benchmark, null and control is measured on this same window.

**4g. Warm-up convention for the controls (NEW; declared because the parent never needed
it).** A book-level control needs history *of the book*. Frozen rule: **a control is INERT
(exposure = 1.0) until its own statistic is warm**, then it acts. A3's SMA200 of NAV is warm
≈ 200 sessions after 2012-07-03; A2's vol60 after 60. The alternative — excluding pre-warm
sessions — would put the arms on different windows and hand A1 (which warms in 1 session) a
free head start. Warm dates are reported.

## 5. THE COMPOSITE (inherited verbatim; code must match 1-1)

At each rebalance date `d`, within pool `P_d`:

```
r_B2 = rank_pct(  gpoa_d      , members of P_d )        # gross_profit_TTM / total_assets
r_B3 = rank_pct(  bm_d        , members of P_d )        # owners_equity / (shares * close_d), >0 only
r_B4 = rank_pct( -accrual_d   , members of P_d )        # accrual = (npat_TTM - cfo_TTM)/avg(TA, TA[-4q])
QV_d = ( r_B2 + r_B3 + r_B4 ) / 3
```

Long leg = **top quintile** of `QV`: `k = round(|P_d| / 5)` names, equal weight
(`vf.quantile_legs`). `gpoa`, `bm`, `accrual` are `vnff_signals.sig_gpoa / sig_bm /
sig_accrual`, **imported, not re-implemented**. `rank_pct` = `Series.rank(pct=True)`.

**`L1` = the always-invested composite book** = `vn_sim.simulate` on those targets with the
frictions of §7. Its net daily return series `r_NAV` and its equity `NAV` are the object
every Arm-A control reads. **`NAV` is the SHADOW book: it stays always-invested even while a
control is in cash.** That is a real requirement on the person running it — you must keep
marking the paper book while you hold cash — and it is declared, not hidden. It uses no
information the tape has not printed.

## 6. ARM A — THE BOOK-LEVEL CONTROLS (the PRIMARY, and the only fresh evidence)

All three read `NAV` / `r_NAV` through the close of session `t`, are **filled at the close of
`t+1`** (the standard +1-session execution delay), and carry **T+2**: a sell (or an exposure
reduction) is blocked if fewer than 2 sessions have passed since that control's own buy fill;
blocked sells are counted and reported. The desired state is **re-evaluated every session** —
a blocked sell that no longer triggers is simply not executed. Costs are charged on the fill
day at the same `cost_buy` / `cost_sell` as the stock book (§7).

### A1 — trailing stop on book NAV (primary threshold **θ = 15%**)

```
peak_t = max( NAV_s : s in [last buy fill, t] )         # resets to NAV at each buy fill
dd_t   = NAV_t / peak_t - 1
state:  invested and dd_t <= -theta   -> SELL to full cash, filled at close t+1
        flat and NAV_t > SMA100(NAV)_t -> BUY back the book, filled at close t+1
```
`SMA100(NAV) = NAV.rolling(100, min_periods=100).mean()`. **Re-entry rule frozen: the
shadow book's NAV crossing back above its own SMA100.** (Chosen over "wait for the next
quarterly rebalance" because the exit is path-based and a calendar re-entry would make the
stop's cost depend on where in the quarter it fired; the quarterly variant is reported as
declared sensitivity `A1-reQ`.) While SMA100 is not warm there is no re-entry; the book
starts **invested**, so this can only bind after an early stop, and is reported if it does.

### A2 — volatility target on the book (primary target **σ\* = 20%/yr**)

```
vol60_t = std( r_NAV, 60 sessions, min_periods 40 ) * sqrt(252)
e_t     = min( 1.0, sigma* / vol60_t )                  # never levered; remainder is cash
```
`e` is recomputed **only on the last session of each calendar month** and held constant in
between (frozen: this is the trade-count limiter the mechanism needs on a 3.5×/yr book), and
executed at the next session's close. Cost on a change `Δe`: `Δe·cost_buy` if positive,
`|Δe|·cost_sell` if negative. Inert (`e = 1`) until `vol60` is warm.

### A3 — book-NAV moving average (primary **SMA200**)

```
state_t = 1[ NAV_t > SMA200(NAV)_t ]      ;  inert (state = 1) until the average is warm
```
Long when above, **full cash** when below. This is franchise `#014`'s functional form read on
the book instead of the index — the cleanest possible test of "same rule, different series".

### Frozen Arm-A sensitivity set (run in full, reported in full, **selected from never**)
`A1 θ = 10 / 15* / 20 / 25 %` · `A1-reQ` (re-entry at the next quarterly rebalance, θ = 15%)
· `A2 σ* = 15 / 20* / 25 %` · `A3 SMA100 / SMA150 / SMA200*`  (* = primary).

## 7. FRICTIONS (inherited bit-identical)

`Frictions(lag=1, min_hold=2, limits=True, cost_buy, cost_sell)` with `min_hold` supplied
per-session by `run_factors.hold_array` (T+3 before 2022-08-29, T+2 after).

| bracket | buy | sell | round trip |
|---|---|---|---|
| cheap25 | 0.100% | 0.150% | 25bps |
| **base35 (PRIMARY)** | **0.125%** | **0.225%** | **35bps** |
| exp50 | 0.200% | 0.300% | 50bps |
| x2_70 | 0.250% | 0.450% | 70bps |

The sell side always carries the 0.1% statutory transfer tax. **Control switches pay the
same rates** on the whole book (or on |Δe| for A2).

**Declared approximation (inherited from the parent §8d):** a control is applied to the
**daily net return series** of the underlying book. While flat the book earns 0 and pays
none of the underlying's rebalance costs; on re-entry it buys the always-invested book's
current (drifted, not freshly equal-weighted) holdings and pays one `cost_buy`. Immaterial
at quarterly cadence; disclosed rather than modelled.

## 8. ARMS B AND C (reproductions + the battery they never got)

**Arm B — financials kept, B/M-scored.** Composite on `P^ALL_d` with `require_all=False`;
top-quintile; identical frictions and cadence. Reported both without a control and under the
best Arm-A control (cross cell X1).

**Arm C — month-end cadence of the INDEX overlay.** `state_t = 1[VNINDEX_t > SMA200_t]`
read **only on the last session of each calendar month** and forward-filled; execution
convention unchanged (fill next session, T+2 on). Signal source is **VNINDEX**, not VN30 or
an ETF price, for the two reasons the parent froze (VN30 starts 2012-02 and cannot cover
TRAIN; an ETF close is a last-matched print with daily corr 0.792 to its index).

**Check-day shift (Q5, frozen):** the same rule read at session offset `k ∈ {−3,−2,−1,0,
+1,+2,+3}` around each month end (`k = 0` = the last session of the month). If the primary
`k = 0` result lies inside `[min, max]` of the other six anchors, the finding is reported as
**"inside noise"** regardless of its point estimate.

**Cross cells (frozen, two).** `X1` = best Arm-A control × Arm B pool. `X2` = best Arm-A
control × the index SMA200 **daily** overlay, both applied (exposure = product of the two
states). **"Best Arm-A" is defined mechanically and in advance as the Arm-A primary with the
highest TRAIN Sharpe** — TRAIN-only selection, so TEST is not touched by the choice.

## 9. PASS-BAR (frozen; scored mechanically on **each of the three Arm-A primaries**
against **BM1**, net base35)

**BM1 (primary money benchmark)** = buy-and-hold **VNINDEX price return + 1.5%/yr dividend**
accrued as `0.015/252` per session, minus one entry cost of 12.5bps (inherited rationale:
`vn-etf-overlay` measured E1VFVN30's drift over the VN30 price index at +0.98%/yr after a
~0.65%/yr fee ⇒ ~1.6%/yr distribution inside a total-return series; 1.5% is the conservative
round number). **BM2** = actual E1VFVN30 buy-and-hold, TEST row only (its VCI history starts
2016-01, so its TRAIN/FULL rows span a different window and must not be read).
**Zero-line (rule 7g):** `Z1` = EW of the whole pool `P_d`, and `Z1×control` for each arm.
**Null:** 50 seeds × random `k`-name draw from the same pool at each rebalance, each seed run
through the identical simulator **and through the identical control on its own NAV**, and
crash-stripped so a stripped book is read against a stripped null.

| # | criterion | threshold |
|---|---|---|
| **P1** | TEST money | `CAGR(arm, TEST) ≥ CAGR(BM1, TEST) + 2.0pp` |
| **P2** | TRAIN money | `CAGR(arm, TRAIN) ≥ CAGR(BM1, TRAIN) − 1.0pp` |
| **P3** | risk (#014's T1) | `maxDD(arm) ≤ maxDD(BM1)` in **BOTH** TRAIN and TEST |
| **P4** | regime | mean-daily-annualised excess of arm over BM1 on TEST **excluding calendar 2020 and 2021** `> 0` |
| **P5** | cost | at **x2_70**, `CAGR(arm, TEST) > CAGR(BM1, TEST)` |
| **P6** | crash-strip vs matched null (7g) | `z_strip ≥ 0`, z = (stripped excess of arm vs BM1 − mean of the 50 stripped nulls-with-the-same-control) / sd |
| **P7** | DSR (7j) | `DSR > 0.95` on the daily arm−BM1 excess over TEST at **n_trials = 20**; n = 8 and n = 29 reported alongside |
| **P8** | not low-vol in disguise | composite residualised on `vol126` (rank-OLS within the pool) keeps **≥ 70%** of the raw composite's TEST excess vs `Z1` |
| **P9** | **NEW — the resurrection trigger's own claim** | (a) `maxDD(arm, TRAIN) − maxDD(L1, TRAIN) ≥ +10.0pp` (i.e. ≥ 10pp less deep in the half containing the composite's worst drawdown, the 2014 crash) **and** (b) `CAGR(arm, FULL) ≥ CAGR(L1, FULL) − 2.0pp` |

**Verdict rule (frozen):**
- **PROMISING** ⟺ **some Arm-A primary passes all of P1..P9.** → hands off to G4 QA.
- **PARKED** ⟺ not PROMISING, and some primary cell of any arm passes P1, P2 and P3.
  A PARKED that rests only on Arm B or Arm C must say so explicitly (§0b-i).
- **KILL** otherwise, **with a kill-type** (1 zero-info · 2 killed-by-cost/fill ·
  3 killed-by-tail · 4 redundant-with-franchise · 5 self-gating).
- **INCONCLUSIVE-POWER** is available only if the pool falls below 40 names for > 25% of
  rebalances, i.e. a data failure rather than a result.
- P8 is a property of the **selection**, not of the control; it is computed once for the
  NONFIN composite (shared by all Arm-A cells) and once for the Arm-B composite.

## 10. DECLARED SENSITIVITY GRID (run in full, reported in full, never selected from)

| # | axis | cells |
|---|---|---|
| S1 | A1 stop threshold | 10 / **15** / 20 / 25 % |
| S2 | A1 re-entry rule | NAV>SMA100 (**primary**) · next quarterly rebalance |
| S3 | A2 volatility target | 15 / **20** / 25 %/yr |
| S4 | A3 NAV average length | SMA100 / SMA150 / **SMA200** |
| S5 | cost | 25 / **35** / 50 / 70 bps on every Arm-A primary and on Arm B |
| S6 | execution delay | +0 (**primary** = decide t, fill t+1) · **+1** extra session, on the best Arm-A primary |
| S7 | liquidity screen (capacity) | medturn ≥ **1e9** VND · ≥ 5e9 VND, on Arm B and on the best Arm-A primary |
| S8 | Arm C check day | month-end session offset −3..+3 |

## 11. BATTERY / DIAGNOSTICS (downgrade-only; may lower a verdict, never raise it)

1. **Attribution in money**: CAGR / vol / Sharpe / maxDD / 100tr→ for
   {L1, A1, A2, A3, ArmB, ArmB×bestA, ArmC, index×SMA200-daily, BM1, BM2, Z1, Z1×bestA} on
   TRAIN / TEST / FULL.
2. **Per-calendar-year** return of every cell vs BM1; count of years beating BM1.
3. **Year-strip**: TEST excess full, ex-2021, ex-2020&21 (P4's input).
4. **Control-state breakdown**: composite excess over `Z1` while each control says
   IN vs OUT — the parent's B4 test, which is what killed the index overlay. If the
   book control is also flat while the factor is paying, it fails for the same reason.
5. **Drawdown episode table** (peak → −15% → recovery on BM1) with what each cell did,
   plus the book's own 2014 and 2022 episodes.
6. **Mechanics**: switches, blocked sells, time-in-market (or mean exposure), cost paid
   %/yr, turnover, name count, forced liquidations, warm-up dates.
7. **Concentration**: most-held names on TEST; drop the 5 most-held from the pool and re-run
   (for the NONFIN and the Arm-B pools).
8. **Capacity**: ADV ≥ 5 tỷ VND re-run (S7).
9. **7i FILL BRACKET (mandatory — friction here helps).** Book-level intraday proxy from the
   panel's own high/low/open, EW over the active target set:
   `r_low[j] = mean( low[j]/close[j−1] − 1 )`, `r_open`, `r_high` likewise.
   Three brackets on each Arm-A primary: **CLOSE** (the frozen convention),
   **OPEN** (both fills at the fill day's open), **ADVERSE** (exit at the fill day's LOW,
   entry at its HIGH). Rule 7i: **if the ADVERSE leg loses the P9-a drawdown saving or the
   P1 excess, nothing is certified** — reported as a bracket, never as a point.
10. **T+2 probe (the `wyckoff-vn-panel` lesson).** Re-run each Arm-A primary with the T+2
    sell block OFF. If turning the block off makes the arm materially worse, the arm's
    result is partly "money from being forbidden to cut losses" and is downgraded.
11. **Null battery**: 50-seed random-quintile books, each run through each control;
    crash-strip both sides (rule 7g).
12. **Bank-leg attribution (Arm B, Q4)**: financial share of the long leg by year; the long
    leg split into a **financial-only** and a **non-financial-only** sub-book, each run
    through the simulator; a **bank-only book** (financials scored on B/M, top quintile of
    the financial subset) as the control; and the ex-2020&21 strip on each.
13. **Simulator / control QA inside the same run**: oracle(+21d) reaches P&L and decays
    monotonically with lag; cost monotonicity 25 ≥ 35 ≥ 50 ≥ 70; **same-close cheat fill**
    (`extra_delay = −1`) must beat the honest fill on every control; controls unit-checked
    on synthetic series before the TEST.
14. **Reproduction checks**: Arm B and Arm C against the parent's published grid numbers
    (§0b-i); `L1` against the parent's L1.
15. **Current state at the last bar** (2026-08-28): each control's state, distance to its
    trigger, the book currently held, and the composite re-scored at the last bar — the only
    forward-looking artifact this campaign produces.

## 12. MULTIPLICITY BUDGET (rule 7j — declared before the run)

**This campaign's independent looks (by SIGNAL or UNIVERSE) = 8**, and the trial list is
frozen here so the DSR trial pool cannot be chosen afterwards:

1. `A1 trailing stop −15%` · 2. `A2 vol-target 20%` · 3. `A3 NAV SMA200` ·
4. `Arm B composite on the financials-included pool` · 5. `Arm C index SMA200 month-end` ·
6. `X1 best-A × Arm B` · 7. `X2 best-A × index overlay daily` ·
8. `Arm B bank-only control book`.

**Nested parameter sweeps are NOT independent trials and are not counted**: the A1 threshold
ladder, the A2 target ladder, the A3 length ladder, the cost bracket, the delay cell, the
capacity cell and the Arm-C check-day offsets are all the same signal on the same universe
with a knob moved (rule 7j: "count trials that differ in SIGNAL or UNIVERSE"). They are
reported in full and are what a sensitivity grid is *for*; counting them would inflate
`var_across_trials` and make `sr0` meaninglessly high, which is the exact error
`vn-index-add` made.

**Reported DSR budgets:** **n = 8** (this campaign alone), **n = 20** (+ the parent's 12 —
**this is the frozen bar for P7**, because the Arm-A controls exist only because the
parent's 12 looks were run), **n = 29** (+ the grand-parent's 9, the full honest lineage of
the composite).

## 13. EXPECTED FAILURE MODES (written before the run, so they cannot be rationalised after)

1. **A1 fails P2 on whipsaw cost.** The stop fires in ordinary quarterly noise, re-enters
   after the bounce, and eats > 3.71pp/yr in TRAIN. → KILL type 2.
2. **A1 "works" only because of the T+2 lock / the +1-session delay** (§11-10, §11-9).
   → KILL type 2, and it would be the second VN campaign killed by that exact artifact.
3. **P3 fails in TRAIN anyway**: the 2014 crash is 7 weeks and a −15% stop, filled a session
   late in a market with a 7% band, may exit near the bottom. → KILL type 3.
4. **P4 fails** because the composite's post-2021 problem is 2025's missed +43% index year,
   which no control touches (§0c-4). → the honest verdict is PARKED, not KILL, if P1-P3 hold.
5. **A3 reproduces the parent's failure on a different series**: the book control is flat
   while the factor is paying (§11-4), so cash discards alpha again. → KILL type 4, and the
   direction "BCTC composite as a BOOK" is then **0/N for the second consecutive campaign**,
   which under the lab's own rule (`ARCHITECTURE.md` RESEARCH MEMORY) means the PM closes it.
6. **Arm B's TEST lift is banks in 2020-21.** The bank-leg attribution says so. → the arm is
   a regime bet, capped at PARKED by §0b-i in any case.
7. **Arm C sits inside the check-day noise band.** → reported as "inside noise"; no
   promotion, consistent with `monthend-overlay` NOT-ADOPTED.
8. **Everything passes P1-P3 and nothing passes P4/P7.** → PARKED with a stated trigger.

## 14. PRE-FREEZE DISCLOSURE (everything I looked at before this file was frozen)

1. Read in full: `vn-quality-value-overlay-2026-09/{PREREG.md, FINDINGS.md, DISCLOSURES.md,
   qvo_lib.py, harness.py, verdict.json}` — **including its complete sensitivity grid, so
   the Arm B and Arm C numbers are known to me** (§0b-i) — and
   `vn-flow-fundamental-2026-09/{vnff_data.py, vnff_signals.py}`,
   `opus5-sweep-2026-08/vn-factors/{vn_factors.py, vn_sim.py, run_factors.py, vn_panel.py}`,
   `vn-graveyard-transfer-2026-09/{vn_store.py, gy_factors.py (index)}`,
   `alpha-lab/{ARCHITECTURE.md, PREREG-CHECKLIST.md, DATA.md, registry/ALPHA-INDEX.md,
   registry/GRAVEYARD.md}`, `monthend-overlay-2026-09/FINDINGS.md` (head),
   `team/sessions/2026-09-03-vn-pivot-handoff.md`, `hlbot/backtest/deflated_sharpe.py`.
2. Ran before the freeze, **data QC only**: the panel build
   (`vn_store.py <scratch>`), which computes closes, returns, turnover, limit flags and
   prints coverage counts. **No SMA, no rank, no composite, no NAV, no control, no book,
   no P&L and no excess of any kind was computed before this file was frozen.**
3. This campaign writes nothing to `data_store/`, `configs/`, `hlbot/` or any other
   campaign's directory; it makes no network call; it commits nothing.
4. If the run is interrupted, `DISCLOSURES.md` carries three checkpoints (freeze / TEST
   complete / diagnostics complete) and the harness itself writes `results.csv` and
   `verdict.json` so the PM can adjudicate without me.

## 15. WHAT THIS CAMPAIGN CANNOT CLAIM, WHATEVER THE NUMBERS SAY

- Not engine-validated (no Tier-2; `run_from_config` has no VN instrument), not a
  recommendation to buy or sell anything, not a config or capital change.
- Not fresh OOS for the composite, for Arm B or for Arm C (§0b).
- Not survivorship-free at the level of **restatements**: stored fundamentals are the latest
  restated version; no free VN source can undo this.
- The book-level intraday marks in §11-9 are an **EW proxy over the target set**, not a true
  NAV path; the bracket is a bracket, not a measurement of the real fill.
- n ≈ 2-3 slow bears and one fast mid-cap crash in the VN sample. Every drawdown claim here
  rests on that, not on 3,500 sessions.
- The last available session is **2026-08-28**; anyone acting on §11-15 must re-check the tape.

---

**FROZEN. sha256 of this file is recorded in `PREREG.sha256` before `harness.py` is written.**
