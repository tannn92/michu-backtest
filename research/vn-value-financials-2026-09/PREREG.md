# PREREG — `vn-value-financials-2026-09`

**Do CHEAP Vietnamese financials — banks, brokers, insurers bought on high book-to-market —
outperform expensive ones inside their own sector, and is what is left after removing the
sector bet something a retail spot account could have held?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-05. Stage: **Tier-1 / STAGE 1**.*
*This document is FROZEN (sha256 in `PREREG.sha256`) BEFORE any signal→return number of this*
*campaign exists. Everything below is a commitment; any deviation is a DISCLOSURE, not an edit.*
*michu has **no VN venue**. Nothing here authorises a config, capital, a paper track or a live*
*change. It is information for the owner's personal manual brokerage account only.*

*This is declared by the PM to be the **last VN stock-picking campaign of the lane** (17
campaigns, 0 books). The job is a clean final answer, not a rescue. The PM's stated prior is
LOW-MEDIUM and I am not asked to beat it.*

---

## 0. PROVENANCE, THE LEAD, AND THE THREE THINGS THAT MAKE THIS AWKWARD

### 0a. Where the ingredients come from

| Ingredient | Source campaign | Status there |
|---|---|---|
| `bm = owners_equity / (shares × close)`, the PIT publication clock (`publish_date` 2018Q1+, else statutory lag Q1-3 +45d / Q4 +90d), TTM convention, `shares = paid_in_capital / 10,000` | **`vn-flow-fundamental-2026-09`** (`vnff_data.py`, `vnff_signals.py`) — IMPORTED, not re-implemented | B3 B/M on NON-financials: BAR-A 4/4, book fails → TRANSFERS-AS-SIGNAL |
| VN panel builder (per-exchange limit bands, FILLED sessions, survivorship-free), null / crash-strip / oracle machinery | `vn-graveyard-transfer-2026-09` (`vn_store.py`, `gy_factors.py`) | incumbent |
| `vn_sim.simulate` long-only simulator, `Frictions`, T+3→T+2 hold array, PIT top-N universe, `split_dates` | `opus5-sweep-2026-08/vn-factors` | incumbent |
| Rank-residualisation `residualize`, control set (mom, lowvol, attention) | `vn-flow-fundamental-2026-09` (`vnff_signals.py`) | incumbent |
| The LEAD itself | **`vn-composite-bookdd-2026-09` §5 (Arm B)** | Arm B "financials kept, B/M-scored": TEST +27.45%/yr, ex-2020&21 −0.13%, crash-strip z +5.52, DSR 0.58 @n=20, **but TRAIN −2.77pp vs index**; fin-only leg TEST +36.18% / ex-2020&21 +3.65%; a 3-name bank-only book TEST +45.27% / TRAIN +3.71% |

**This campaign is that campaign's own written resurrection line**, verbatim from its
GRAVEYARD row: *"còn `vn-value-financials` PREREG riêng"* — prior recorded there as
**trung bình-thấp** (medium-low).

### 0b. THE AWKWARD PART — declared at the top, before any number

**(i) I have already seen the lead's headline numbers.** The three numbers in the table above
are known to me. They were produced on a **different object** (a 3-signal composite scored on
a pool that keeps financials, whose long leg was 44-45% financial by 2023-26; and a bank-only
top-quintile book with a median of **three** names). This campaign builds a **different and
narrower object** — a pool that is financials ONLY, scored on B/M ALONE, tercile not quintile —
so the TEST half is not out-of-sample in the strict sense: **I know the direction I expect.**
Mitigation, frozen: (a) the verdict is decided by BAR-A, which is scored against a null drawn
from the same pool, not against zero; (b) TRAIN 2013→2019-10 is the half that has never been
run in this form and it carries equal weight in every bar; (c) no cell may be selected after
the fact — the full grid of §10 is reported whatever it says.

**(ii) The pool barely exists before 2018, and I measured that BEFORE freezing.** §3b is a
pool-COUNT table (no signal, no return). It is the single most important fact in this file and
it changed the frozen specification: with the brief's `min_pool = 20`, **47% of quarters from
2013 would be skipped and TRAIN would keep 3 of 27 quarters** — the frozen
`>25% skipped → INCONCLUSIVE-POWER` rule would fire before a single return existed. The
primary is therefore frozen at **`min_pool = 12`** (§4b) and `min_pool = 20` is kept as a
declared liquidity arm. This is the "decide and freeze" the brief delegated; it is disclosed
in §14 as a pre-freeze look.

**(iii) A tercile of a 12-name pool is FOUR names.** In TRAIN the book is 4-8 names wide; in
TEST 7-13. A 4-name book is not a portfolio, it is a bet. The concentration test (§11 B-5) and
expected failure mode §13-4 are written accordingly, and BAR-B's money claims must be read
with that in mind whatever they say.

### 0c. GRAVEYARD-CHECK (mandatory, `ARCHITECTURE.md` §A)

| Nearest corpse | Why this is not the same look |
|---|---|
| **B/M value (B3) on VN non-financials** — PARKED-PROMISING, TRANSFERS-AS-SIGNAL | Same formula, **disjoint universe** (that pool EXCLUDES financials by construction: banks have no `net_sales`/`gross_profit`, so every composite look declared a non-financial pool). This is the untested complement, not a re-run. |
| **Composite BCTC as a BOOK** — hướng ĐÓNG (0/N twice: `vn-quality-value-overlay`, `vn-composite-bookdd`) | Those closed *"composite (3 signals, cross-sector) as a standalone or risk-controlled book"*. This is **one signal inside one sector with a sector benchmark**, which neither tested: both scored against VN-Index and an all-sector EW pool, so a sector bet and a selection edge were never separated. §8 exists precisely because that separation was never made. |
| **BAB / low-beta on VN stocks** — KILL type 1 | Beta is not B/M; but banks are the highest-beta corner of VN, so "cheap financials" could be a beta bet in disguise. Controlled: mirror leg, vol126 residualisation, and the sector benchmark BM-F absorb sector beta by construction. |
| **Amihud / attention on VN** — KILL type 4 (volatility in disguise) | Value is not liquidity; but a small-cap tilt inside the pool is exactly failure mode §13-2. Controlled by log-mcap residualisation + the ADV-floor capacity arm. |
| **"VN continues" ×7** (dump-continues, PEAD, timeliness, index-add): every VN corpse so far has been momentum in disguise | This is the exact reason G2(g) (§11 B-4) is a BAR-A criterion, not a diagnostic. A price-only book of matched size must NOT reproduce ≥70% of the spread. |
| **vn-earnings-timeliness** — KILL 4 (a calendar book) | 7l does not bind: B/M is not an event variable; its within-cell dispersion is the whole cross-section on every rebalance date. Reported anyway (§11 B-19) as a one-line check. |

---

## 1. QUESTIONS (frozen)

- **Q1 (BAR-A, the primary question).** Inside the PIT-liquid VN financial pool, does a
  top-tercile B/M book beat a **random draw of the same size from the same pool on the same
  dates** — in both halves, outside the dead zone, after controls, and not reproduced by a
  price-only variable?
- **Q2 (BAR-B).** Is the resulting book something a retail spot account could have held:
  does it beat the EW financial pool **and** the VN-Index in money in both halves, at no worse
  drawdown than the index, with 2020-21 removed, at DSR > 0.95?
- **Q3 (the centrepiece).** **How much of anything found is the SECTOR and how much is the
  SELECTION?** Frozen arithmetic in §8.
- **Q4.** Is "cheap" here "cheap for a reason"? Does the cheapest tercile sit in the
  high-provision / low-ROE corner, and does V2 (B/M residualised on ROE) survive where V1 does?
- **Q5.** Is it a size / state-ownership tilt (VCB-BID-CTG expensive, small private banks cheap)?
- **Q6.** Does the answer depend on 2020-21, or on the 2023-25 bank re-rating? Both are stripped.

## 2. MECHANISM (Foundation-Analyst field — required before running)

**The claim.** Vietnamese bank equity is dominated by a credit cycle with a long provisioning
tail. Book value is written down (or under-marked) at the trough — the VAMC era 2012-2016 left
special bonds and restructured loans on balance sheets at values the market discounted heavily
— so P/B compresses on names whose book is *believed* to be overstated. If provisioning
normalises and the written-down book is realised, price re-rates to book and the cheap names
outperform. That is a **risk-premium / mispricing hybrid**: investors demand a discount for
opaque asset quality, and are paid for bearing it when the cycle turns.

**Why it may be nothing (written before the run).**
1. *One regime, one episode.* VN banks de-rated 2012-2018 and re-rated 2019-2026. A B/M sort
   inside a single sector during a single re-rating is one observation dressed as a factor.
   **TRAIN 2013-2019 must carry it** or the honest ceiling is FORWARD-ONLY.
2. *Cheap for a reason.* If the cheap tercile is the distressed tercile, the "premium" is
   compensation actually paid out in dilution and write-offs — visible as a negative mirror
   that is *not* symmetric, and as a ROE/provision tilt (Q4).
3. *Size / SOE.* The three state banks are structurally expensive (scarce free float, index
   demand). "Cheap financial" may simply mean "small private bank", which is the size factor.
4. *Sector beta.* Owning financials at all is a different bet from picking inside them; the
   lane has never separated the two (§8).
5. *Nothing left after costs at 4-13 names.* A pool this small cannot support a book.

## 3. DATA

### 3a. Sources (all existing; **no new collection in this campaign**)

| Store | Path | Use |
|---|---|---|
| VN daily prices | `data_store/stock_vn/<SYM>/1d/*.parquet` (SSI base + VCI patch, 2004→2026-08-28) | panel, universe, simulator |
| VN quarterly financials | `data_store/stock_vn_alt/financials/<SYM>/{balance,income,cashflow}.parquet` | `owners_equity`, `npat`, and the **bank-form items** `total_operating_income` (421701), `interest_income` (421900), `provision_for_credit_risk` (422900) |
| PIT index membership | `data_store/stock_vn/_meta/index_membership_snapshots.csv` | **BM-L**: the PIT VNFINLEAD basket, 16 snapshots 2019-11-18 → 2026-08-03 (11-24 members) |
| ETF price | `data_store/stock_vn/FUESSVFL` (SSIAM VNFIN LEAD, 2020-03-18 →, 1,606 sessions) | **BM-L2**: the tradable sector benchmark |

**Sector codes (DATA.md §2c).** `model_type` differs BY STATEMENT for the same firm (a bank is
101 on the balance sheet, 102 on the income statement, 103 on the cash flow), and
`vnff_data.read_financials` prefers income → balance → cashflow, so all three codes are in each
bucket: **BANK {101,102,103}, BROKER {89,90,91}, INSURER {411,412,413}**. `is_fin` is read
POSITIVELY from this PIT model_type — never as `~is_nonfin`, whose complement also contains
every symbol with a missing model_type. `owners_equity` (14000), **never** `total_equity`
(14400 = total funding = total assets).

**Declared panel deviation.** The price store was refreshed 2026-09-05 and now carries VNINDEX
to 2026-09-04 while every equity still ends 2026-08-28 (the `hlbot.vn` signal tool refreshes the
index alone). `vn_store.build_panel` takes the session calendar FROM VNINDEX, so the calendar is
**clipped at `CAL_END = 2026-08-28`** (`vvf_data.build_panel`), the last bar every previous VN
campaign used. 2 index-only sessions are dropped.

### 3a-bis. DATA GATE (the TEST refuses to run below these)

| check | want |
|---|---|
| price-store symbol dirs | ≥ 1,400 |
| panel symbols / sessions | ≥ 1,500 / ≥ 5,500 |
| panel last session | **== 2026-08-28** |
| VNINDEX bars / first bar / last bar | ≥ 5,000 · **≤ 2004-12-31** (the 2026-09-05 repair) · == 2026-08-28 |
| financials symbol dirs | **≥ 1,350** |
| financial names in the pool at the first 2013 rebalance | **≥ 12** |
| FILLED share of stock-days | in [15%, 25%] |
| price-limit lock UP / DOWN share | both in [1%, 2%] |

### 3b. POOL COUNT — measured BEFORE the freeze, no signal→return number (disclosed §14)

Financial names inside the quarterly PIT top-N with finite B/M > 0:

| | quarters 2013+ | median | first quarter ≥ 20 | kept @min 12 | kept @min 20 |
|---|---|---|---|---|---|
| top-100 | 55 | 16 | 2021-03-31 | — | 40% |
| **top-150 (frozen)** | 55 | **21** | 2018-09-28 | **93%** (TRAIN 85%, TEST 100%) | 53% (**TRAIN 11%**) |
| top-200 | 55 | 22 | 2018-03-30 | — | 58% |

TRAIN quarter-by-quarter (top-150): 2013: 13, 9, —, 12 · 2014: 16, 18, 17, 17 · 2015: 13, 15,
18, 14 · 2016: 13, 13, 14, 9 · 2017: 11, 16, 17, 15 · 2018: 19, 17, **20**, 18 · 2019: 21, 22, 19.
Three quarters in 2011-2013 have **no universe at all** (fewer than 50 names in the whole market
clear the 1 tỷ VND median-turnover floor) — a liquidity fact of the post-2011 VN bear market,
not a bug. **There were 9-19 liquid listed financials in Vietnam before 2018.** Whatever the
returns say, that number caps what this campaign can claim.

## 4. UNIVERSE, POOL, SPLIT, WINDOW

### 4a. Universe (inherited verbatim)
`vn_factors.eligibility(hist=252)`: a real price, ≥ 90% of 252 sessions of history, 60-session
**median turnover ≥ 1 tỷ VND**, close ≥ 1,000 VND. Then `universe_at(top_n=150)` on the last
session of each calendar quarter; a rebalance with < 50 eligible names in the whole market is
skipped by the incumbent rule.

### 4b. Pool `P_d` (FROZEN)
`P_d` = { s ∈ top-150 at d : `is_fin[d,s]` (PIT model_type in a financial bucket) AND
`bm[d,s]` finite AND `bm[d,s] > 0` }. **`min_pool = 12`**, decided on §3b before any return;
a quarter with |P_d| < 12 is skipped. Tercile size `k_d = max(round(|P_d|/3), 4)`.
**Liquidity arm (declared, reported in full, never the primary): `min_pool = 20`.**
If skipped quarters exceed **25%** in either half for an arm, that arm is **INCONCLUSIVE-POWER**.

### 4c. Split and window
`vf.split_dates` on the monthly rebalance calendar gives the lab-standard cut. **Asserted:**
`SPLIT_CUT == 2019-10-17`, `SPLIT_END == 2026-08-28`. **TRAIN starts at the book's own first
evaluable session, asserted ≤ 2013-07-01**; TEST = 2019-10-17 → 2026-08-28. Every cell shares
one common window (the first session at which the primary book is invested).

## 5. SIGNALS — FROZEN, THREE, LONG-ONLY TOP TERCILE

Formula strings are the contract with QA and must match the code 1-1.

- **V1 `bm` (PRIMARY).** `bm = owners_equity(PIT latest) / (shares × close_t)`, `shares =
  paid_in_capital / 10,000`; non-positive book → not a value stock → NaN. Imported verbatim
  from `vnff_signals.sig_bm`. **LONG = HIGH.**
- **V2 `bm_resid_roe`.** `roe_ttm = npat_parent_TTM / avg(owners_equity_t, owners_equity_{t−4q})`;
  `V2 = rank-OLS residual of rank(bm) on rank(roe_ttm) within P_d` (`vnff_signals.residualize`).
  "Cheap for its profitability." **LONG = HIGH.**
- **V3 `bm_within_subsector`.** Percentile rank of `bm` computed **within each sub-sector
  separately** (BANK / BROKER / INSURER) among that quarter's pool members; a sub-sector with
  fewer than **4** pool members that quarter is merged into a single `OTHER-FIN` group and
  ranked there. **LONG = HIGH.** Removes the sub-sector mix (banks are structurally cheaper
  than brokers on book).

**Mirror leg** (bottom tercile) is computed and reported for every signal, for symmetry — it is
evidence about the mechanism, never a candidate (VN has no short leg).

## 6. BOOK AND FRICTIONS

Equal-weighted top tercile of `P_d`, **quarterly** rebalance on the PIT-allowed date (the last
session of the quarter; signal reads that close, fill at the next session's close).
`vn_sim.simulate` with `Frictions(lag=1, min_hold=T+3 before 2022-08-29 / T+2 after,
limits=True)` and the frozen cost bracket:

| key | buy | sell | round trip |
|---|---|---|---|
| cheap25 | 0.100% | 0.150% | 25bps |
| **base35 (PRIMARY)** | **0.125%** | **0.225%** | **35bps** (0.1% transfer tax inside the sell leg) |
| exp50 | 0.200% | 0.300% | 50bps |
| x2_70 | 0.250% | 0.450% | 70bps |

Price-limit locks block BUYs into a limit-up name and SELLs out of a limit-down name (retry 3).

## 7. BENCHMARKS AND ZERO-LINES (rules 7g / 7k)

| id | what | why |
|---|---|---|
| **N1** | at **each of the book's own rebalance dates**, draw `k_d` names uniformly without replacement from the **same** `P_d`; same simulator, same frictions; **200 seeds** | the true zero-info line. Turnover-matched **by construction** (same dates, same count, same pool) — rule 7k. The null's realised turnover is reported next to the book's. |
| **BM-F** | EW **all** of `P_d`, quarterly, same simulator/frictions | the SECTOR. BAR-A is scored against this and against N1, never against zero. |
| **BM-I** | VN-Index total return = index + **1.5%/yr** dividend, one entry cost | the retail alternative (rule 7g: zero-line measured on the universe) |
| **BM-L1** | EW book of the **PIT VNFINLEAD basket** (16 snapshots 2019-11-18 → 2026-08-03), same simulator | the real sector index, TEST half only |
| **BM-L2** | hold **FUESSVFL** (SSIAM VNFIN LEAD ETF, 2020-03-18 →) at its traded close | the sector benchmark a retail account can actually buy |
| **N1-strip / crash-strip** | drop the 20 largest daily excess days from the book AND from each null seed; compare stripped-to-stripped | rule 7g — never against 0 |

## 8. SECTOR vs SELECTION — the decomposition, arithmetic frozen before the run

For each half, in annualised money terms:

```
book − BM-I   =   ( BM-F − BM-I )   +   ( book − BM-F )
   total          SECTOR BET           SELECTION
```

- **SECTOR BET** = owning EW liquid VN financials instead of the index. Requires no signal,
  no fundamentals, no rebalancing skill; a retail account replicates it with FUESSVFL.
- **SELECTION** = the only thing this campaign can claim, and the only thing BAR-A scores.

Frozen reading rule: **if SELECTION ≤ 0 in either half, the campaign's answer to Q1 is NO**
regardless of what the total does, and any positive total is attributed to the sector bet —
which is already available, cheaper, in one ETF ticker.

## 9. PASS BARS (frozen; scored mechanically on **V1**, the primary)

**BAR-A — is there information inside the sector?** (all four required)

| # | criterion |
|---|---|
| **A1** | TEST z of (book − BM-F) vs the N1 distribution **≥ 2.0**, AND TRAIN (book − BM-F) **>** N1 TRAIN mean and **outside the dead zone** `|TRAIN_ex − null_mu| ≥ null_sd` (rule 7e; inside it ⇒ `TRAIN-INCONCLUSIVE`) |
| **A2** | after joint residualisation on {log mcap, mom126, mom20, lowvol126, ROE, prov/TOI (banks), SOE dummy}, the residual book keeps **≥ 50%** of the raw TEST excess vs BM-F |
| **A3** | **G2(g)**: the best matched-count PRICE-ONLY book {mom20, mom126, mom252-21, lowvol126} reproduces **< 70%** of the raw TEST excess vs BM-F |
| **A4** | crash-strip (top-20 days removed) of the book ≥ the matched N1 crash-strip: **z ≥ 0** |

A2 and A3 are **not scorable** if the raw TEST excess vs BM-F is ≤ 0 (rule 7k addendum); in that
case they are recorded as `n/s` and count as FAIL.

**BAR-B — is it a book?** (all four required)

| # | criterion |
|---|---|
| **B1** | book CAGR > BM-F **and** > BM-I, **in both halves** |
| **B2** | book maxDD ≤ BM-I maxDD, **in both halves** |
| **B3** | TEST excess vs BM-I > 0 with calendar 2020 **and** 2021 removed |
| **B4** | **DSR > 0.95** on daily excess vs BM-I at the primary budget **n = 16** (§12) |

**Verdict rule (frozen, no discretion):**

| outcome | verdict |
|---|---|
| BAR-A 4/4 **and** BAR-B 4/4 | **PROMISING** (Tier-1; G3/G4 owed) |
| BAR-A 4/4, BAR-B 1-3/4 | **TRANSFERS-AS-SIGNAL** (a filter rule, not a book) |
| BAR-A 3/4 where the sole failure is A2 or A3, TEST excess > 0, TRAIN not in the dead zone | **PARKED** with the stated trigger |
| BAR-A ≤ 2/4 | **KILL** + kill-type |
| any arm TRAIN-INCONCLUSIVE with TEST positive | capped at **FORWARD-ONLY** |
| skipped quarters > 25% in a half | **INCONCLUSIVE-POWER** for that arm |

The verdict is **V1's**. V2/V3 can lower it (mechanism evidence) and can never raise it.

## 10. DECLARED SENSITIVITY GRID (run in full, reported in full, **selected from never**)

tercile (primary) / quintile / top-5-names · rebalance Q (primary) / M / semi-annual ·
pool top-100 / **top-150** / top-200 · min_pool **12** / 15 / 20 · cost cheap25 / **base35** /
exp50 / x2_70 · fill lag 0 / **1** / 2 / 3 · ADV floor ≥ 5 tỷ VND (capacity) · statutory-lag PIT
for every period (no `publish_date`) · sub-books: banks-only, brokers-only, non-bank-financials.

## 11. BATTERY / DIAGNOSTICS (downgrade-only: may lower a verdict, never raise it)

B-1 per-year table (book / BM-F / BM-I) · B-2 ex-2020&21 **and** ex-2023-25 · B-3 residualisation,
each control singly then jointly · B-4 G2(g) price baselines, all four · B-5 concentration:
name-slot census + **drop the 3 most-held names** · B-6 crash-strip vs matched null-strip ·
B-7 DSR at n = 8 / **16** / 37 · B-8 oracle(+21d) decay (simulator can express a signal) ·
B-9 cheat-fill: lag ladder 0/1/2/3 must decay monotonically · B-10 **rule 7i fill bracket**
CLOSE / OPEN / ADVERSE (buy the day's high proxy, sell the day's low proxy; gaps measured on the
book's own target names on its own fill days — a pool-median approximation, declared) ·
B-11 turnover of book vs N1 (rule 7k reporting) · B-12 sub-sector composition of the long leg by
year · B-13 SOE share and median size rank of the book vs the pool · B-14 within the cheapest
tercile, split banks by prov/TOI · B-15 mirror leg · B-16 BM-L1 / BM-L2 · B-17 statutory-lag PIT
arm · B-18 capacity ADV ≥ 5 tỷ · B-19 rule 7l one-liner (within-date dispersion of B/M).

**SOE proxy (frozen list, a LIST not a live cap table, coarse and disclosed):**
`{VCB, CTG, BID, AGR, MBB, LPB, SGB, BVH, BIC, BMI, VNR, MIG, PGI}`.

## 12. MULTIPLICITY BUDGET (rule 7j — declared before the run)

**Independent looks in this campaign = 8**: V1-long, V1-mirror, V2-long, V2-mirror, V3-long,
V3-mirror (signal changes), min_pool-20 liquidity arm and the banks-only sub-book (universe
changes). Everything in §10 is a nested parameter sweep of one of those and is **not** counted.

DSR reported at three budgets: **n = 8** (this campaign alone) · **n = 16 = 8 + 8** (the direct
parent `vn-composite-bookdd`'s declared budget — the **primary bar**) · **n = 37 = 8 + 29** (the
full VN fundamental lineage budget the parent itself used).

## 13. EXPECTED FAILURE MODES (written before the run, so they cannot be rationalised after)

1. **One episode.** SELECTION is ≈ 0 or negative in TRAIN 2013-2019 and everything sits in
   2019→2026; ex-2023-25 removes most of the TEST lift. → KILL type 4 / FORWARD-ONLY at best.
   *This is the modal outcome and the reason the campaign exists.*
2. **Size / SOE tilt.** Joint residualisation on log-mcap + SOE removes ≥ 50% of the spread; the
   book is systematically the small-private-bank corner. → KILL type 4.
3. **Sector, not selection.** BM-F − BM-I is large and book − BM-F is small: the whole result is
   "own banks", buyable in one ETF ticker. → the §8 reading rule fires; Q1 answer NO.
4. **Four names.** Drop-top-3 halves or reverses the excess; a 4-8 name TRAIN book means one
   name (most likely a broker in 2013-2015 or a bank in 2021) carries everything. → KILL type 3.
5. **Cheap for a reason.** V2 (ROE-residualised) dies where V1 lives ⇒ what is being harvested
   is low profitability, not cheapness; the mirror is asymmetric (expensive names do not lose).
6. **VN continues, again.** G2(g) ≥ 70% — a price-only book reproduces it, for the 8th time in
   this lane. → KILL type 4.
7. **Costs / fill.** Turnover is low here (quarterly, ~8 names), so the 7i bracket, not the cost
   ladder, is the likely killer: a ±3.5% VN daily range against 4-8 names on 4 fill days a year.
8. **No power.** Even at `min_pool = 12`, TRAIN keeps 23 of 27 quarters and the pool median is
   13-18 names — the honest answer may be that the question is not answerable on VN data.

## 14. PRE-FREEZE DISCLOSURE (everything I looked at before this file was frozen)

1. The lead's headline numbers (`vn-composite-bookdd` §5 Arm B table) — §0b(i).
2. The **pool-count table** of §3b, in full, for top-100/150/200 and min_pool 10/12/15/20,
   including the per-quarter TRAIN counts. **No signal→return number of any kind.** This is what
   set `min_pool = 12` and the top-150 pool; it is the only specification choice this file makes
   with data in hand, and it is made on counts, not returns.
3. Panel shape (1,608 symbols × 5,636 sessions, 20.3% FILLED), VNINDEX span 2004-01-05 →
   2026-09-04 (clipped to 2026-08-28), FUESSVFL span, VNFINLEAD snapshot dates and sizes,
   financials-store column names for banks/brokers/insurers.
4. Every VN row of `ALPHA-INDEX.md` and `GRAVEYARD.md`, and the FINDINGS of the three lineage
   campaigns.

## 15. WHAT THIS CAMPAIGN CANNOT CLAIM, WHATEVER THE NUMBERS SAY

- It cannot promote anything to live or to a paper track: **michu has no VN venue.**
- It cannot claim a *factor*. One sector, one country, one credit cycle, 4-13 names.
- It cannot claim capacity. The ADV arm is a check, not a capacity model; free-float and real
  ETF AUM are still BLOCKED-DATA in this lane.
- It cannot claim the restatement-free book value: the financial store holds the **latest
  restated** statements (disclosed survivorship-of-restatement, no version history exists in any
  free VN source).
- It cannot certify a fill: the 7i bracket is a pool-median approximation on close-fills.
- It cannot re-open "composite BCTC as a book" (closed 0/N twice). A positive result here is a
  claim about **one sector**, and its natural benchmark is FUESSVFL, not the VN-Index.
