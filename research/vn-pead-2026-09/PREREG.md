# PREREG — `vn-pead-2026-09`

**Post-earnings-announcement drift on Vietnamese equities: does a retail, long-only, spot
account get paid for buying positive-earnings-surprise names *after* the report is public?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. Stage: **Tier-1 / STAGE 1 DISCOVERY**.*
*This document is FROZEN (sha256 in `PREREG.sha256`) BEFORE any signal→return number of this*
*campaign exists. Everything below is a commitment: a later deviation is a DISCLOSURE, never an edit.*
*michu has **no VN venue**. Nothing here authorises a config, capital, a paper track, or a live*
*change. It is information for the owner's personal manual brokerage account only.*

---

## 0. PROVENANCE, GRAVEYARD-CHECK, AND WHAT MAKES THIS CAMPAIGN AWKWARD

### 0a. Where the ingredients come from (imported, not re-implemented)

| Ingredient | Source campaign | Status there |
|---|---|---|
| VN price panel builder (1,608 names, 5,636 sessions, 18% series end early, per-exchange price-limit bands, SSI-omitted sessions reindexed FILLED) | `vn-graveyard-transfer-2026-09/vn_store.py` | incumbent |
| Long-only simulator + frictions (lag=1, T+3→T+2, limit locks, retry=3), PIT top-100 universe, `quantile_legs`, `metrics`, `yearly_full` | `opus5-sweep-2026-08/vn-factors` (`vn_sim.py`, `vn_factors.py`, `run_factors.py`) | incumbent |
| Quarterly-financials reader + **the PIT rule** (`read_financials`, `effective_date`, `statutory_effective_date`), foreign-flow loader, controls (`ctl_mom*`, `ctl_lowvol`, `mcap_frame`), rank-OLS `residualize` | `vn-flow-fundamental-2026-09` (`vnff_data.py`, `vnff_signals.py`) | B/M, GP/A, accruals = **TRANSFERS-AS-SIGNAL**; foreign flow = **KILL** |
| House PREREG structure, cost bracket 25/35/50/70, 50-seed matched null, crash-strip-vs-null-strip, money benchmark BM1 = VNINDEX + 1.5%/yr, DSR budgets | `vn-quality-value-overlay-2026-09` | KILL (4+3); composite PARKED |
| `oracle_signal`, `membership_overlap`, `xs_rank_corr` (QA probes) | `vn-graveyard-transfer-2026-09/gy_factors.py` | incumbent |
| `deflated_sharpe_ratio` | `hlbot/backtest/deflated_sharpe.py` | incumbent |

The **only** new code is `pead_data.py` (the event table) and `pead_lib.py` (event→book
machinery, the trailing-cohort ranking, the episode wrapper). No new data is fetched; nothing
is written to `data_store/`, `configs/` or `hlbot/`.

### 0b. GRAVEYARD-CHECK (mandatory, ARCHITECTURE §A)

Every VN corpse in `registry/GRAVEYARD.md`, and why this is not one of them:

- **VN momentum / reversal / low-vol (`opus5-sweep/vn-factors`, KILL type 1).** Different axis:
  the signal here is a *fundamental news* variable (change in reported profit vs the same
  quarter a year ago, scaled by that firm's own history), not a price path. But VN's
  "continuation" result (`VN continues chứ không revert`) is exactly why the **G2(g)
  price-baseline control is the decisive test of this campaign** — a drift book bought after a
  price jump is a momentum book unless proven otherwise. §11-A4 is the frozen kill trigger.
- **Khối ngoại mua ròng / A1-A2-C (`vn-flow-fundamental`, KILL type 4 + regime flip).** No
  foreign-flow variable enters any signal here. Foreign flow appears **only** as a control
  (§11-C4): "is the drift just the names foreigners are buying?"
- **Flow-surprise 5d (A3, KILL type 2 — died of 15×/yr turnover).** The direct warning for this
  campaign: an event signal with high turnover dies at 35-70bps. This is why the hold is 60
  sessions (≈4 replacements/yr, not 15) and why the cost bracket is a **BAR-A** criterion, not
  a footnote.
- **Piotroski F-score (KILL type 1).** Not used. The composite-of-nine lesson (worse than its
  own parts) is why this campaign keeps its four signals **separate** and never blends them.
- **B/M, GP/A, accruals (TRANSFERS-AS-SIGNAL) and the composite × overlay (KILL 4+3).** Those
  are fundamental **LEVELS** at a quarterly rebalance. This is a fundamental **CHANGE**
  (surprise) at an **event** date. Different information, different cadence, different book.
  The overlaid-composite kill also tells me not to bolt an SMA200 overlay onto this book: the
  measured fact is that an index overlay on a *basket of VN stocks* throws away the alpha
  (−4.30pp/yr, interaction −3.65%/yr). **No overlay appears in this campaign.**
- **Wyckoff S2-SOS on VN (KILL 2+3, "expR was a T+2-lock artifact").** The lesson enforced
  here: report money (bps/trade, %/yr, maxDD), never R (rule 7h); and if a friction makes the
  book look BETTER, bracket it (rule 7i, §7c).
- **Post-limit-down bounce / dump-on-volume / down-streak (KILL type 1, "dumps continue", five
  times).** This campaign's mirror leg is the *negative-surprise* leg, and the lab's prior is
  that it will keep falling — which is a *confirmation* of the mechanism, not a contradiction.
  It is reported for symmetry only: **the user cannot short**.
- **MAX-lottery, limit-up-count, Amihud, BAB on VN (KILL).** All price/volatility axes; all
  enter here as **controls** (§11), never as signals.
- **VN30F1M day-of-week (KILL 1, DOW-mining).** The multiplicity lesson: n_trials counted as
  independent looks (rule 7j), §12.
- **Index-add VN (PARKED-FORWARD).** Also an event study, and the nearest live cousin. Its
  lesson is §12: 20 nested subsets of one event-set inflate DSR; count independent trials.

Nobody in this lab has tested **earnings surprise** on VN. It is the first *change*-in-
fundamentals axis, and it is the classic anomaly the VN market's structure (retail ≈ 85-90% of
volume, thin analyst coverage, no shorting, price limits, T+2) should make *larger*, not smaller.

### 0c. THE AWKWARD PART — declared at the top, before any number

1. **Restatement survivorship biases this study TOWARD a false positive.** The stored
   fundamentals are the LATEST restated version (DATA.md §2c-PIT-3); no free VN source carries
   the as-first-reported vintage. A firm that later restated a quarter's profit *upward* is
   recorded here as having announced a bigger positive surprise than the market actually saw —
   and the price path after the true announcement is the path we measure. That is a
   look-ahead I cannot remove and cannot bound. **Consequence, frozen as a rule: a NULL result
   in this campaign is trustworthy; a POSITIVE result must be discounted and can never exceed
   `TRANSFERS-AS-SIGNAL` / `PARKED` at Stage 1, whatever the pass-bar says.** A `PROMISING`
   verdict is NOT available to this campaign.
2. **`publish_date` is late for Q2.** Measured pre-freeze on 37,927 publish-era symbol-periods:
   median lag after fiscal period end is 26d (Q1), **50d (Q2)**, 26d (Q3), 30d (Q4); and
   `publish_date > created_date + 20d` for **60.2% of Q2** rows versus 1.0-1.4% for Q1/Q3 and
   21.1% for Q4. Reason: VN's semi-annual **reviewed** (soát xét) report is due 45 days after
   H1 end, and VCI's `publicDate` records that later document. So for most Q2 events the frozen
   anchor is the reviewed report, roughly three weeks after the market first saw the unaudited
   number. This is **late, never early** — conservative for a drift study, but it means Q2's
   S3 (announcement-window return) measures the wrong window. Handled by a declared
   **exclude-Q2** cell (§10 S5) and a per-quarter breakdown of everything (§11-B2).
   `created_date` is a bulk-load stamp (DATA.md) and is NEVER used.
3. **Announcements cluster.** Measured pre-freeze: publish-era announcements by calendar month
   are Jan 5,232 · Apr 7,126 · Aug 6,572 · Oct 7,282 versus ≤1,906 in every other month. The
   book is therefore a three-to-four-season object; a calendar-time book concentrates its
   entries in a few weeks per quarter. §11-B6 reports the exposure profile.
4. **This campaign cannot use an overlay to fix drawdown** (§0b). Whatever the drawdown is, it
   is the drawdown.

---

## 1. QUESTIONS (frozen)

**Q1 — BAR-A: is there information?** Do positive-surprise names, bought at the close of the
session *after* the report is public and held ~one quarter, beat a **matched random draw from
the names that announced in the same week**, in BOTH halves of the publish-date era, net of
35bps round-trip, after the crash-strip and after the price-baseline control?

**Q2 — BAR-B: is it a book?** Does that same book beat buy-and-hold VN-Index total return in
money in BOTH halves, with maxDD no worse than the index in both halves, with a positive
ex-2020&21 excess, and DSR > 0.95 at the declared trial count?

**Q3 — Where does the drift live, if anywhere?** The event-time abnormal-return profile by
surprise quintile, day 0 → +90, split into the part a T+2 retail buyer can reach (from +2) and
the part they cannot (day 0-1, the price-limit-capped reaction).

## 2. MECHANISM (Foundation-Analyst field — required before running)

**Why predictability could exist.** PEAD is the most replicated anomaly in the equity
literature (Ball-Brown 1968; Bernard-Thomas 1989; Chan-Jegadeesh-Lakonishok 1996), and its
surviving explanation is *underreaction with limits to arbitrage*: investors treat quarterly
earnings as if the seasonal-difference series were less autocorrelated than it is, so prices
adjust with a lag, and the lag persists where the marginal trader is unsophisticated and the
arbitrageur is constrained. Vietnam is that market by construction: retail is ~85-90% of HOSE
volume, sell-side coverage is thin and concentrated in ~30 large caps, **there is no stock
borrow and no single-stock short**, settlement is T+2, and daily price limits (±7% HSX / ±10%
HNX / ±15% UPCOM) mechanically prevent the day-0 price from completing its adjustment. Every
one of those frictions makes the *measured* drift larger in the cross-country evidence.

**Why it could be nothing — three concrete ways.**
(a) **The limit is the mechanism and the limit is unreachable.** If the ±7% band caps the day-0
move, the "drift" may be nothing but the queue of the day-0 reaction completing on days +1/+2 —
which a T+2 retail buyer who acts on the next close cannot capture. Q3 is designed to see this.
(b) **Surprise is momentum in disguise.** VN's own graveyard says VN *continues*: a name that
jumped is bought by the price-baseline control too. If a matched-count pure-price book (mom20
at the announcement, or S3 itself) reproduces ≥70% of the gap, this is kill-type 4.
(c) **Regime.** Every VN result this lab has produced concentrated in 2020-21. The split
(§4d) puts all of 2020 and 2021 in TRAIN precisely so that TEST has to stand on its own.

## 3. DATA (inherited; no new fetch, no write to `data_store/`)

- **Prices**: `data_store/stock_vn` via `vn_store.build_and_cache`. Measured on this store
  pre-freeze: **1,608 symbols · 5,636 sessions · 2004-01-05 → 2026-08-28 · FILLED 20.3% ·
  limit-UP 1.51% / limit-DOWN 1.26% of stock-days · 287/1,608 (18%) series end early**
  (bit-identical to the panel of `vn-flow-fundamental`, `vn-graveyard-transfer` and
  `vn-index-add`, so the four VN campaigns are directly comparable). Master calendar =
  VNINDEX sessions; VNINDEX last close 1,832.12 on 2026-08-28.
- **Quarterly financials**: `data_store/stock_vn_alt/financials/<SYM>/{income,balance,cashflow}`
  read through `vnff_data.read_financials`. 1,422 symbol directories; 72,811 symbol-periods.
- **Foreign flow** (control only): `data_store/stock_vn_alt/foreign` via `vnff_data.load_foreign`.
- **Index / ETF**: `data_store/stock_vn/{VNINDEX,E1VFVN30}`.

### 3a. PIT RULE (inherited VERBATIM — the spine of this campaign)

A fiscal period's numbers become usable on the **first session STRICTLY AFTER** its effective
date `E`, where `E = publish_date` (VCI, real publication, fiscal 2018Q1+) and otherwise the
**statutory lag** (Q1/Q2/Q3 = period end + 45 days; Q4 = period end + 90 days). `created_date`
is never used. Per event:

```
E = effective date        a = last session <= E        t = first session > E   (== a+1)
signal is computed at the CLOSE of t from data through the close of t
the book's fill is at the close of the next rebalance's following session (lag = 1)
```

### 3b. Event sanity window (frozen, data-quality only)

An event is kept only if `15 <= (E - period_end) <= 120 days`. Justification, statute + date
arithmetic, no returns involved: a consolidated quarterly report cannot lawfully or physically
exist within 15 days of period end (measured: 2.3% of publish-era rows are below 15 days,
including 0.04% with a *negative* lag — data errors, e.g. `DFF 2020Q4 publish 2020-01-29`);
above 120 days the record is a late backfill of a newly-listed firm's history, not an
announcement the market traded (measured: 1.1% above 180 days, e.g. `AAS 2018Q2 publish
2023-11-23`, lag 1,972 days). **96.0-97.5% of publish-era rows per quarter fall inside the
window.** The window is applied identically to every signal, quarter and era.

### 3c. Restatement (undismissable, see §0c-1)

Stored values are the latest restated version. Declared, unbounded, biases toward a positive
result, and caps this campaign's verdict.

### 3d. DATA GATE (the harness refuses to compute any signal→return number below these)

| check | threshold |
|---|---|
| price-store symbol dirs | ≥ 1,400 |
| panel symbols / sessions | ≥ 1,500 / ≥ 5,500 |
| panel last session | == 2026-08-28 |
| FILLED share of stock-days | in [15%, 25%] |
| limit-UP / limit-DOWN share | both in [1%, 2%] |
| VNINDEX bars ≥ 5,000 and last session == 2026-08-28 | yes |
| financials symbol directories | ≥ 1,350 |
| share of fiscal-2018+ HSX/HNX symbol-periods carrying a `publish_date` | ≥ 95% |
| primary-window pool events with a finite S1 | ≥ 2,500 |
| median top-quintile active names over the primary window | ≥ 8 |

## 4. UNIVERSE, POOL, WINDOW, SPLIT

**4a. PIT liquidity pool (inherited).** Monthly (last session of each calendar month), eligible
= 252 sessions of history with ≥90% availability, median 60-session turnover ≥ 1e9 VND, close ≥
1,000 VND; **top 100 by median turnover**. An event belongs to the pool if its symbol is in the
most recent monthly top-100 as of its signal session `t`.

**Why top-100 and not top-200, decided pre-freeze on counts only:** measured on this store, the
top-100 pool yields **3,345 publish-era events with a finite S1** (≈380/yr, stable 2018-2026),
a **median top-quintile active-name count of 19.4** (p10 = 7.0), **zero** sessions with no
announcer active, and only **7.7%** of sessions below 5 quintile names. Top-200 yields 6,197
events and a median of 37.8 names. 19-20 names is exactly the book size of every incumbent VN
quintile book, which is what makes the **zero-line and the 50-seed null comparable** to
`vn-graveyard-transfer` and `vn-flow-fundamental`. Top-200 runs as a declared sensitivity cell
(§10 S2).

**4b. Primary event set.** Pool-member events with `has_publish == True`, inside the §3b sanity
window, with a finite value for the signal being scored. Publish-date coverage measured
pre-freeze on fiscal-2018+ rows: **HNX 100.0% · HSX 99.9% · UPCOM 99.6% · DELISTED 97.4%.**
Events without a `publish_date` in the primary window (<1%) are excluded from the primary and
appear only in the statutory-lag cell (§10 S6).

**4c. Primary window.** `W0` = the first session on which a `publish_date`-dated pool event is
usable (expected ≈ 2018-04; **computed and asserted by the harness, not assumed**) through
**2026-08-28**.

**4d. Split — frozen: TRAIN = [W0, 2022-06-30], TEST = (2022-06-30, 2026-08-28].**
Justification, written before any number: (i) 2022-06-30 is within 8 days of the exact midpoint
of the primary window, so the two halves have near-equal length (~4.2 yr each); (ii) it is a
fiscal quarter end, so no announcement cohort is split across the boundary; (iii) it places the
whole of **2020 and 2021** — the regime that carried the excess of every VN result this lab has
produced (`vn-flow-fundamental` E1: B3 +14.0% → +6.3% ex-2020&21; `vn-quality-value-overlay`
ex-2020&21 −5.7%/yr) — inside TRAIN, so TEST is a regime on which no VN claim has ever been
blessed. The harness asserts the three dates and aborts on drift.

**4e. Common evaluation window.** Every book, benchmark and null is re-based to
`[first session the primary book is invested, 2026-08-28]`; TRAIN/TEST are slices of it.

**4f. Secondary era (declared, prior = "delayed and weak").** Fiscal periods before 2018Q1 have
no `publish_date`, so the statutory lag gives **every firm the same effective date within a
quarter** — the event has no cross-sectional timing and the object is a quarterly-rebalanced
SUE factor, not an event study. It is run 2009→2018 as **S7** and reported; it can never be
selected as the primary.

## 5. SIGNALS — FROZEN LIST OF FOUR (formula strings are the contract with QA)

All four are computed per (symbol, fiscal period) on a **complete quarterly grid** (a missing
quarter becomes a NaN row and never silently shifts the seasonal difference — the classic way a
SUE study fabricates news). Profit `X_q` = `net_profit_after_tax_of_parent_company`, falling
back to `net_profit_after_tax` when the parent line is absent (identical rule to
`vnff_data.derive_fundamentals`).

```
S1  sue    = (X_q - X_{q-4}) / sd({ d_{q-1} .. d_{q-8} })      d_q = X_q - X_{q-4}
             sd over STRICTLY PRIOR quarters, >= 6 of 8 finite, sd > 0 required   LONG = HIGH
S2  rsue   = same construction on net_sales (banks have none -> NaN -> excluded)  LONG = HIGH
S3  car3   = sum over sessions {t-2, t-1, t} of ( ret_i - ret_VNINDEX )           LONG = HIGH
             the announcement window [-1, +1] anchored at the publication session
S4  early  = -( lag_days - median lag_days of the SAME fiscal quarter number in the
                PREVIOUS calendar year, over pool-member events )                  LONG = HIGH
             lag_days = E - period_end
```

**S3 is also the campaign's declared price-baseline reference** (§11-A4): it is a pure price
variable measured in the announcement window. If S3 works and S1 does not, the effect is price,
not earnings information.

**Ranking cohort (frozen, PIT-clean).** At session `t` an event is ranked against
`ref(t)` = every qualifying pool event `e'` with `t_{e'} ∈ (t − 365 calendar days, t]`, using
`rank_pct` (pandas average method) of the same signal. `|ref(t)| ≥ 50` is required, else the
event is skipped. Rationale, frozen: ranking against *the current quarter's announcers so far*
makes the first reporter of a season rank 1.0 by construction and the cohort unstable at n=1-5;
a trailing four-quarter cohort is always ≥ 200 events, is fully public at `t`, and self-
normalises across seasons. The current-quarter-so-far cohort runs as sensitivity cell **S3c**.

**Legs.** LONG = `rank_pct ≥ 0.80`. MIRROR = `rank_pct ≤ 0.20`, **reported for symmetry only —
the owner cannot short and no mirror number is ever a recommendation.**

**Holds.** `H = 60` sessions (primary) and `H = 20` sessions (secondary). A position is closed
at the earlier of `t + H` and the symbol's next qualifying event.

## 6. BOOK CONSTRUCTION (event time → calendar time; frozen)

1. **Cadence = WEEKLY**: rebalance dates = the last session of each ISO week (inherited
   `vn_factors._rebal_dates(cal, "W")`). At rebalance `d`, the target set is every pool symbol
   with an active qualifying event; equal weight; fill at the close of `d+1` (`lag = 1`).
   *Why weekly and not daily, decided before any number:* a daily target set forces the
   simulator to re-equalise a ~20-name book every session, which costs roughly 0.9%/yr of pure
   drift-rebalancing that has nothing to do with the hypothesis; a retail owner rebalances
   weekly, not daily; and the extra 0-4 sessions of entry delay is **conservative** for a drift
   claim. **Daily cadence runs as a declared cell (§10 S1)** so the front-loading question is
   answered, and the cadence-free event-time CAR profile (§11-Q3) is reported regardless.
2. **Cash gaps.** If a rebalance has an empty target set the book liquidates and holds cash.
   Implementation: the inherited `vn_sim.simulate` cannot express "go to cash", so the harness
   runs it **unmodified** over each maximal run of consecutive non-empty rebalance dates
   (an "episode") and chains the equity curves, charging `cost_sell` on the whole book at each
   episode end and letting `simulate` charge `cost_buy` at each episode start. This is
   *more* expensive than a continuous book, never less. Measured pre-freeze: with the top-100
   pool and H=60 there are **zero** sessions with no announcer active, so gaps are expected to
   be rare; the count is reported.
3. **Primary money book = `L1c`**: unallocated capital (cash inside an episode is unavoidable
   only through blocked buys; between episodes it is the whole book) earns the **VN-Index total
   return** instead of 0. Rationale: comparing a partly-invested book with a fully-invested
   benchmark is not a like-for-like money test, and the owner's account would hold an index ETF
   with idle cash. **`L1` (idle capital in true cash) is reported beside it in every table**;
   BAR-B is scored on `L1c` and the `L1` figures are stated so the reader can score it the
   other way.
4. **Mirror book** `M1`: identical machinery on the bottom quintile.
5. **Null / zero-line** (rule 7g): `N` = 50 seeds; at each rebalance the null holds the **same
   number of names**, drawn at random from the **event-active set of that same rebalance** —
   i.e. from names that announced in the same window. This, not 0 and not the index, is the
   zero line for BAR-A. `Z1` = equal weight of the entire event-active set (the announcer
   basket), same frictions, reported alongside.
6. **Money benchmarks**: `BM1` = VNINDEX price return + `0.015/252` per session (≈ an
   E1VFVN30 total return; the 1.5%/yr constant is inherited from `vn-etf-overlay`'s measured
   +0.98%/yr drift after a ~0.65%/yr fee), minus one entry cost. `BM2` = actual **E1VFVN30**
   buy-and-hold (covers the whole primary window), minus one entry cost.

## 7. FRICTIONS (inherited bit-identical) AND THE FRICTION-HELPS BRACKET

**7a.** `Frictions(lag=1, min_hold=<T+3 before 2022-08-29 else T+2, via run_factors.hold_array>,
limits=True, retry=3)`.

| bracket | buy | sell | round trip |
|---|---|---|---|
| cheap25 | 0.100% | 0.150% | 25bps |
| **base35 (PRIMARY)** | **0.125%** | **0.225%** | **35bps** |
| exp50 | 0.200% | 0.300% | 50bps |
| x2_70 | 0.250% | 0.450% | 70bps |

The sell side always carries the 0.1% statutory transfer tax.

**7b. Price limits are modelled honestly and in the direction that hurts.** A name that closed
limit-UP cannot be bought that session (the simulator retries on the next 2 sessions, then
abandons); a name that closed limit-DOWN cannot be sold. The count of blocked entries and
blocked exits is reported.

**7c. Rule 7i — friction that makes the book look BETTER must be bracketed.** Two frictions here
can flatter the result: (i) the limit-UP block, which stops the book buying the hottest
announcer; (ii) the weekly cadence + T+2, which delay entry past any day-0/+1 reversal.
Declared bracket, all run and reported:
- `limits=False` (buy the limit-up name anyway at that close) — the **upper** bound on what the
  block is worth;
- entry-price bracket **LOW / OPEN / CLOSE** on the actual fill days, implemented as a measured
  cost-equivalent: the harness computes the mean `(open/close − 1)`, `(low/close − 1)` and
  `(high/close − 1)` across the names actually bought, converts each to bps, and re-runs the
  book with `cost_buy` shifted by that amount. Declared approximation (the simulator fills at
  the close by construction); the three cells are reported as a bracket and the **lower end is
  the one that must stay positive** for any BAR-A claim;
- execution delay `+0` (fill at the close of `t` itself — a *cheat* probe, must be better) and
  `+1` extra session (must degrade gracefully).

## 8. BAR-A — "TRANSFERS AS SIGNAL" (scored mechanically on S1, H=60, LONG, base35)

| # | criterion | threshold |
|---|---|---|
| **A1** | information, both halves | mean-daily-annualised excess of the book over the **50-seed matched null** > 0 in TRAIN **and** TEST. **Dead zone (rule 7e):** if `|TRAIN excess| < 0.5 × sd(null TRAIN excess)` the half is recorded `TRAIN-INCONCLUSIVE` and A1 fails (a knife-edge is not a pass) |
| **A2** | cost | at **x2_70**, TEST excess over the null still > 0 |
| **A3** | tail (rule 7g) | crash-strip (drop the 20 best excess days) read against the **crash-stripped null**: `z = (stripped excess − mean stripped null) / sd ≥ 0` |
| **A4** | not price in disguise (G2(g)) | a **matched-count pure-price book** — same events, same cohort, same H, same cadence, ranked on `mom20 = market-adjusted return over the 20 sessions ending at t` — reproduces **< 70%** of the S1 long-minus-mirror TEST gap. `car3` (S3) is reported the same way |

**BAR-A = 4/4.**

## 9. BAR-B — "IS IT A BOOK" (scored on `L1c` versus `BM1`, net base35)

| # | criterion | threshold |
|---|---|---|
| **B1** | money, both halves | `CAGR(L1c) > CAGR(BM1)` in TRAIN **and** TEST |
| **B2** | risk, both halves | `maxDD(L1c) ≤ maxDD(BM1)` (less negative) in TRAIN **and** TEST |
| **B3** | regime | mean-daily-annualised excess of `L1c` over `BM1` on the **FULL** window excluding calendar 2020 and 2021 > 0 |
| **B4** | DSR (rule 7j) | `DSR > 0.95` on the daily `L1c − BM1` excess over TEST at **n_trials = 16**; n = 4 and n = 23 reported alongside |

**BAR-B = 4/4.**

### 9a. VERDICT RULE (frozen; vocabulary from ARCHITECTURE §E only)

- **`TRANSFERS-AS-SIGNAL`** ⟺ BAR-A 4/4. (By §0c-1 this is the **ceiling** of this campaign;
  `PROMISING` is not available even at BAR-A 4/4 + BAR-B 4/4, and a 4/4+4/4 outcome is reported
  as `TRANSFERS-AS-SIGNAL` + an explicit note that the money bar also cleared.)
- **`PARKED`** ⟺ BAR-A 3/4 where the missing criterion is **A2** (cost) or **A3** (tail) — real
  information that today's frictions eat, with a revival trigger stated in FINDINGS.
- **`FORWARD-ONLY`** ⟺ the effect exists but only inside a window that cannot be re-tested with
  the data that exists (e.g. it lives entirely in one announcement season type).
- **`KILL`** otherwise, **with a kill-type**: `1` zero-info/sign-flip · `2` killed by
  cost/fill · `3` killed by the tail · `4` redundant with price/momentum (A4 fires) ·
  `5` self-gating.
- **`INCONCLUSIVE-POWER`** is available only as a data failure: median top-quintile active-name
  count < 5, or > 25% of rebalances below 5 names.

Selection from the sensitivity grid is **forbidden**: the primary look is the verdict.

## 10. DECLARED SENSITIVITY GRID (run in full, reported in full, **never selected from**)

| # | axis | cells |
|---|---|---|
| S1 | cadence | **weekly** · daily |
| S2 | pool | **top-100** · top-200 · ADV ≥ 5e9 VND |
| S3 | ranking cohort | **trailing 365d** · current-quarter-so-far (min 20 announcers) |
| S4 | surprise scaling | **σ of prior 8 seasonal diffs** · `Δprofit / avg total assets` (`sue_ta`) |
| S5 | quarter | **all four** · exclude Q2 (the late-anchor quarter, §0c-2) · per-quarter breakdown |
| S6 | PIT rule | **publish_date era** · statutory lag applied to every period in the same window |
| S7 | era | primary 2018→2026 · **secondary** 2009→2018 statutory-lag quarterly replication |
| S8 | universe restriction | all model types · non-financial only (`model_type ∈ {1,2,3}`) |
| S9 | hold | **H=60** · H=20 |
| S10 | cost | 25 / **35** / 50 / 70 bps |
| S11 | execution | fill at close of `t+1` (**primary**) · `+1` extra session · `+0` cheat probe · `limits=False` · LOW/OPEN/CLOSE entry-price bracket |
| S12 | cash policy | **`L1c` index-parked** · `L1` true cash |
| S13 | concentration | full pool · drop the 5 most-frequently-held names |

## 11. BATTERY / DIAGNOSTICS (downgrade-only; may lower a verdict, never raise it)

- **Q3 event-time CAR profile** (the cadence-free core evidence): mean market-adjusted
  cumulative abnormal return by surprise quintile, event day 0 → +90, and the split into
  [0,+1] (unreachable, price-limit-capped) versus [+2,+60] (reachable). Reported with the count
  of events whose day-0 session was limit-locked.
- **B2 per-year and per-quarter** returns of every cell versus BM1; count of positive years.
- **B3 year-strip**: FULL excess, ex-2021, ex-2020&21.
- **C4 controls**: rank-OLS residual of S1 within each trailing cohort on
  `{mom126, mom20, log mcap, vol126, foreign net_val 20d / ADV}` — jointly and one at a time;
  retention of the raw excess is reported. Rank-corr of S1 with each control.
- **B6 exposure profile**: median/percentile active names, share of sessions with ≥5 names, time
  in market, number of episodes and cash days, turnover ×/yr, cost paid %/yr, blocked buys and
  sells, forced liquidations.
- **B7 concentration**: most-held names in TEST; drop-5 re-run.
- **B8 capacity**: ADV ≥ 5e9 VND cell (the `vn-quality-value-overlay` killer).
- **B9 simulator QA**: `oracle(+21d)` must reach P&L and decay monotonically with lag; the
  same-close cheat fill (`lag=0`) must beat the honest book; cost monotonicity
  25 ≥ 35 ≥ 50 ≥ 70.
- **B10 mirror symmetry**: is the bottom-quintile leg the mirror image (evidence of a
  mechanism) or is only one side alive (evidence of luck)?
- **B11 model-type composition** of the long leg versus the pool (banks/brokers/insurers vs
  non-financials — the only sector proxy this store carries; no sector table exists).

## 12. MULTIPLICITY BUDGET (rule 7j — declared before the run)

Independent looks, counted by SIGNAL or UNIVERSE (nesting stated explicitly):

- **4 signals × 2 holds × 2 legs = 16** — the frozen bar. Nesting: the two legs of one signal
  are the same ranking read from opposite ends (not independent draws), and H=20 is nested in
  H=60's event set; both are counted anyway, because counting them is conservative.
- **+7 cells that change signal or universe**: top-200, ADV≥5e9, current-quarter cohort,
  `sue_ta` scaling, exclude-Q2, statutory-lag-for-all, non-financial-only. → **23**.
- **Not counted** (they change execution or cost, not the signal or the universe): daily
  cadence, the four cost cells, the delay and `limits=False` cells, the entry-price bracket,
  the two cash policies, drop-5, and the pre-2018 secondary era (a different window, reported
  as replication, never as a trial for the primary).

DSR reported at **n = 4** (the narrow reading: four signals at the primary hold and leg),
**n = 16** (the bar), **n = 23** (full declared lineage).

## 13. EXPECTED FAILURE MODES (written before the run so they cannot be rationalised after)

1. **The reachable drift is zero.** The whole adjustment happens in the limit-capped [0,+1]
   window and a T+2 buyer entering at the next weekly close gets nothing. → excess ≈ null →
   **KILL type 1** (or **2** if gross is positive and the 35-70bps bracket eats it).
2. **S3 lives and S1 dies.** The announcement *return* predicts and the announcement *number*
   does not → the effect is price continuation, A4 fires → **KILL type 4**, and it joins
   "VN continues" in the graveyard for the sixth time.
3. **2020-21 carries it.** TEST is clean of those years by construction, so this failure shows
   up as TRAIN alive / TEST dead → **KILL type 1** (regime, not information).
4. **Turnover.** ~4 replacements/yr plus weekly re-equalisation; if the gross gap is under
   ~2%/yr it dies at 35bps and certainly at 70 → **KILL type 2**, echoing flow-surprise A3.
5. **The tail.** A handful of limit-up runners after good news carry the book; crash-strip
   against the stripped null kills it → **KILL type 3**.
6. **Power.** Fewer than 5 names for more than a quarter of rebalances → **INCONCLUSIVE-POWER**.
7. **It "works" and I cannot trust it**, because restatement survivorship (§0c-1) is exactly
   the bias that manufactures earnings surprises after the fact. Ceiling stays
   `TRANSFERS-AS-SIGNAL`.

## 14. PRE-FREEZE DISCLOSURE (everything I looked at and every number I computed before freezing)

1. **Read in full**: `team/sessions/2026-09-03-vn-pivot-handoff.md`; `alpha-lab/ARCHITECTURE.md`,
   `PREREG-CHECKLIST.md`, `DATA.md`, `registry/ALPHA-INDEX.md` (head), `registry/GRAVEYARD.md`;
   `vn-flow-fundamental-2026-09/{FINDINGS.md, DISCLOSURES.md, vnff_data.py, vnff_signals.py}`;
   `vn-quality-value-overlay-2026-09/{PREREG.md, qvo_lib.py, harness.py}`;
   `vn-graveyard-transfer-2026-09/{vn_store.py, gy_factors.py (helpers)}`;
   `opus5-sweep-2026-08/vn-factors/{vn_factors.py, vn_sim.py, run_factors.py (head)}`;
   `hlbot/backtest/deflated_sharpe.py` (head). I therefore know the parent campaigns' results
   for B/M, GP/A, accruals, F-score and foreign flow. **None of those signals is used here.**
2. **Computed before the freeze — counts and dates only, no signal→return relation of any kind:**
   (a) the price panel build (closes, returns, turnover, limit flags — the numbers quoted in
   §3); (b) the distribution of `publish_date − period_end` by fiscal quarter and the
   `publish` vs `created` comparison (§0c-2); (c) publish-date coverage by exchange (§4b);
   (d) the event table and the count of pool events with a finite S1 for top-100 and top-200,
   and the resulting active-name counts (§4a). **No rank was correlated with a return, no
   portfolio was simulated, no P&L, no excess, no Sharpe, no CAR was computed.**
3. This campaign makes no network call, writes nothing to `data_store/`, `configs/`, `hlbot/`,
   and commits nothing.
4. Progress is written to `DISCLOSURES.md` at three checkpoints (freeze / TEST complete /
   diagnostics complete), and the harness writes `results.csv` + `verdict.json` itself, so the
   campaign survives the researcher dying mid-run (precedent: `vn-flow-fundamental`).

## 15. WHAT THIS CAMPAIGN CANNOT CLAIM, WHATEVER THE NUMBERS SAY

- Not engine-validated (no Tier-2 — `run_from_config` has no VN instrument), not forward-paper,
  not a recommendation to buy or sell anything.
- Not free of restatement look-ahead (§0c-1) — the single reason `PROMISING` is unavailable.
- Not a test of the *unaudited* Q2 announcement (§0c-2).
- Not a short strategy: the mirror leg is arithmetic, not advice.
- n ≈ 33 announcement seasons in the primary window; the per-quarter cells are n ≈ 8 each.
- The last available session is 2026-08-28; anyone acting on §11's current-state list must
  re-check the tape.

---

**FROZEN. The sha256 of this file is recorded in `PREREG.sha256` before `harness.py` exists.**
