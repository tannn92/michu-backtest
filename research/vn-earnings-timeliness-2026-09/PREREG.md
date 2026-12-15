# PREREG — `vn-earnings-timeliness-2026-09`

**Earnings-announcement TIMELINESS on Vietnamese equities: does a retail, long-only, spot
account get paid for buying the firms that report EARLIER than they usually do — or is
"early announcer" just a name for "the middle of January"?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. Stage: **Tier-1 / STAGE 1 DISCOVERY**.*
*This document is FROZEN (sha256 in `PREREG.sha256`) BEFORE any signal→return number of this*
*campaign exists. Everything below is a commitment: a later deviation is a DISCLOSURE, never an edit.*
*michu has **no VN venue**. Nothing here authorises a config, capital, a paper track, or a live*
*change. It is information for the owner's personal manual brokerage account only.*

---

## 0. PROVENANCE, GRAVEYARD-CHECK, AND THE ONE QUESTION THIS CAMPAIGN EXISTS TO ANSWER

### 0a. Where this comes from

`vn-pead-2026-09` (KILL 1+4) ran a 16-cell declared grid. Fifteen cells died. The
sixteenth — **S4 `early`**, "announced sooner than the median firm did for this same fiscal
quarter last year" — was positive over the announcer basket in **both halves and at both
holds**, its mirror was negative in both halves, and at H=20 it made **TEST CAGR +15.64%,
maxDD −26.2%, +3.10pp over VN-Index TR**: the only cell in that entire grid that beat the
index out of sample. It was quarantined, not promoted, for one stated reason: **the calendar
confound was never tested.** Early announcers cluster on specific calendar days (mid-Jan,
mid-Apr, late Jul, mid-Oct), so "buy the early announcers" may be nothing but "buy the market
on those dates". `registry/ALPHA-INDEX.md` row `vn-earnings-timeliness` records it as
**LEAD — QUARANTINED**, confound #1 = the announcement-season calendar.

**This campaign is that control, and nothing else.** Its centrepiece is a zero-line drawn
among the firms that announced on **the same calendar day**, turnover-matched per rule 7k.

### 0b. Ingredients — imported, not re-implemented

| Ingredient | Source | Status there |
|---|---|---|
| VN price panel (1,608 symbols · 5,636 sessions · per-exchange limit bands · FILLED sessions) | `vn-graveyard-transfer-2026-09/vn_store.py` | incumbent |
| Long-only simulator + frictions (lag, T+3→T+2, limit locks, retry), PIT top-100 universe, `metrics`, `yearly_full`, `_rebal_dates` | `opus5-sweep-2026-08/vn-factors` | incumbent |
| Financial-statement reader, the **PIT effective-date rule**, `derive_fundamentals` (ROA, GP/A), `load_foreign`, rank-OLS `residualize` | `vn-flow-fundamental-2026-09` | B/M·GP/A·accruals = TRANSFERS-AS-SIGNAL; foreign flow = KILL |
| Event table, sanity window, trailing-cohort ranking, event→calendar targets, the EPISODE wrapper, `car_matrix`, `resid_in_cohort` | `vn-pead-2026-09` (`pead_data.py`, `pead_lib.py`) | KILL 1+4 |
| **The turnover-matched null** (rule 7k) | `vn-pead-2026-09/null_fix.py` | the rule this campaign is built on |
| `oracle_signal`, `xs_rank_corr` (QA probes) · `deflated_sharpe_ratio` | `vn-graveyard-transfer-2026-09/gy_factors.py` · `hlbot/backtest/deflated_sharpe.py` | incumbent |

The **only** new code is `tim_data.py` (the timeliness features + the profitability control)
and `harness.py`. No new data is fetched; nothing is written to `data_store/`, `configs/`
or `hlbot/`.

### 0c. GRAVEYARD-CHECK (mandatory, ARCHITECTURE §A)

- **PEAD / SUE on VN (KILL 1+4, `vn-pead-2026-09`).** Same event table, same pool, same
  frictions — different variable. PEAD reads the *number* in the report; this reads *when the
  report arrived*. The parent's own finding is the reason: the profit number carries nothing
  through the announcement, while the arrival date was the one cell that lived. The parent's
  kill-type-4 mechanism ("VN continues", the mom20 price control reproducing 116%) is why
  G2(g) is repeated here as a frozen downgrade trigger (§11-G).
- **Six "VN continues" corpses** (momentum/reversal/low-vol, dump-on-volume, down-streak,
  post-crash bounce, post-limit-down bounce, foreign-flow A1 at 445%, PEAD at 116%). Timeliness
  is a *non-price, non-accounting* variable — a date — so the price control is a genuine test
  and not a formality. Frozen: if the matched-count pure-price book reproduces ≥ 70% of the
  long-minus-mirror gap in the half where that gap is positive, **kill-type 4 fires regardless
  of the bar count** (§11-G).
- **Khối ngoại (KILL 4 + regime flip), F-score (KILL 1), flow-surprise (KILL 2 — died of
  15×/yr turnover).** Foreign flow enters only as a control (§11-C). The flow-surprise lesson
  is the direct warning: **this book's hold is 20 sessions, so its turnover is far higher than
  the parent's H=60 book, and the 70bps cell is a BAR-A criterion, not a footnote.**
- **B/M · GP/A · accruals (TRANSFERS-AS-SIGNAL) and composite × overlay (KILL 4+3), composite
  × DD-control (KILL 4+2).** Those are fundamental LEVELS on a quarterly rebalance. This is a
  *date*. **No overlay and no risk-control layer appears in this campaign**: the lab has now
  measured twice that putting an index overlay or a stop on a VN stock basket throws away the
  alpha. Whatever the drawdown is, it is the drawdown.
- **Index-add VN (PARKED-FORWARD).** The nearest cousin: also an event study, also
  calendar-clustered. Its lesson is §12 — count *independent* trials, not nested subsets.
- **Wyckoff S2-SOS on VN (KILL 2+3).** Report money, never R (rule 7h); if a friction makes the
  book look better, bracket it (rule 7i, §7c).
- **MAX-lottery / limit-up-count / Amihud / BAB on VN (KILL).** Price and volatility axes; all
  enter here as controls (§11-C), never as signals.

Nobody in this lab has tested **disclosure timing** on VN. It is the first signal in the VN
lane that is neither a price nor an accounting quantity: it is a *date*, and dates are cheap,
public and — in a market with almost no analyst coverage — plausibly unread.

### 0d. THE AWKWARD PART — declared at the top, before any number

1. **The parent's S4 was NOT firm-relative, and this changes what "replication" means.**
   `vn-pead-2026-09/harness.py` computes `early = −(lag_days − median lag of POOL events with
   the same fiscal quarter number in the previous CALENDAR year)`. That reference is a **pool**
   median, one constant per (announcement year × fiscal quarter) cell — not the firm's own
   history. Consequence, and it is structural rather than empirical: **for two firms announcing
   the same fiscal period on the same calendar day, `lag_days` is identical, so the parent's S4
   is identical too.** The lead that beat the index is therefore, by construction, a function of
   *the announcement date* and nothing else — a calendar variable wearing a firm's name. It is
   replicated here verbatim as a declared cell (`S4_parent`), and the pre-freeze measurement of
   its within-(session × fiscal period) variation is reported in §4e. This campaign's PRIMARY
   signal T1 is the **firm-relative** version the lead was believed to be, and it is the only
   variant that can carry information a same-day null cannot reproduce.
2. **Restatement changes dates too.** The store keeps one version of each report (DATA.md
   §2c-PIT-3): the latest. If a firm restated a quarter, VCI's `publicDate` may be the
   restatement's date rather than the first release's, which makes that firm look **late**.
   Restaters are, on average, worse firms. So the undismissable data bias points the same way
   as in the parent: **toward** a positive result for "early". **Frozen consequence: a NULL
   result here is trustworthy; a POSITIVE result is capped at `TRANSFERS-AS-SIGNAL` /
   `PARKED` — `PROMISING` is NOT available to this campaign whatever the pass-bar says.**
3. **Q2 and Q4 publication dates are the reviewed / audited document.** Measured by the parent
   on 37,927 publish-era symbol-periods: median lag 26d (Q1), **50d (Q2)**, 26d (Q3), 30d (Q4),
   with `publish_date > created_date + 20d` for 60.2% of Q2 rows versus 1.0-1.4% for Q1/Q3.
   The reviewed semi-annual report is due 45 days after H1 end; Q4 is audited. For those two
   quarters the "lag" is partly a *document type*, not a management choice. Handled by declared
   **exclude-Q2** and **exclude-Q4** cells and a per-quarter breakdown of everything (§10, §11-B).
   `created_date` is a bulk-load stamp and is NEVER used.
4. **Announcements cluster into three-to-four weeks per season.** With a 20-session hold the
   book is out of the market for long stretches; the money book therefore parks idle capital in
   the index (`L1c`), and the pure-cash book (`L1`) is reported beside it in every table.
5. **This campaign cannot fix drawdown with an overlay** (§0c). It does not try.

---

## 1. QUESTIONS (frozen)

**Q1 — BAR-A: is there information *about the firm*?** Do the names that announce earlier than
their own history predicts, bought at the close after the report is public and held ~one month,
beat a **turnover-matched random draw from the firms that announced on the SAME CALENDAR DAY**,
in BOTH halves, net of 35bps, after the crash-strip, after the controls, and after an explicit
calendar book is given the chance to reproduce the result?

**Q2 — BAR-B: is it a book?** Does the same book beat VN-Index total return in money in BOTH
halves, with maxDD no worse in both, a positive ex-2020&21 excess, and DSR > 0.95 at the
declared trial count (which charges the parent's 16 looks)?

**Q3 — mechanism: news, habit, or calendar?** Three books that enter on the *same days*:
(a) ranked on the firm's **current** earliness `T1`; (b) ranked on the firm's **previous
year's** earliness `T1_lag1`, which contains no information from the current announcement at
all; (c) the **same-day null**. The ordering of the three names the mechanism:
`a > b ≈ c` = the act of announcing early is news · `a ≈ b > c` = "timely firm" is a firm
characteristic, not news · `a ≈ b ≈ c` = the calendar.

## 2. MECHANISM (Foundation-Analyst field — required before running)

**Why predictability could exist.** Voluntary-disclosure theory says managers release good news
early and delay bad news: the announcement *date* is itself a signal, because a manager sitting
on a bad quarter uses every legal day of the deadline while one sitting on a good quarter has no
reason to wait (Givoly & Palmon 1982; Chambers & Penman 1984; Begley & Fischer 1998;
Kothari, Shu & Wysocki 2009 on the asymmetric withholding of bad news). The effect is a *timing*
signal, orthogonal to the *content* signal (SUE) that the parent already killed — in the
parent's own measurement the two rank-correlate **+0.025**. Vietnam is where this should be
largest: ~85-90% of HOSE volume is retail, sell-side coverage is thin and concentrated in ~30
large caps, there is no borrow and no single-stock short, and nobody publishes an
"earnings calendar surprise" screen. A date is free to observe and requires no model — exactly
the kind of public, non-price, un-modelled information a thin market can leave on the table.

**Why it could be nothing — five concrete ways.**
(a) **Calendar.** "Early" is defined against a seasonal norm, so early announcers arrive in the
first days of each reporting season. If those days are simply good days for the whole market,
the book is a market-timing rule with extra steps. **This is confound #1 and the reason the
zero-line is drawn among same-day announcers.**
(b) **Firm characteristic, not news.** If earliness is a stable firm trait (good systems, clean
books, a big finance department), then the "signal" is a slow quality/size proxy and the
current announcement adds nothing. Q3(b) tests exactly this.
(c) **Size / profitability / state ownership.** Large, profitable, professionally-run firms
report faster. Controls are mandatory (§11-C), and the residual must retain half the excess.
(d) **Survivorship of the timely.** Firms that stop being timely are firms in trouble, and
firms in trouble get suspended or delisted. The price panel keeps delisted series to their last
print, so the book *can* hold a name into its death — but the pool screen (top-100 by turnover)
removes most of them first. Reported, not claimed to be solved.
(e) **Selection.** This is 1 of the parent's 16 declared trials. The honest prior is
**LOW-MEDIUM**, and the DSR budget charges those 16 looks (§12).

## 3. DATA (inherited; no new fetch, no write to `data_store/`)

- **Prices**: `data_store/stock_vn` via `vn_store.build_and_cache`. Measured on this store
  pre-freeze for this campaign: **1,608 symbols · 5,636 sessions · 2004-01-05 → 2026-08-28 ·
  FILLED 20.3% · limit-UP 1.51% / limit-DOWN 1.26% of stock-days · 287/1,608 (18%) series end
  early** — bit-identical to the panel of `vn-pead`, `vn-flow-fundamental`,
  `vn-graveyard-transfer` and `vn-index-add`, so the five VN campaigns are directly comparable.
  Master calendar = VNINDEX sessions; VNINDEX last close 1,832.12 on 2026-08-28.
- **Quarterly financials + publication dates**:
  `data_store/stock_vn_alt/financials/<SYM>/{income,balance,cashflow}` through
  `vnff_data.read_financials`; `publish_date` = VCI `publicDate`, real publication, fiscal
  2018Q1+.
- **Foreign flow** (control only): `data_store/stock_vn_alt/foreign` via `vnff_data.load_foreign`.
- **Index / ETF**: `data_store/stock_vn/{VNINDEX,E1VFVN30}`.
- **State ownership: ABSENT.** No free VN source in this store carries the state-ownership
  share, and none is fetched (§0 forbids new data). The control declared in the brief is
  therefore **not run**; the size + profitability + financial-sector controls stand in for it
  and the gap is stated in FINDINGS. Declared here, before the run, not discovered after.

### 3a. PIT RULE (inherited VERBATIM)

`E = publish_date` (VCI, fiscal 2018Q1+). `created_date` is never used. Per event:

```
E = effective date        a = last session <= E        t = first session > E   (== a+1)
the rank is computed at the CLOSE of t from data through the close of t
the fill is at the close of the session after the next rebalance (lag = 1)
```

Every input to a timeliness value is an announcement from a **previous fiscal year**, and
`tim_data.own_median_lag` asserts each prior's effective date is **strictly earlier** than the
current event's before using it. A prior announcement is used only if it carries a real
`publish_date`: a statutory-lag row has a constant fake lag (45/90 days) and would poison the
firm's own median.

### 3b. Event sanity window (frozen, inherited, data-quality only)

`15 ≤ (E − period_end) ≤ 120` days. Below 15 days a consolidated quarterly report cannot
lawfully or physically exist (the parent measured 2.3% of publish-era rows below 15 days,
including negative lags — data errors); above 120 days the record is a late backfill of a newly
listed firm's history, not an announcement the market traded. Applied identically to every
signal, quarter and cell. **This window is also a floor on how "early" anyone can be measured
to be, and it truncates the left tail of the lag distribution — declared.**

### 3c. Statutory-lag era: NOT RUN, by construction

Before fiscal 2018Q1 there is no `publish_date`, so every firm shares one effective date per
quarter and `lag_days` is a constant. **A timeliness signal has exactly zero information there
by construction**, and running it would produce a meaningless number that a reader might quote.
It is therefore **not run**, and this is stated rather than silently omitted.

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
| primary-window pool events with a finite **T1** | ≥ 2,500 (measured 2,936) |
| median LONG-leg active names at **H=60** over the primary window | ≥ 8 (measured 17) |
| median same-day candidate count on the days the long leg enters | ≥ 2 (measured 8) |
| `W0` (first T1-ranked pool event) | **== 2019-04-18**, asserted |
| split cut / end dates | **2022-06-30 / 2026-08-28**, asserted, abort on drift |

## 4. UNIVERSE, POOL, WINDOW, SPLIT

**4a. PIT liquidity pool (inherited, identical to the parent).** Monthly (last session of each
calendar month), eligible = 252 sessions of history with ≥90% availability, median 60-session
turnover ≥ 1e9 VND, close ≥ 1,000 VND; **top 100 by median turnover**. An event belongs to the
pool if its symbol is in the most recent monthly top-100 as of its signal session `t`.
Top-200 and ADV ≥ 5e9 VND run as declared cells (§10).

**4b. Primary event set.** Pool-member events with `has_publish == True`, inside the §3b sanity
window, with a finite `T1`.

**4c. Primary window.** `W0` = the first session carrying a T1-ranked pool event
(**computed and asserted by the harness, not assumed**; pre-freeze measurement in §4e) through
**2026-08-28**.

**4d. Split — frozen: TRAIN = [W0, 2022-06-30], TEST = (2022-06-30, 2026-08-28].**
The cut and the end are **copied from the parent** so that every number here is directly
comparable with the numbers that produced the lead, and so that TEST is the regime on which no
VN claim in this lab has ever been blessed: all of 2020 and 2021 — the years that carried the
excess of every VN result this lab has produced — sit inside TRAIN. The harness asserts both
dates and aborts on drift. Because T1 needs a prior year of `publish_date` history, `W0` is
about one year later than the parent's 2018-04-19, so TRAIN is the shorter half; a
**balanced-split cell** (the midpoint of this campaign's own window) is declared in §10 as a
reported sensitivity and is **never** the verdict.

**4e. Pre-freeze measurements quoted in this document.** All counts and dates, produced by
`prefreeze.py` before this file was frozen; no return, no rank against a return, no portfolio:
**Panel** (identical to the four incumbent VN campaigns): 1,608 symbols · 5,636 sessions ·
2004-01-05 → 2026-08-28 · FILLED 20.3% · limit-UP 1.51% / limit-DOWN 1.26% · 287/1,608 (18%)
series end early · VNINDEX 5,636 bars, last close 1,832.12 on 2026-08-28.

**Events.** 1,422 financial-statement symbol dirs → 72,811 symbol-periods → 71,264 after the
§3b sanity window, of which **6,241 are in the PIT top-100 pool** and **3,349 are pool events
with a real `publish_date`** (298-407 per calendar year, 2018→2026). `publish_date` coverage on
fiscal-2018+ rows: **HSX 99.4% · HNX 98.8% · UPCOM 90.7% · HSX+HNX 99.1%**.

**Lag by fiscal quarter** (pool, publish era; median / p10 / p90 days after period end):
**Q1 28 / 20 / 35 · Q2 53 / 31 / 69 · Q3 29 / 20 / 32 · Q4 31 / 21 / 88.** Share published
**after the statutory deadline** (45d for Q1-Q3, 90d for Q4): **Q1 3.0% · Q2 70.9% · Q3 2.6% ·
Q4 3.3%.** Q2 is a different object — for seven Q2 filings in ten the stored date is the
*reviewed* semi-annual report, not the first release (§0d-3). Hence the declared exclude-Q2 cell.

**Signal availability.** `T1` finite for **2,936 of 3,349** pool publish events (88%), of which
**2,900 (99%) are rankable** (trailing cohort ≥ 50), **598 long-leg events**; own-history depth
0 priors 413 · 1 prior 426 · 2 priors 465 · 3 priors 2,045. `T1` distribution: p10 **−13d**,
median **0d**, p90 **+8d**. `W0 = 2019-04-18`. With ≥2 priors: 2,510 events, `W0 = 2020-04-16`.
`T2` and `S4_parent` are finite for all 3,349 (`W0 = 2018-04-19`); `T1_lag1` for 2,491
(`W0 = 2020-04-16`).

**THE STRUCTURAL FACT (§0d-1), measured on dates alone.** Within one (signal session × fiscal
period) cell — i.e. among firms that announced *the same period on the same day* — the
variables have mean within-cell standard deviations of

| variable | mean within-cell sd | total sd | share of cells with EXACTLY zero variation |
|---|---|---|---|
| **T1** (firm-relative) | **5.845 d** | 17.159 | 2.5% |
| T2 (`−lag_days`) | 0.088 d | 18.754 | **88.6%** |
| **S4_parent** (the lead) | **0.088 d** | 15.748 | **88.6%** |

`T2` and the parent's `S4` are **constant inside a same-day cohort** — the residual 0.088 days
comes only from weekends and holidays mapping two different publication dates onto one next
session. They are therefore functions of the announcement DATE and of nothing else: **a same-day
null must, by construction, reproduce them.** `T1` keeps 34% of its dispersion inside the
same-day cohort, and is the only variant that can carry firm-level information here.

**Exposure and power (this is why the primary hold is 60 and not 20).** Long leg of `T1`,
weekly cadence, over `[W0, 2026-08-28]`:

| hold | all-announcer active names (median) | LONG-leg active names median / p10 / p90 | sessions with 0 long names | weekly rebalances with a target | with ≥5 names |
|---|---|---|---|---|---|
| **H = 60** | 97 | **17 / 3 / 32** | **4%** | **96%** | **82%** |
| H = 20 | 10 | **1 / 0 / 21** | **45%** | 56% | 37% |

**At H = 20 the top-quintile book holds a median of ONE name and is out of the market 45% of
sessions.** That is not a portfolio, it is a lottery ticket, and no null comparison run on it
would mean anything. The brief that commissioned this campaign proposed H = 20 as the primary
because that is the hold at which the parent's lead posted its headline (+15.64% TEST CAGR,
+3.10pp over the index). **This document therefore moves the primary to H = 60 and keeps H = 20
as a fully-reported secondary — a decision made on these counts, before any return of this
campaign existed** — and FINDINGS must state that the lead's headline number was produced by a
one-name book.

**Same-day null (N1) power.** Ranked events per signal session: median 3 (p10 1, p90 12) over
570 sessions. On the days the long leg enters, the null chooses from a median of **8** candidates
(≥2 candidates on **93%** of entries, ≥3 on 85%, ≥5 on 67%); the long leg is a median of **50%**
of that day's candidate set. Widened to ±2 sessions the median is 34. **N1 has real choice, so
N1 — not N1b — is expected to score the bar** (§6.5).

**The confound in one table.** Calendar-month distribution of long-leg entries versus all ranked
pool events: Jan 83/308 · Feb 25/214 · Mar 0/112 · Apr 77/370 · May 62/441 · Jun 0/2 ·
**Jul 69/90 (77%)** · Aug 185/480 · Sep 22/193 · Oct 66/508 (13%) · Nov 9/178 · Dec 0/4.
"Early" is the front of each reporting season, and in July it is nearly the whole month.

**4f. Common evaluation window.** Every book, benchmark and null is re-based to
`[first session the primary book is invested, 2026-08-28]`; TRAIN/TEST are slices of it.

## 5. SIGNALS — FROZEN LIST OF THREE + TWO DECLARED REPLICATION/PROBE VARIANTS

`lag_days = E − period_end`. **HIGH = EARLY everywhere** (the sign is fixed here, once).

```
T1  (PRIMARY)  = -( lag_days - median{ lag_days of the SAME firm, SAME fiscal quarter number,
                                       fiscal years y-1, y-2, y-3, publish_date rows only,
                                       effective date strictly earlier } )
                 >= 1 prior required (PRIMARY);  >= 2 priors = declared cell S6
                 ranked in the TRAILING 365-DAY cohort of qualifying pool events, min 50
                 LONG = rank_pct >= 0.80        MIRROR = rank_pct <= 0.20

T2             = -lag_days, ranked WITHIN THE SAME FISCAL PERIOD's pool announcers TO DATE
                 (`pead_lib.rank_in_quarter_cohort`, min 20 announcers so far)
                 the cross-sectional early/late variant, MORE exposed to the calendar confound

T3 (secondary) = the T1 ranking restricted to events with SUE > 0 (profit above the year-ago
                 quarter, the parent's S1 numerator sign):
                 LONG = rk_T1 >= 0.80 & sue > 0 ; MIRROR = rk_T1 <= 0.20 & sue > 0
                 "among the firms with good news, does announcing it early pay?"

S4_parent      = -( lag_days - median lag_days of POOL events with the same fiscal quarter
                 number in the PREVIOUS CALENDAR YEAR ), ranked in the trailing 365-day cohort
                 = `vn-pead-2026-09/harness.py` lines 200-208, verbatim. THE LEAD ITSELF.
                 Declared as a REPLICATION cell: it is never the primary and never the verdict,
                 but it is the number the registry quarantined and it must be re-scored against
                 the corrected zero-lines.

T1_lag1 (probe)= the value T1 took at the SAME FIRM's SAME-QUARTER announcement ONE YEAR
                 EARLIER. Contains no information from the current announcement's timing.
                 The persistence book of Q3(b).
```

**Holds.** `H = 60` sessions (**PRIMARY**) and `H = 20` (**secondary, fully reported**). A
position closes at the earlier of `t + H` and the symbol's next qualifying event. The primary
hold is 60 because at 20 the top-quintile book holds a median of **one** name and sits in cash
45% of sessions (§4e) — a measurement made on counts before any return existed. H = 20 is the
hold at which the parent's lead posted its headline, so it is run and reported in full, with its
one-name exposure stated next to every number it produces.

**Mirror.** Reported for symmetry only — **the owner cannot short and no mirror number is ever
a recommendation.**

## 6. BOOK CONSTRUCTION (frozen, inherited machinery)

1. **Cadence = WEEKLY** (last session of each ISO week, `vn_factors._rebal_dates(cal,"W")`),
   the parent's primary, so the numbers are comparable. At rebalance `d` the target set is
   every pool symbol with an active qualifying event; equal weight; fill at the close of `d+1`
   (`lag = 1`). Daily cadence is a declared cell (§10 S1).
2. **Cash gaps.** The inherited `vn_sim.simulate` cannot express "hold cash", so the harness
   runs it **unmodified** over each maximal run of consecutive non-empty rebalance dates and
   chains the equity curves, paying `cost_sell` on the whole book at each episode end and
   `cost_buy` at each episode start. Strictly more expensive than a continuous book, never
   less. **With a clustered announcement calendar there will be cash gaps — few at H=60 (4% of
   sessions have no long name), many at H=20 (45%); the episode count, the cash sessions and the
   time-in-market are reported for every cell.**
3. **Primary money book `L1c`**: idle capital earns the **VN-Index total return** (the owner's
   account would hold an index ETF between seasons). **`L1`** (idle capital in true cash) is
   reported beside it in every table. BAR-B is scored on `L1c`; BAR-A is scored cash-against-cash
   on `L1` versus the cash nulls.
4. **Mirror book `M1`**: identical machinery on the bottom quintile.
5. **ZERO-LINES — the whole campaign (rule 7k: matched on ENTRIES, not on rebalances):**
   - **`N1` — THE CALENDAR NULL (the control).** 50 seeds. For every signal session `t` on
     which the book takes `k` new entries, the null draws `k` events at random **from the
     ranked pool events whose signal session is exactly `t`** — i.e. firms that announced the
     same day — and holds them with the identical `H` / next-announcement exit, identical
     cadence and identical frictions. Same days, same number of names, same holding period,
     same turnover: **the only difference is which firm.**
   - **`N1b` — the ±2-session widening**, identical except the draw is from events with signal
     session in `[t−2, t+2]`. Declared **in advance** as the scoring null **if and only if**
     the median same-day candidate count on the book's entry days is `< 2` (i.e. N1 has no
     choice to make and is not a null at all). Which of N1/N1b scored the bar is stated in
     FINDINGS.
   - **`N2` — the same-WEEK null** (`null_fix.py`'s construction: same number of new entries
     per ISO week, drawn from that week's announcers), 50 seeds. The parent's corrected null,
     carried for comparability.
   - **`N3` — the explicit CALENDAR BOOK.** Not random: at every signal session on which the
     signal book enters, `N3` enters **ALL** ranked pool events of that session, equal weight,
     identical `H`, cadence and frictions. It answers the confound in its own words: *does
     buying everything that announced on those days do the same job?*
   - **`Z1`** — equal weight of the entire event-active announcer set (the parent's second
     zero-line), same cadence and frictions.
   - **Turnover of the book and of every null is reported side by side (rule 7k).**
6. **Money benchmarks.** `BM1` = VNINDEX price return + `0.015/252` per session (an
   E1VFVN30-equivalent total return; the constant is inherited from `vn-etf-overlay`'s measured
   +0.98%/yr drift after a ~0.65%/yr fee), minus one entry cost. `BM2` = actual **E1VFVN30**
   buy-and-hold, minus one entry cost.

## 7. FRICTIONS (inherited bit-identical) AND THE FRICTION-HELPS BRACKET

**7a.** `Frictions(lag=1, min_hold = T+3 before 2022-08-29 else T+2 via run_factors.hold_array,
limits=True, retry=3)`.

| bracket | buy | sell | round trip |
|---|---|---|---|
| cheap25 | 0.100% | 0.150% | 25bps |
| **base35 (PRIMARY)** | **0.125%** | **0.225%** | **35bps** |
| exp50 | 0.200% | 0.300% | 50bps |
| x2_70 | 0.250% | 0.450% | 70bps |

The sell side always carries the 0.1% statutory transfer tax.

**7b. Price limits are modelled in the direction that hurts.** A name that closed limit-UP
cannot be bought that session (retry on the next 2 sessions, then abandoned); a name that closed
limit-DOWN cannot be sold. Blocked entries and exits are counted and reported.

**7c. Rule 7i — every friction that could FLATTER this book is bracketed.** Declared, all run,
all reported:
- `limits=False` (buy the limit-up name anyway) — the upper bound on what the block is worth;
- entry-price bracket **LOW / OPEN / CLOSE / HIGH**, implemented exactly as the parent did it:
  the harness measures the mean `(open/close − 1)`, `(low/close − 1)`, `(high/close − 1)` across
  the names actually bought, converts each to bps and re-runs with `cost_buy` shifted by that
  amount. Declared approximation (the simulator fills at the close by construction).
  **The LOW…HIGH span is a bracket, not a bound: if its lower end is negative, nothing in this
  campaign can be certified, whatever the bars say** (the rsi2-maker lesson, repeated in the
  parent where the bracket ran −3.59% to −23.78%);
- execution delay `+1` extra session (must degrade gracefully) and `+0` (a *cheat* probe that
  must come out better).

## 8. BAR-A — "DOES THE SIGNAL CARRY INFORMATION?" (scored on T1 · H=60 · LONG · weekly · base35)

| # | criterion | threshold |
|---|---|---|
| **A1** | information vs the CALENDAR null, both halves | mean-daily-annualised excess of the book over **N1** (50 seeds) > 0 in TRAIN **and** TEST. **Dead zone (rule 7e):** if `\|TRAIN excess\| < 0.5 × sd(N1 TRAIN)` the half is `TRAIN-INCONCLUSIVE` and A1 **fails** |
| **A2** | cost | at **x2_70**, TEST excess over N1 (re-drawn at x2_70) still > 0 |
| **A3** | tail (rule 7g) | crash-strip (drop the 20 best TEST days) read against the **crash-stripped N1**: `z = (stripped book − mean stripped null) / sd ≥ 0` |
| **A4** | controls | rank-OLS residual of T1 within its trailing cohort on the JOINT control set retains **≥ 50%** of the raw TEST excess-over-N1. **Frozen caveat (rule 7k): if the raw TEST excess-over-N1 is ≤ 0 the retention ratio is meaningless — A4 is recorded `UNSCOREABLE` and counts as a FAIL.** |
| **A5** | the calendar book | `N3` (buy everything that announced on the book's entry days) reproduces **< 70%** of the signal book's TEST excess over `BM1`. **Rule 7k caveat, frozen: if the signal book's TEST excess over BM1 is ≤ 0 the ratio is meaningless — A5 is recorded `UNSCOREABLE` and counts as a FAIL. A pass is never printed on a negative denominator.** |

**BAR-A = 5/5.** Failing A5 (or the §11-G price control) is **kill-type 4, "calendar in
disguise"** — the verdict this campaign was commissioned to be able to reach.

## 9. BAR-B — "IS IT A BOOK?" (scored on `L1c` versus `BM1`, net base35)

| # | criterion | threshold |
|---|---|---|
| **B1** | money, both halves | `CAGR(L1c) > CAGR(BM1)` in TRAIN **and** TEST |
| **B2** | risk, both halves | `maxDD(L1c) ≤ maxDD(BM1)` (less negative) in TRAIN **and** TEST |
| **B3** | regime | mean-daily-annualised excess of `L1c` over `BM1` on the FULL window excluding calendar 2020 and 2021 > 0 |
| **B4** | DSR (rule 7j) | `DSR > 0.95` on the daily `L1c − BM1` excess over TEST at **n_trials = 44** (this campaign's 28 independent looks plus the parent's 16, §12); DSR at n = 3 and n = 28 reported alongside |

**BAR-B = 4/4.**

### 9a. VERDICT RULE (frozen; ARCHITECTURE §E vocabulary only)

- **`TRANSFERS-AS-SIGNAL`** ⟺ BAR-A 5/5. By §0d-2 this is the **ceiling**; `PROMISING` is not
  available even at 5/5 + 4/4 (such an outcome is reported as TRANSFERS-AS-SIGNAL with an
  explicit note that the money bar also cleared).
- **`PARKED`** ⟺ BAR-A 4/5 where the missing criterion is **A2** (cost) or **A3** (tail) — real
  information that today's frictions eat, with a revival trigger stated in FINDINGS.
- **`FORWARD-ONLY`** ⟺ the effect exists but only inside a window that cannot be re-tested with
  the data that exists.
- **`KILL`** otherwise, **with a kill-type**: `1` zero-info/sign-flip · `2` killed by cost/fill ·
  `3` killed by the tail · `4` redundant with the calendar or with price/momentum (A5 or the
  §11-G price control fires) · `5` self-gating.
- **`INCONCLUSIVE-POWER`** is available only as a data failure on the PRIMARY (H=60) book:
  median LONG-leg active names below 5, or more than 25% of rebalances holding fewer than 5
  names. (The H=20 cells are already known to fail this test — §4e — which is precisely why
  they are secondary; their numbers are reported with that label attached, never as a verdict.)

**Selection from the sensitivity grid is FORBIDDEN: the primary look is the verdict.**

## 10. DECLARED SENSITIVITY GRID (run in full, reported in full, **never selected from**)

| # | axis | cells |
|---|---|---|
| S1 | cadence | **weekly** · daily |
| S2 | pool | **top-100** · top-200 · ADV ≥ 5e9 VND |
| S3 | ranking cohort for T1 | **trailing 365d** · current-fiscal-period-so-far |
| S4 | hold | **H=60** · H=20 (one-name book, §4e) |
| S5 | quarter | **all four** · exclude Q2 · exclude Q4 · per-quarter breakdown |
| S6 | own-history requirement | **≥1 prior** · ≥2 priors (shorter window) |
| S7 | exchange | **all** · HSX only |
| S8 | universe restriction | **all model types** · non-financial only (`model_type ∈ {1,2,3}`) |
| S9 | cost | 25 / **35** / 50 / 70 bps |
| S10 | execution | **fill at close of `t+1`** · `+1` extra session · `+0` cheat probe · `limits=False` · LOW/OPEN/CLOSE/HIGH entry-price bracket |
| S11 | cash policy | **`L1c` index-parked** · `L1` true cash |
| S12 | concentration | full pool · drop the 5 most-frequently-held names |
| S13 | split | **frozen 2022-06-30** · balanced midpoint of this campaign's own window |

## 11. BATTERY / DIAGNOSTICS (downgrade-only; may lower a verdict, never raise it)

- **P — PERSISTENCE / MECHANISM (Q3).** (i) year-over-year rank autocorrelation of T1 within a
  firm (is earliness a firm trait?); (ii) the `T1_lag1` book — same entry days, ranked only on
  last year's earliness. Reported against the same N1. **If `T1_lag1` earns what `T1` earns,
  the mechanism is a firm characteristic and not "news arrives early", and FINDINGS says so in
  those words.**
- **C — CONTROLS.** Rank-OLS residual of T1 within each trailing cohort on
  `{log mcap, ROA, GP/A, mom20, mom126, vol126, foreign net_val 20d / ADV}` — jointly (A4) and
  one at a time. Rank-correlation of T1 with each control. State ownership: **absent** (§3).
- **G — G2(g) PRICE-BASELINE CONTROL (standing lab rule, frozen downgrade trigger).** A
  matched-count book on the same events, same cohort, same H and cadence, ranked on
  `mom20 = market-adjusted return over the 20 sessions ending at t`. **If it reproduces ≥ 70%
  of T1's long-minus-mirror gap in the half where that gap is positive, kill-type 4 fires
  regardless of the bar count.** Rule 7k caveat: a ratio on a negative gap is recorded
  "not scoreable", never printed as a pass.
- **B1 event-time picture.** Market-adjusted CAR by T1 quintile, day 0 → +60, split into
  `[0,+1]` (unreachable) and `[+2,+20]` / `[+2,+60]` (reachable), with the count of day-0
  limit-locked sessions (rule 7b: complete windows only, truncated events counted).
- **B2 per-year and per-quarter** returns of every primary cell versus BM1.
- **B3 year-strip**: FULL excess, ex-2021, ex-2020&21.
- **B4 exposure profile**: median/percentile active names, time in market, episodes, cash
  sessions, turnover ×/yr **beside every null's turnover**, cost paid %/yr, blocked buys/sells,
  forced liquidations.
- **B5 the calendar picture**: distribution of the book's entry days by calendar month and by
  "day-of-season" (sessions since the first announcement of that fiscal period), and the same
  for the pool — the confound in a table.
- **B6 concentration**: most-held names in TEST; drop-5 re-run.
- **B7 capacity**: ADV ≥ 5e9 VND cell.
- **B8 simulator QA**: `oracle(+21d)` must reach P&L and decay monotonically with lag; the
  same-close cheat fill (`lag=0`) must beat the honest book; cost monotone 25 ≥ 35 ≥ 50 ≥ 70.
- **B9 mirror symmetry**: is the late-announcer leg the mirror image (mechanism) or is only one
  side alive (luck)?
- **B10 model-type composition** of the long leg versus the pool (banks/brokers/insurers vs
  non-financials — the only sector proxy this store carries).
- **B11 survivorship probe**: how many long-leg names' price series end within 250 sessions of
  the event (§2d).

## 12. MULTIPLICITY BUDGET (rule 7j — declared before the run)

Independent looks, counted by SIGNAL or UNIVERSE:

- **5 signal variants** (`T1`, `T2`, `T3`, `S4_parent`, `T1_lag1`) **× 2 holds × 2 legs = 20.**
  Nesting stated: the two legs of one ranking are the same object read from opposite ends, and
  H=20 is nested inside H=60's event set. Counted anyway — counting them is conservative.
- **+ 8 cells that change the signal or the universe**: `T1` with ≥2 priors, `T1` ranked in the
  fiscal-period cohort, top-200, ADV≥5e9, exclude-Q2, exclude-Q4, HSX-only, non-financial-only.
  → **28 independent looks in this campaign.**
- **+ 16** — the parent's declared grid, because this signal was **selected out of it**. →
  **44, and 44 is the bar.**
- **Not counted** (they change execution or cost, not the signal or the universe): daily
  cadence, the four cost cells, the delay / cheat / limits-off cells, the entry-price bracket,
  the two cash policies, drop-5, the balanced-split cell, and every residualised control book
  (a diagnostic, never a candidate).

DSR reported at **n = 3** (narrow: the three declared signal variants at the primary hold and
leg), **n = 28** (this campaign) and **n = 44** (the bar).

## 13. EXPECTED FAILURE MODES (written before the run so they cannot be rationalised after)

1. **The calendar is the whole story.** N3 reproduces ≥ 70% of the excess and the book barely
   separates from N1 → **KILL type 4**, and the registry's confound #1 is confirmed. For `T2`
   and `S4_parent` this is not a forecast but arithmetic: their within-(session × fiscal period)
   sd is 0.088 days against a total sd of ~16-19 days (§4e), so a same-day null holds *the same
   information* they do. The open question is whether `T1`, which keeps 34% of its dispersion
   inside the same-day cohort, separates from that null.
2. **`T1_lag1` earns the same as `T1`.** Then "early" is a firm trait; the campaign reports a
   *characteristic*, not an event signal, and the honest verdict is a KILL of the event framing
   with the characteristic handed to the next composite PREREG — not a promotion.
3. **Turnover.** A 20-session hold with weekly re-equalisation is a high-turnover object; if
   the gross gap is small it dies between 35 and 70bps → **KILL type 2**, echoing
   flow-surprise A3 (which died at 15×/yr).
4. **The fill bracket.** As in the parent, the LOW…HIGH span straddles zero → nothing can be
   certified even if the bars pass; verdict capped and stated.
5. **Power.** Already measured and already acted on (§4e): H=20 is a one-name book and is
   secondary for that reason. If the H=60 book also thins out — median long-leg names below 5 or
   more than a quarter of rebalances under 5 names — the verdict is `INCONCLUSIVE-POWER`.
6. **Regime.** TRAIN is short and sits inside the 2020-21 melt-up; TEST is clean. TRAIN alive /
   TEST dead → **KILL type 1**.
7. **It "works" and I cannot trust it** (restatement dates, §0d-2). Ceiling stays
   `TRANSFERS-AS-SIGNAL`, and FINDINGS says why in the headline.

## 14. PRE-FREEZE DISCLOSURE (everything I looked at and every number I computed before freezing)

1. **Read in full**: `team/sessions/2026-09-03-vn-pivot-handoff.md` incl. the §7 addendum;
   `alpha-lab/ARCHITECTURE.md`, `PREREG-CHECKLIST.md` (rules 1-7k), `DATA.md` §2b/§2c,
   `registry/ALPHA-INDEX.md`, `registry/GRAVEYARD.md`;
   **the parent `vn-pead-2026-09/` in full** — `PREREG.md`, `FINDINGS.md`, `DISCLOSURES.md`,
   `pead_data.py`, `pead_lib.py`, `null_fix.py`, `harness.py`; plus
   `vn-flow-fundamental-2026-09/{vnff_data.py, vnff_signals.py}`,
   `opus5-sweep-2026-08/vn-factors/{vn_sim.py, vn_factors.py, run_factors.py}`,
   `vn-graveyard-transfer-2026-09/{vn_store.py, gy_factors.py}`,
   `hlbot/backtest/deflated_sharpe.py`. **I therefore know the parent's S4 numbers** — they are
   quoted in §0a and are the reason this campaign exists. No other campaign's signal is used here.
2. **Computed before the freeze — counts and dates only** (`prefreeze.py`, output retained as
   `out_prefreeze.txt`): the price panel build; publish-date coverage by exchange; the lag
   distribution by fiscal quarter; the share of events published after the statutory deadline;
   the number of events with a finite T1/T2/S4_parent/T1_lag1 and the resulting `W0`; the
   within-(session × fiscal period) variation of each variant (§4e — the structural fact of
   §0d-1); active-name counts at H=20 and H=60; the same-day candidate-set sizes; and the
   calendar-month distribution of long-leg entries. **No rank was correlated with a return, no
   portfolio was simulated, no P&L, no excess, no Sharpe, no CAR was computed.**
3. This campaign makes no network call, writes nothing to `data_store/`, `configs/`, `hlbot/`,
   and commits nothing.
4. Progress is written to `DISCLOSURES.md` at three checkpoints (freeze / TEST complete /
   diagnostics complete); the harness writes `results.csv` and `verdict.json` itself, so the
   campaign survives the researcher dying mid-run.

## 15. WHAT THIS CAMPAIGN CANNOT CLAIM, WHATEVER THE NUMBERS SAY

- Not engine-validated (no Tier-2 — `run_from_config` has no VN instrument), not forward-paper,
  not a recommendation to buy or sell anything.
- Not free of the restatement-date problem (§0d-2) — the single reason `PROMISING` is unavailable.
- Not a test of the *unaudited* Q2/Q4 announcement date (§0d-3).
- Not a short strategy: the mirror leg is arithmetic, not advice.
- Not a claim about state ownership, which this store cannot measure (§3).
- The last available session is 2026-08-28; anyone acting on a current-state list must re-check
  the tape.

---

**FROZEN. The sha256 of this file is recorded in `PREREG.sha256` before `harness.py` exists.**
