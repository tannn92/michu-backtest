# PREREG — `vn-quality-value-overlay-2026-09`

**Turning three BAR-A fundamental signals on Vietnamese equities into a book a retail spot
account can actually hold, by (1) compositing them and (2) wrapping them in the franchise
#014 SMA200 index overlay.**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. Stage: **Tier-1 / STAGE 1**.*
*This document is FROZEN (sha256 in `PREREG.sha256`) BEFORE any signal→return number of this*
*campaign exists. Everything below is a commitment: any deviation is a DISCLOSURE, not an edit.*
*michu has **no VN venue**. Nothing here authorises a config, capital, a paper track or a live*
*change. It is information for the owner's personal manual brokerage account only.*

---

## 0. PROVENANCE, AND THE ONE THING THAT MAKES THIS CAMPAIGN AWKWARD

### 0a. Where the ingredients come from

| Ingredient | Source campaign | Status there |
|---|---|---|
| B2 `gpoa`, B3 `bm`, B4 `accrual` (formulas, PIT rules, panel, frictions) | `vn-flow-fundamental-2026-09` | **TRANSFERS-AS-SIGNAL, PARKED-PROMISING** (BAR-A 4/4, BAR-B fails on "loses to index for 10 years" + DSR) |
| top-100 PIT universe, `vn_sim` simulator, T+2/T+3, price-limit locks, 25/35/50/70bps bracket | `opus5-sweep-2026-08/vn-factors` | incumbent |
| VN panel builder (1,608 names, 18% series end early = survivorship control), null/crash-strip machinery, zero-line | `vn-graveyard-transfer-2026-09` | incumbent |
| SMA200 long/flat overlay, "read the signal on the INDEX not the ETF", T1/T2 claim wording | `vn-etf-overlay-2026-09` + franchise `#014` | **TRANSFERS** on the DD claim only |
| "monthly cadence is not a general improvement" | `monthend-overlay-2026-09` | **NOT-ADOPTED** (failed C-d) |

### 0b. THE AWKWARD PART — declared here, at the top, before any number

The composite defined in §5 is, up to a constant factor of 3, **the same object as `E7` in
`vn-flow-fundamental-2026-09/out_g2_extra.txt`** — a look that was invented **after** seeing
the results of that campaign's 8 primary looks, on **the same panel, the same window, the same
TEST set**. Its reported numbers there (TEST +12.65% vs pool, +9.79% vs index, Sharpe 0.75,
maxDD −62.2%, 15 names, turnover 3.4×/yr) are therefore already known to me.

**Consequences, frozen as rules:**

1. **L1 (composite, no overlay) is NOT fresh out-of-sample evidence.** Its TEST number is a
   re-run of a post-hoc discovery. It is reported as a **REPRODUCTION CHECK** (does the
   quarantined number reproduce under this campaign's own quarterly-cadence code?) and as the
   **BASE** the attribution needs — never as evidence of predictability.
2. **The verdict of this campaign may not rest on L1.** The primary look is **L2**
   (composite × overlay); the decision-relevant questions are Q2/Q3 (does the overlay convert
   a −62%-drawdown factor book into something holdable, and which leg carries the money) —
   those are combinations that have never been computed on VN.
3. **The multiplicity budget carries the parent's lineage.** DSR is reported at
   n_trials = 4 / 12 / 21, where 21 = this campaign's 12 independent looks + the parent's 8
   primary looks + E7 — because the composite would not exist if those 9 had not been run.
   See §12.
4. **A "PROMISING" verdict is only available if the money claim (P1-P3) holds AND the
   overlay is doing measurable work (Q3 attribution).** A result where the composite alone
   carries everything is, by rule 3 above, an inherited post-hoc, and is capped at **PARKED**.

### 0c. GRAVEYARD-CHECK (mandatory, `research/alpha-lab/ARCHITECTURE.md` §A)

Nearest corpses and why this is not one of them:

- `opus5-sweep/vn-factors` **F1 MOM / F2 REV / F3 LOWVOL on VN = KILL.** Different axis: this
  is a balance-sheet/income-statement composite, and the parent already measured its
  rank-corr with mom252 (−0.19 for B3) and its low-vol overlap (18% vs 18%). **P8 re-tests
  the low-vol confound on the composite specifically** (the graveyard campaign's L8 lesson:
  a "momentum" book that was a low-vol tilt wearing a label).
- `vn-flow-fundamental` **A1/A2/C foreign-flow = KILL** (momentum in disguise, sign flip).
  Not used here. **No foreign-flow variable enters this campaign at all** — including E2's
  quarantined participation lead.
- `vn-flow-fundamental` **B1 F-score = KILL.** Not used: the composite is built from the
  three components that individually cleared BAR-A, explicitly *not* from the 9-signal score
  that was worse than its own parts.
- `monthend-overlay` **NOT-ADOPTED.** L3 (monthly cadence) is therefore declared as a
  **secondary** look with a prior of "no general improvement", not as a candidate to swap in.
- `vn-etf-overlay` **VN30 index overlay fails T1 on 2012-2016 chop.** This is why the primary
  overlay signal is **VNINDEX**, not VN30 (§8a) — a decision made on data coverage and on that
  published disconfirmation, before any number of this campaign exists.
- `vn-graveyard-transfer` zero-line fact: **an EW basket of ~20 VN names loses 3.3-3.8%/yr to
  the EW top-100 pool by construction** (mega-cap tilt of the index). Every excess in this
  campaign is read against that, never against 0 (rule 7g).

---

## 1. QUESTIONS (frozen)

**Q1 — Does the composite beat *buying the index*, in money, in BOTH halves?**
EW-rank composite of (B2 gpoa, B3 bm, B4 low-accrual), long-only top-quintile of the PIT
top-100 pool, rebalanced QUARTERLY on the calendar the PIT publication rule allows, net of
35bps round-trip, versus buy-and-hold VN-Index + 1.5%/yr dividend (≈ an E1VFVN30 total
return). The parent campaign's killer objection to B3/B4/B2 individually was *"thua VN-Index
suốt 2009-2019"* — ten years of underperformance nobody would sit through. Q1 asks whether
the composite removes that objection or inherits it.

**Q2 — Does the #014 overlay convert the composite into something holdable?**
Position = composite when VNINDEX close > SMA200, cash otherwise; decide at close of t,
execute at close of t+1; T+2 sell constraint on. Frozen target: **maxDD of the overlay book
≤ maxDD of buy-and-hold benchmark, in BOTH halves** (the #014 T1 claim), **without giving up
the return advantage** (P1/P2).

**Q3 — Which leg carries the money: the composite, the overlay, or the interaction?**
Four cells scored in money: {composite, index} × {overlay, no overlay}. Attribution is
computed, not asserted.

## 2. MECHANISM (Foundation-Analyst field — required before running)

**Why the composite could pay where the parts each fail as books.** The three parts are
near-orthogonal (parent R4 long-leg overlap 10-20%) and each is a *different* reason a stock
can be cheap-and-good: B3 says the market pays little per unit of book, B2 says the assets
throw off gross profit, B4 says the reported profit arrives as cash. Novy-Marx's original
argument for GP/A is exactly that it is the *other half* of value: cheap-and-unprofitable is
a value trap, cheap-and-profitable is the premium. Compositing should therefore (i) raise the
signal-to-noise per name and (ii) — the part that matters here — **drop the pure junk-value
tail** that gives a single-factor B/M book its −66% drawdown.

**Why the overlay could fix what the composite cannot.** The composite's residual risk is not
selection, it is **beta**: an EW basket of ~15-20 VN mid-caps eats every index drawdown with a
beta > 1. #014's mechanism (TSMOM / slow-bear insurance, measured on 5 markets) removes
*market* drawdown, which is precisely the part the cross-section cannot. The two are
addressing orthogonal risks, which is the only honest reason to expect them to combine.

**Why it might be nothing.** (a) The overlay costs ~2.9pp/yr of return on an index — on a
higher-beta book it may cost more, and P1/P2 could fail even as P3 passes. (b) VN's bad
episodes for a mid-cap book (2018-2020, 2022) may be *faster* than a 200-day average can
turn — `vn-etf-overlay` measured **0.04pp saved** on the 2.3-month 2026 crash. (c) The whole
composite edge may be a 2020-21 regime artifact (parent E1: B3 +14.0% → +6.3% ex-2020&21).
P4 tests exactly that.

## 3. DATA (inherited unchanged; no new data layer in this campaign)

- **Price panel**: `research/vn-graveyard-transfer-2026-09/vn_store.py` over
  `data_store/stock_vn` — all venues (HSX/HNX/UPCOM/DELISTED), per-exchange price-limit
  bands, VCI zero-volume pre-listing pad dropped, SSI-omitted sessions reindexed as FILLED
  (close carried, volume 0, H=L=C). Master calendar = VNINDEX sessions.
- **Fundamentals**: `research/vn-flow-fundamental-2026-09/vnff_data.py` over
  `data_store/stock_vn_alt/financials`. **PIT rule inherited verbatim**: a fiscal period
  becomes usable on the first session **strictly after** its effective date, where effective
  date = VCI `publish_date` when present (2018Q1+) else statutory lag (Q1/Q2/Q3 + 45 days,
  Q4 + 90 days). `created_date` never used. TTM = rolling 4 discrete quarters.
- **Index / ETF series**: `data_store/stock_vn/{VNINDEX,VN30,E1VFVN30}` (VCI, ×1000 to VND).
  Coverage measured pre-freeze (data QC, §14): VNINDEX 2004-01-05→2026-08-28 (5,636
  sessions); VN30 2012-02-06→ (**does not cover TRAIN** — this is why VNINDEX is primary,
  §8a); E1VFVN30 2016-01-07→ (**covers TEST + the tail of TRAIN only**).
- **No foreign-flow data is loaded.** No new fetch, no write to `data_store/`.

### 3a. DATA GATE (TEST refuses to run below these)
| check | threshold |
|---|---|
| price-store symbol dirs | ≥ 1,400 |
| panel symbols / sessions | ≥ 1,500 / ≥ 5,500 |
| panel last session | == 2026-08-28 |
| financials dirs | ≥ 1,350 |
| FILLED share of stock-days | in [15%, 25%] |
| limit-UP / limit-DOWN share | both in [1%, 2%] |
| VNINDEX bars ≥ 5,000 and last == 2026-08-28 | yes |

## 4. UNIVERSE, POOL, SPLIT

**4a. Base universe (inherited, PIT).** At each rebalance date: eligible = 252 sessions of
history with ≥90% availability, median 60-session turnover ≥ 1e9 VND, close ≥ 1,000 VND;
take the **top 100 by median turnover**. Rebalance dates = **last session of each calendar
quarter** (`freq="Q"`).

**4b. Pool P_d (primary, `NONFIN`).** Members of the quarterly top-100 that additionally have
(i) `model_type ∈ {1,2,3}` (non-financial) on their latest PIT statement — banks, brokers and
insurers publish no `net_sales`/`gross_profit`, so B2 and B4 are undefined for them — and
(ii) all three of `gpoa`, `bm`, `accrual` finite. **Screen order is frozen: top-100 FIRST,
then intersect** (so the liquidity screen is never relaxed to find names). A rebalance with
|P_d| < 40 is skipped.

**4c. Cross-sectional statistics are computed on MEMBERS of P_d only** (checklist rule 1),
never on the full panel.

**4d. Split (identical to the two incumbent VN campaigns, asserted in code).**
`vf.split_dates(calendar, first_monthly_rebalance)` ⇒
**TRAIN 2009-06-30 → 2019-10-17 · TEST 2019-10-17 → 2026-08-28.**
The harness asserts these three dates and aborts on drift.

**4e. Evaluation window.** All books, benchmarks and nulls are re-based to the **common
window** = [first session on which the composite book is invested, 2026-08-28], so no book
gets a free head start. TRAIN/TEST are slices of that common window.

## 5. THE COMPOSITE (formula frozen; code must match 1-1)

At each rebalance date `d`, within pool `P_d`:

```
r_B2 = rank_pct(  gpoa_d      , members of P_d )        # gross_profit_TTM / total_assets
r_B3 = rank_pct(  bm_d        , members of P_d )        # owners_equity / (shares * close_d), >0 only
r_B4 = rank_pct( -accrual_d   , members of P_d )        # accrual = (npat_TTM - cfo_TTM)/avg(TA, TA[-4q]); LONG = LOW
QV_d = ( r_B2 + r_B3 + r_B4 ) / 3
```

`rank_pct` = `pandas.Series.rank(pct=True)` (average method for ties), computed over P_d.
`gpoa`, `bm`, `accrual` are `vnff_signals.sig_gpoa / sig_bm / sig_accrual` **imported, not
re-implemented**. Long leg = **top quintile** of QV: `k = round(|P_d| / 5)` names, equal
weight (`vf.quantile_legs`, which additionally requires |P_d| ≥ 20).

*(Note per §0b: `QV × 3` is E7's `blend`. Declared, not hidden.)*

## 6. BOOKS (frozen list — this is the complete set of PRIMARY looks)

| id | book | overlay |
|---|---|---|
| **L1** | composite top-quintile, quarterly, always invested | — |
| **L2** | **PRIMARY** — L1 × SMA200(VNINDEX) long/flat, daily check | daily |
| **L3** | L1 × SMA200(VNINDEX) long/flat, **month-end** check | monthly |
| **L4** | benchmark index × SMA200(VNINDEX) daily (franchise reference) | daily |

**Benchmarks (money):**
- **BM1 (primary money benchmark)** = buy-and-hold **VNINDEX price return + a 1.5%/yr
  dividend accrual** added as `0.015/252` per session, minus one entry cost of 12.5bps.
  Rationale, frozen: `vn-etf-overlay-2026-09` §4 measured E1VFVN30's drift over the VN30
  *price* index at **+0.98%/yr** after a ~0.65%/yr management fee ⇒ ~1.6%/yr gross
  distribution living inside a VN total-return series. 1.5% is the conservative round number.
- **BM2** = actual **E1VFVN30** buy-and-hold (VCI series, distribution-adjusted per that same
  campaign), minus one entry cost. Available from 2016-01 only ⇒ reported on TEST and on the
  overlapping TRAIN tail, and **cannot** be the primary benchmark for a 2009-start book.

**Zero-line (rule 7g):** `Z1` = EW of the whole pool P_d (same cadence, same frictions) and
`Z2` = Z1 × the same daily overlay. Every "excess" is reported against **both** BM1 and Z1/Z2.

**Null:** `N` = 50 seeds × random `k`-name draw from P_d at each rebalance, run through the
identical simulator and, for the overlay cells, through the identical overlay. Reported as
mean/sd, and crash-stripped (top-20 excess days removed) so a stripped book is read against a
stripped null.

## 7. FRICTIONS (inherited bit-identical from the incumbents)

`Frictions(lag=1, min_hold=2, limits=True, cost_buy, cost_sell)` with `min_hold` supplied
per-session by `run_factors.hold_array` (T+3 before 2022-08-29, T+2 after).

| bracket | buy | sell | round trip |
|---|---|---|---|
| cheap25 | 0.100% | 0.150% | 25bps |
| **base35 (PRIMARY)** | **0.125%** | **0.225%** | **35bps** |
| exp50 | 0.200% | 0.300% | 50bps |
| x2_70 | 0.250% | 0.450% | 70bps |

The sell side always carries the 0.1% statutory transfer tax. **Overlay switches pay the same
rates**: exiting to cash costs `cost_sell` on the whole book, re-entering costs `cost_buy`.

## 8. OVERLAY — implementation frozen

**8a. Signal source = VNINDEX** (not VN30, not an ETF price). Two pre-declared reasons, both
independent of this campaign's results: (i) VN30 in `data_store` starts **2012-02-06** and
cannot produce a signal for TRAIN's first 2.5 years; (ii) `vn-etf-overlay-2026-09` §4 showed
an ETF close is a last-matched print (daily corr 0.792 with its index) and §5 showed the
index-signal version dominates on every axis. VN30 appears once, in the declared sensitivity
grid, on its own shorter window.

**8b. State.** `state_t = 1 if close_t > SMA200_t else 0`, `SMA200 = close.rolling(200,
min_periods=200).mean()`; NaN before warm-up (no position, book excluded from evaluation
until warm — same convention on every book).

**8c. Execution convention (identical to `vn-etf-overlay/run_book`).** Decide at the close of
`t`, fill at the close of `t+1`, so the position governing the return of session `j` is
`state[j-2]`. Cost is charged on the fill day. **T+2 constraint on**: a sell is blocked if
fewer than 2 sessions have passed since the overlay's own buy fill (the book waits one more
session; blocked sells are counted and reported).

**8d. Portfolio-level application, and its declared approximation.** The overlay is applied to
the **daily net return series of the underlying book** (the simulator's equity curve): while
FLAT the book earns 0 and pays none of the underlying's rebalance costs; on re-entry it buys
the always-invested book's current holdings at their current weights and pays one `cost_buy`.
Declared inaccuracy: the re-entry basket is the drifted (not freshly equal-weighted) basket.
Immaterial at quarterly cadence; disclosed rather than modelled.

**8e. Month-end variant (L3).** State is read only on the last session of each calendar month
and forward-filled; execution convention unchanged (fill next session). This is the
`monthend-overlay-2026-09` object, which that campaign adjudicated **NOT-ADOPTED**; it runs
here as a secondary, and **cannot be swapped into the primary** whatever it shows.

## 9. PASS-BAR (frozen, scored mechanically on **L2** against **BM1**, net base35)

| # | criterion | threshold |
|---|---|---|
| **P1** | TEST money | `CAGR(L2, TEST) ≥ CAGR(BM1, TEST) + 2.0pp` |
| **P2** | TRAIN money (the parent's killer objection) | `CAGR(L2, TRAIN) ≥ CAGR(BM1, TRAIN) − 1.0pp` |
| **P3** | risk, #014's T1 | `maxDD(L2) ≤ maxDD(BM1)` (less negative) in **BOTH** TRAIN and TEST |
| **P4** | regime | mean-daily-annualised excess of L2 over BM1 on TEST **excluding calendar 2020 and 2021** `> 0` |
| **P5** | cost | at **x2_70**, `CAGR(L2, TEST) > CAGR(BM1, TEST)` |
| **P6** | crash-strip vs matched null (7g) | `z_strip ≥ 0`, where z = (stripped excess of L2 vs BM1 − mean of the 50 stripped nulls-with-overlay) / sd |
| **P7** | DSR (7j) | `DSR > 0.95` on the daily L2−BM1 excess over TEST at **n_trials = 12**; n = 4 and n = 21 reported alongside |
| **P8** | not low-vol in disguise | composite residualised on `vol126` (rank-OLS within P_d) keeps **≥ 70%** of the raw composite's TEST excess vs Z1 |

**Verdict rule (frozen):**
- **PROMISING** ⟺ P1..P8 all TRUE **and** the Q3 attribution shows the overlay contributes
  (i.e. L2 is not simply L1: `maxDD(L2)` strictly better than `maxDD(L1)` in both halves).
  → hands off to G4 QA reproduction.
- **PARKED** ⟺ P1-P3 TRUE but any of P4-P8 FALSE — or P1-P3 TRUE only because of L1
  (§0b rule 4). Revival trigger stated in FINDINGS.
- **KILL** otherwise, **with a kill-type** from the taxonomy (1 zero-info · 2 killed-by-cost ·
  3 killed-by-tail · 4 redundant-with-franchise · 5 self-gating).
- **INCONCLUSIVE-POWER** is available only if the pool falls below 40 names for >25% of
  rebalances, i.e. a data failure rather than a result.

## 10. DECLARED SENSITIVITY GRID (run in full, reported in full, **never selected from**)

| # | axis | cells |
|---|---|---|
| S1 | composite weighting | EW-rank (**primary**) vs cross-sectional **z-score** mean (winsorised at ±3) |
| S2 | book size | top-quintile (**primary**) vs fixed **top-20** |
| S3 | financials | excluded (**primary**) vs **included, scored on B/M alone** (a bank's QV = r_B3) |
| S4 | overlay length | SMA150 · **SMA200** · SMA250 |
| S5 | overlay source | **VNINDEX** · VN30 (short window, reported separately) |
| S6 | liquidity screen | medturn ≥ **1e9** VND · ≥ 5e9 VND |
| S7 | cost | 25 / **35** / 50 / 70 bps |
| S8 | execution delay | +0 (**primary** = decide t, fill t+1) · **+1** extra session |
| S9 | cadence | quarterly (**primary**); the composite is *not* re-run at monthly cadence (publication is quarterly — a monthly re-rank would re-trade on stale numbers) |

## 11. BATTERY / DIAGNOSTICS (downgrade-only; may lower a verdict, never raise it)

1. **2×2 attribution in money** (Q3): CAGR / Sharpe / maxDD / 100tr→ for {L1, L2, BM1, L4} on
   TRAIN / TEST / FULL, plus Z1/Z2 and BM2.
2. **Per-calendar-year** return of every cell vs BM1; count of positive years.
3. **Year-strip** (parent E1): TEST excess full, ex-2021, ex-2020&21.
4. **Overlay-state breakdown**: composite excess vs Z1 while the overlay says LONG vs FLAT
   (does the factor pay *because* the market is rising?).
5. **Drawdown episode table** (peak→−15%→recovery on BM1) with what each cell did.
6. **Turnover, name count, overlay switches, blocked sells, time-in-market, cost paid %/yr.**
7. **Name concentration**: most-held names; drop the 5 most-held from the pool and re-run.
8. **Sector composition** of the long leg vs pool.
9. **Simulator QA**: oracle(+21d) reaches P&L and decays monotonically with lag; cost
   monotonicity 25 ≥ 35 ≥ 50 ≥ 70; overlay no-look-ahead probe (`shift(0)` cheat must be
   dramatically better than the honest book).
10. **Null battery**: 50-seed random-quintile with and without overlay; crash-strip both.
11. **Reproduction check** of the quarantined E7 number under this code (§0b rule 1).
12. **Current state** at the last bar: overlay state + distance to flip, and the composite's
    current top-20 names — the only forward-looking artifact this campaign produces.

## 12. MULTIPLICITY BUDGET (rule 7j — declared before the run)

Independent looks by SIGNAL or UNIVERSE:
`L1, L2, L3, L4` (4) + `S1-z`, `S2-top20`, `S3-with-financials`, `S4-SMA150`, `S4-SMA250`,
`S5-VN30`, `S6-ADV5e9`, `S8-delay+1` (8) = **12 frozen independent trials.**
Cost cells (S7) change neither signal nor universe and are not counted as trials.
Reported DSR budgets: **n = 4** (primary only, the narrow reading), **n = 12** (the frozen
bar), **n = 21** (12 + the parent's 8 primary looks + E7, i.e. the honest lineage cost of the
composite existing at all).

## 13. EXPECTED FAILURE MODES (written before the run, so they cannot be rationalised after)

1. **P2 fails**: the composite inherits the parent's ten-year underperformance and the overlay
   cannot repair it (the overlay costs return; it does not create it). → KILL type 4 if the
   index+overlay reference L4 also matches L2, i.e. the whole thing is franchise beta.
2. **P3 fails on TEST**: VN's 2020 and 2026 drawdowns are fast; a 200-day filter cannot turn
   in 2.3 months (measured: 0.04pp saved in 2026). A 15-name mid-cap book can lose 40% inside
   the filter's reaction time. → KILL type 3.
3. **P4 fails**: the whole composite edge is 2020-21. → KILL type 1 (regime, not information).
4. **P8 fails**: the composite is a low-vol tilt (the graveyard L8 pattern). → KILL type 4.
5. **P7 fails alone** while P1-P3 hold: the honest outcome is **PARKED** — a book that looks
   right in money but whose 7-year excess Sharpe is inside the multiplicity noise.
6. **The overlay adds nothing** because the composite's drawdowns are idiosyncratic rather
   than market-driven. → the attribution says "composite", verdict capped at PARKED by §0b-4.

## 14. PRE-FREEZE DISCLOSURE (everything I looked at before this file was frozen)

1. Read, in full: the parent campaign's `FINDINGS.md`, `PREREG.md`, `out_g2_extra.txt`
   (E1-E8 **including the E7 composite number**), `vnff_data.py`, `vnff_signals.py`,
   `harness.py`; `vn-etf-overlay/FINDINGS.md`; `monthend-overlay/FINDINGS.md`;
   `vn-graveyard-transfer/FINDINGS.md` (head) + `gy_factors.py` + `vn_store.py`;
   `alpha-lab/ARCHITECTURE.md` + `PREREG-CHECKLIST.md`; `vn_factors.py`, `vn_sim.py`,
   `run_factors.py`. **The E7 number is known to me and is handled by §0b.**
2. Ran, before the freeze, **data QC only**: (a) directory/row counts of
   `data_store/stock_vn`, `data_store/stock_vn_alt`; (b) first/last session and last close of
   VNINDEX / VN30 / VN100 / E1VFVN30 / FUEVFVND; (c) the panel build
   (`vn_store.py <scratch>`), which computes closes, returns, turnover and limit flags.
   **No SMA, no rank, no composite, no book, no P&L, no excess of any kind was computed.**
3. This campaign writes nothing to `data_store/`, `configs/`, `hlbot/`; it makes no network
   call; it commits nothing.
4. If the run is interrupted, progress is written to `DISCLOSURES.md` at each of three
   checkpoints (freeze / TEST complete / diagnostics complete) so PM can resume it.

## 15. WHAT THIS CAMPAIGN CANNOT CLAIM, WHATEVER THE NUMBERS SAY

- Not engine-validated (no Tier-2; `run_from_config` has no VN instrument).
- Not a recommendation to buy or sell anything.
- Not survivorship-free at the level of **restatements**: stored fundamentals are the latest
  restated version (no free VN source can undo this) — declared by the parent, inherited here.
- Not fresh OOS for the composite (§0b).
- n ≈ 2-3 slow bears in the VN sample; the overlay's DD claim rests on that, not on 5,600
  sessions.
- The last available session is 2026-08-28; anyone acting on §11-12 must re-check the tape.

---

**FROZEN. sha256 of this file is recorded in `PREREG.sha256` before `harness.py` is run.**
