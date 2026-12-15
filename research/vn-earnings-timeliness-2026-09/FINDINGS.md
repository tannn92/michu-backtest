# FINDINGS — `vn-earnings-timeliness-2026-09`

**Earnings-announcement TIMELINESS on Vietnamese equities: does a retail, long-only, spot
account get paid for buying the firms that report earlier than they usually do — or is
"early announcer" just a name for "the middle of January"?**

*Alpha Researcher (Claude Fable 5.1), 2026-09-04. PREREG frozen BEFORE any signal→return number*
*of this campaign existed: `PREREG.md`, sha256*
*`3122373cfd2722905c13117754a17f59ce4a4f4b5b9b31f77e5cd914437e94d3`, 04:16:19Z. TEST = a single*
*execution (`out_run.txt`, 100 s) — plus one crash-and-repeat whose Sections 0-5 are*
*bit-identical (DISCLOSURES D2) and one declared post-TEST addendum that applies the same*
*calendar controls to the registry LEAD (`out_lead_null.txt`, DISCLOSURES D3). Stage:*
***Tier-1 / STAGE 1**. michu has no VN venue; this authorises no config, no capital, no live change.*

---

## 0. HEADLINE

# ❌ VERDICT: **KILL** — kill-type **4** (the "early announcer" edge is the announcement CALENDAR, and what survives that is price momentum)

**The firm that reports earlier than it usually does is not a better stock. The number that made
this a lead — +15.64% TEST CAGR, −26.2% drawdown, +3.10pp over VN-Index — reproduces exactly,
and it is a property of the announcement DATE, not of the firm: two companies that file the same
quarter on the same session receive the same score, to within 0.088 of a day.**

Primary look, frozen before the run: **T1 = own-history-relative publish lag · H = 60 sessions ·
LONG · weekly · PIT top-100 · net 35bps round-trip · T+3→T+2 · price-limit locks on.**
Window 2019-04-18 → 2026-08-28 (TRAIN to 2022-06-30) · 2,946 pool events · 598 entries ·
median 17 names · turnover 17.08×/yr.

### BAR-A — "does the signal carry information?" (zero-line = the SAME-CALENDAR-DAY null, 50 seeds)

| # | criterion | value | |
|---|---|---|---|
| **A1** | excess over the same-day null > 0 in **both** halves | TRAIN **−12.66%**/yr → TEST **+2.44%**/yr (dead zone ±2.83%) | **✗** |
| **A2** | still > null at 70bps | TEST **+2.50%**/yr | ✓ |
| **A3** | crash-strip ≥ stripped null (7g) | −20.11% vs null-strip −21.50% (sd 3.52), **z +0.40** | ✓ |
| **A4** | joint-residual retention ≥ 50% | **−146%** (the excess changes sign under the joint control) | **✗** |
| **A5** | the calendar book reproduces < 70% | **UNSCOREABLE** — the book's TEST excess over the index is **−10.47%**, so the ratio has no meaning (rule 7k) | **✗** |

**BAR-A 2/5.** And the standing price control fires on its own: a matched-count book ranking the
same events on nothing but `mom20` reproduces **91%** of T1's TEST long-minus-mirror gap
(+5.60% of +6.13%) — **kill-type 4**, the seventh "VN continues" in this lab.

### BAR-B — "is it a book?" (L1c index-parked, vs VN-Index +1.5%/yr)

| # | criterion | value | |
|---|---|---|---|
| **B1** | CAGR > index in both halves | TRAIN **−8.89% vs +8.98%** · TEST **+2.07% vs +12.54%** | **✗ ✗** |
| **B2** | maxDD ≤ index in both halves | TRAIN −52.0 vs −35.3 · TEST −46.9 vs −29.0 | **✗ ✗** |
| **B3** | FULL excess > 0 ex-2020&21 | **−15.01%**/yr | **✗** |
| **B4** | DSR > 0.95 at n = 44 | **0.002** (n=3: 0.048 · n=28: 0.003 · n=48: 0.002) | **✗** |

**BAR-B 0/4.** 100 triệu VND over the full window: book **81tr**, VN-Index TR **213tr**,
E1VFVN30 **246tr**. Power check passes (median 17 names, 18% of rebalances under 5), so this is
a result and not a data failure.

### Three sentences of substance

1. **The mechanism-faithful version of the signal is dead and points the wrong way.** Buying the
   firms that filed earlier than their own three-year history for that quarter loses to a
   turnover-matched random draw *from the firms that announced on the same day* by **−12.66pp/yr
   in TRAIN**, gains **+2.44pp in TEST** (a sign flip, so A1 fails), and its LATE-announcer
   mirror **beat** it in TRAIN (+11.07% vs −8.93% CAGR); in event time the earliest quintile
   *underperforms* the latest over the reachable window CAR[+2,+60] by **−1.16%** (t −0.89),
   with the gap driven by the earliest names falling **−2.79%** over days +21…+60.
2. **The lead is a calendar variable, and this was provable from dates alone before any return
   existed.** The parent's `S4 early` scores a firm by its lag *minus a constant that depends
   only on (fiscal quarter × previous calendar year)*, so within one (signal session × fiscal
   period) cell its standard deviation is **0.088 days against a total of 15.7** — **88.6% of
   such cells have exactly zero variation**, and the residual 0.088 is only weekends and
   holidays mapping two publication dates onto one session. Replicated here it lands on the
   parent's headline to the decimal (**TEST CAGR +15.64%, maxDD −26.2%, +3.10pp over the
   index**) — and the "own-history" de-seasoning changes *which* names without changing
   *anything else*: ranking the **raw** lag instead (`T2b`) gives a long leg of the same size
   (518 events, only **41%** of them the same names, rank-corr **+0.59**) and the same outcome,
   **+18.80%** TEST CAGR in cash / **+21.64%** index-parked.
3. **Given its own calendar control, the lead's information content is exactly zero.** Drawn
   at the lead's own entry sessions with the identical 20-session hold and a turnover matched
   to 0.2% (**12.95×/yr book vs 12.98× null**), a random pick from the firms that announced
   **the same day** earns **+23.74%/yr TRAIN and +16.38% TEST** against the lead's **+23.34%
   and +16.52%** — an excess of **−0.39pp and +0.15pp**, inside a null spread of 0.51% / 0.19%.
   The explicit calendar book — buy *everything* that announced on those days — beats the index
   by **+7.73pp/yr in TEST where the lead beats it by +7.72pp: the calendar reproduces 100%**.
   The reason is visible in one count: on the 160 sessions the lead trades, **518 of the 524
   available announcers (98.9%) are in its "top quintile"** — the ranking is not selecting, the
   date is.

---

## 1. WHAT THE EVENT-TIME PICTURE LOOKS LIKE

Mean market-adjusted CAR by **timeliness** quintile (Q5 = earliest relative to own history),
2,814 events with a complete [−5, +60] window (86 truncated, rule 7b); day 0 = the publication
session, limit-UP locked for **1.0%** of events:

| window | Q1 (latest) | Q2 | Q3 | Q4 | Q5 (earliest) | Q5−Q1 |
|---|---|---|---|---|---|---|
| CAR[−5,−1] | −0.43% | −0.19% | −0.08% | −0.59% | **−0.84%** | −0.40% |
| CAR[0,+1] | −0.13% | +0.00% | +0.18% | +0.17% | +0.16% | +0.29% |
| CAR[+2,+5] | −0.50% | −0.18% | −0.22% | −0.23% | −0.38% | +0.11% |
| CAR[+2,+20] | −0.42% | +0.55% | +1.36% | +0.61% | +0.83% | +1.25% |
| **CAR[+2,+60]** (reachable) | −0.80% | +0.40% | +1.60% | −0.10% | **−1.96%** | **−1.16%** (t −0.89) |
| CAR[+21,+60] | −0.38% | −0.15% | +0.24% | −0.71% | **−2.79%** | −2.41% |

Three readings. (i) The reaction to the *date* is a rounding error: +0.29pp between the earliest
and latest quintile over [0,+1], on a market where the parent measured 0.98pp for the earnings
*number* and US studies measure 2-4pp. (ii) The profile is **not monotone** — Q3 is the best cell
at every horizon — which is what a non-signal looks like. (iii) Whatever happens, happens
**against** the hypothesis: the earliest filers drift down through the second month.
Split in half: **TRAIN CAR[+2,+60] Q5 −0.93% / Q1 +3.10% (gap −4.03%) → TEST Q5 −2.93% /
Q1 −3.79% (gap +0.86%)** — a sign flip on a gap that is inside the noise in both halves.

## 2. THE MONEY (rule 7h — 100 triệu VND, net 35bps)

| | TRAIN 2019-05→2022-06 | | | TEST 2022-06→2026-08 | | |
|---|---|---|---|---|---|---|
| book | CAGR | maxDD | 100tr→ | CAGR | maxDD | 100tr→ |
| **L1c T1-early long (index-parked)** | **−8.89%** | −52.0% | 75tr | **+2.07%** | −46.9% | 109tr |
| L1 T1-early long (true cash) | −8.93% | −51.9% | 75tr | +1.68% | −46.9% | 107tr |
| M1 mirror (**latest** announcers) | **+11.07%** | −42.1% | 139tr | −4.46% | −53.3% | 83tr |
| Z1 announcer basket EW | +9.45% | −42.6% | 133tr | +2.39% | −47.4% | 110tr |
| BM1 VN-Index + 1.5%/yr | +8.98% | −35.3% | 131tr | +12.54% | −29.0% | 163tr |
| BM2 E1VFVN30 actual | +13.05% | −36.1% | 147tr | +13.26% | −31.5% | 167tr |

Per calendar year the book is **−57.1% in 2022** (index −31.8%) and **−10.0% in 2025 while the
index made +43.0%**. The one good year is 2023 (+60.3% vs +13.9%).

## 3. THE CENTREPIECE — THE CALENDAR CONTROL, APPLIED TO THE LEAD ITSELF

The campaign's primary look is `T1 · H=60`, and it is dead on its own terms. But the object the
registry quarantined is the parent's `S4 early` at **H = 20**, and `harness.py` scores every
non-primary cell against one zero-line — the same-day null matched to the *primary* book's
entries, which is not matched to the lead's. So the lead got its own set (DISCLOSURES D3,
`out_lead_null.txt`): same construction, same frozen thresholds, drawn at **its** entry
sessions with **its** hold.

**First, the replication.** `S4_parent · H=20 · long`, cash: **TRAIN CAGR +23.62% (maxDD −21.2%)
· TEST CAGR +15.64% (maxDD −26.2%) · +3.10pp over VN-Index TR in TEST** — the parent's headline
to the decimal, on a window that starts a year later. Index-parked it is better still: TEST
**+20.26%**, **+7.72pp** over the index, 100 triệu → **405tr** against the index's 205tr. This
is a real pattern in the data. The question is what it is a pattern *of*.

**Second, the control.**

| series | turnover ×/yr | TRAIN %/yr | TEST %/yr |
|---|---|---|---|
| **THE LEAD — S4_parent H20 long** | **12.95** | **+23.34%** | **+16.52%** |
| **N1 same-CALENDAR-DAY null (50 seeds)** | **12.98** | **+23.74%** (sd 0.51) | **+16.38%** (sd 0.19) |
| **N3 CALENDAR BOOK — every same-day name** | **12.97** | **+23.79%** | **+16.54%** |
| N2 same-week null (50 seeds) | 14.53 | +21.26% (sd 6.06) | +14.42% (sd 2.27) |
| Z1 announcer EW basket *(the parent's zero-line)* | **36.95** | +22.08% | **−6.74%** |

Scored on the frozen BAR-A thresholds:

| # | criterion | value | |
|---|---|---|---|
| **A1** | excess over the same-day null > 0 both halves | TRAIN **−0.39%** (dead zone ±0.26%) · TEST **+0.15%** | **✗** |
| **A2** | still > null at 70bps | +0.15% | ✓ |
| **A3** | crash-strip ≥ stripped null | −5.77% vs −5.90% (sd 0.18), z **+0.76** | ✓ |
| **A5** | calendar book reproduces < 70% | lead vs BM1 **+7.72%** · calendar book vs BM1 **+7.73%** → **100%** | **✗** |

**Three facts make this airtight.**

1. **The book is the calendar book.** On the 160 signal sessions the lead trades, there are 524
   ranked announcers and the lead's "top quintile" contains **518 of them (98.9%)**. A quintile
   cut that keeps 99% of what is available on the days it acts is not a cross-sectional filter;
   it is a *date* filter with a cross-sectional decoration. That is why the same-day null's
   dispersion collapses to **sd 0.19%** in TEST: there is essentially nothing left to randomise.
2. **It was provable before any return existed** (PREREG §4e). `S4_parent = −(lag_days − a
   constant of (fiscal quarter × previous calendar year))`, so two firms filing the same period
   on the same session score identically. Measured on dates alone: within-(session × fiscal
   period) sd **0.088 days** against a total sd of **15.7**; **88.6%** of such cells have
   *exactly* zero variation, the rest being weekend/holiday collisions. The lead never had
   firm-level content to lose.
3. **The parent's zero-line was the rule-7k trap, one cell further on.** The parent scored this
   cell against `Z1`, the equal-weight announcer basket at the same hold. At H = 20 that basket
   turns over **36.95×/yr against the book's 12.95×** — **2.85× over-churn**, roughly 8-13pp/yr
   of phantom cost — which is exactly the failure mode the parent itself discovered and wrote
   into rule 7k for its *primary* book, and which nobody re-applied to its surviving cell. The
   lead's famous "**+23.26pp over the announcer basket in TEST**" collapses to **+2.10pp against
   a turnover-matched same-week draw** and to **+0.15pp against a same-day draw**.

**What is left, and it is not timeliness.** The residual object is a *seasonal exposure rule*:
*be long a broad basket of liquid VN names for the ~20 sessions following the opening of each
earnings season, and hold the index the rest of the time.* Its long leg has a "day of season"
median of **5** sessions (p90 19) against the pool's 9 (p90 30), and it takes **89% of July**
and 41% of August announcements against 17-18% in October and January. It survives cost (70bps:
TEST +15.01%, **+2.48pp** over the index) — it is not a friction artifact. But it is **not what
this campaign pre-registered**, it is one cell surfaced by 44 declared looks, it exists only at
H = 20 (at H = 60 the same ranking is **−4.60pp** against the index), its TEST drawdown is
**−32.8% against the index's −29.0%**, and rule 7i puts a retail fill anywhere between +22.18%
(fills at the session low) and **−9.86%** (fills at the high), with the open — where a retail
click actually lands — at **+14.74%**, i.e. **+2.21pp** over the index. It is registered below
as a NEW quarantined observation of a different family, **not** as a rescue of this one, and
the lab's record on calendar/seasonality families (`calendar-cycle-research`, `monthend-overlay`
NOT-ADOPTED twice) says the prior on it is low.

**And earliness *is* a firm trait — it just does not pay.** Year-over-year rank correlation of
the raw publish lag within firm × quarter is **+0.657** (n 1,951 pairs); of the deviation from
that season's pool median, **+0.448**. Vietnamese firms have stable, persistent reporting
habits. The book that trades on that habit alone (`T1_lag1`) earns **+3.71% TRAIN / −0.83% TEST**
against the null, and the book that trades on this year's deviation (`T1`) earns
**−12.66% / +2.44%**. The trait is real; the alpha is not.

## 4. THE ZERO-LINES, AND WHY THEY ARE THE POINT (rule 7k)

Every null is drawn **at the book's own entry sessions** and held for the identical horizon, so
only the *name* is random. Turnover confirms the match:

(mean-daily-annualised, the convention every null is measured in)

| series | turnover ×/yr | TRAIN %/yr | TEST %/yr |
|---|---|---|---|
| **BOOK T1 long H60** | **17.08** | **−4.65%** | **+5.80%** |
| N1 same-CALENDAR-DAY null (50 seeds) | 17.15 | +8.01% (sd 5.67) | +3.36% (sd 3.28) |
| N1b ±2-session null (50 seeds) | 17.40 | +11.87% | +4.98% |
| N2 same-week null (50 seeds) | 17.33 | +11.42% | +4.06% |
| N3 calendar book (every same-day name) | 16.20 | +9.09% | +1.46% |
| Z1 announcer EW basket | 15.58 | +12.28% | +5.67% |

Two things worth keeping. First, **the choice of zero-line is worth more than the signal**: the
same-day null earns +8.01%/yr in TRAIN where the whole-basket zero-line earns +12.28%, so the
days the book trades on are, in themselves, **−4.27pp/yr worse** than the average announcement
day (−2.31pp in TEST). A campaign that scores an entry-timing rule against a
hold-everything basket is measuring the calendar and calling it selection. Second, all four
nulls sit **within 2% of the book's turnover** — rule 7k is satisfied, and no part of this
result is the churn artifact that broke the parent's frozen null.

## 5. SENSITIVITY GRID — reported in full, selected from never

The 20 declared trials plus the 4 repair cells (D1). TRAIN/TEST are **compound CAGR** over each
half; `TEST vs BM1` is that CAGR minus the index's. (§4's table is mean-daily-annualised, the
convention the nulls are measured in — the two do not have to agree in level and the primary
book is −8.93% CAGR / −4.65% daily-annualised in TRAIN.)

| trial | TRAIN | TEST | TEST vs BM1 | median names |
|---|---|---|---|---|
| **T1 H60 long (PRIMARY)** | −8.93% | +1.68% | **−10.86%** | 17 |
| T1 H60 mirror | **+11.07%** | −4.46% | −16.99% | 15 |
| T1 H20 long | +21.40% | −13.59% | −26.13% | 8 |
| T1 H20 mirror | +19.75% | −8.08% | −20.61% | 7 |
| T2 H60/H20 long (frozen) | **empty book — see §6** | | | 0 |
| T2 H60 mirror | +10.83% | −0.57% | −13.10% | 55 |
| T2 H20 mirror | +21.95% | −16.07% | −28.61% | 16 |
| T2b H60 long (raw lag) | +14.06% | −0.69% | −13.23% | 25 |
| **T2b H20 long (raw lag)** | +31.05% | **+18.80%** | **+6.26%** | 18 |
| T2b H20 mirror | −12.17% | −20.28% | −32.82% | 2 |
| T3 H60 long (early ∩ SUE>0) | −3.60% | +5.58% | −6.96% | 10 |
| T3 H20 long | +22.34% | −11.07% | −23.61% | 5 |
| S4_parent H60 long | −1.99% | +7.94% | −4.60% | 12 |
| **S4_parent H20 long — THE LEAD** | +21.44% | **+15.64%** | **+3.10%** | 8 |
| S4_parent H20 mirror | −3.67% | −13.81% | −26.34% | 3 |
| T1_lag1 H60 long (habit only) | +8.68% | −1.96% | −14.50% | 14 |
| T1_lag1 H20 long | +17.22% | −7.80% | −20.33% | 7 |

Declared cells (TEST CAGR vs BM1): daily cadence −17.32pp · top-200 pool −15.75pp ·
ADV≥5tỷ −10.86pp · fiscal-period cohort −20.19pp · exclude-Q2 −3.46pp · exclude-Q4 −4.24pp ·
≥2 priors −9.98pp · HSX-only −2.34pp · non-financial-only −14.57pp · drop-5-most-held −18.29pp ·
delay +1 −12.10pp. Cost ladder (TEST CAGR): 25bps +2.61% · 35bps +1.68% · 50bps +0.29% ·
70bps −1.54% (monotone ✓). Per fiscal quarter (TEST vs BM1): Q1 **+0.31pp** · Q2 −25.26pp ·
Q3 −9.58pp · Q4 −16.57pp.

**Rule 7i — the friction bracket.** Across the 553 entry fills the book made, the fill session's open was
on average **+0.16%** above the close it filled at (high +2.19%, low −1.77%). Re-run at those
cost-equivalents, TEST CAGR is **LOW +2.85% / CLOSE +1.68% / OPEN +0.24% / HIGH −16.60%**, and
every one of them is negative in TRAIN. Removing the limit-up block is worth +0.34pp. So even
the best corner of the bracket loses to the index by ~10pp/yr.

## 6. THE OTHER STRUCTURAL FINDING — a frozen signal that could not have worked

`T2` was frozen as "rank the publish lag **within the same fiscal period's announcers to
date**". Run as frozen it produced **zero long-leg events**. This is arithmetic, not bad luck:
within a fiscal period the lag increases monotonically with arrival order, so every new
announcer is the *minimum* of the cohort it is ranked against, and `rank_pct` has a hard ceiling
of `(m+1)/2m ≈ 0.5` — measured max **0.531**. An expanding same-season cohort cannot select a
top quintile of a variable that is monotone in arrival time; it can only count *how many firms
announced before you*, which is a calendar counter. The repair (`T2b`, the same raw lag ranked
in the trailing 365-day cohort, DISCLOSURES D1) is the cell reported above. It is *not* the
same portfolio as the parent's `S4` — `rank-corr(−lag_days, S4_parent) = +0.591`, and the two
long legs share only **213 of 518 names (41%)** — and yet it produces the same outcome
(**+21.64%** TEST CAGR index-parked against the lead's +20.26%, both ≈ +8pp over the index).
Two 41%-overlapping "signals" landing on the same number is what it looks like when neither of
them is the thing doing the work.

## 7. BATTERY / QA / HONESTY

- **Simulator QA passes on the probe that has power.** `oracle(+21d)` reaches P&L and decays
  monotonically with the fill lag (TEST CAGR **+104.0% → +102.9% → +83.4%** at lag 1/2/5). Cost
  is monotone in the bracket (+2.61 / +1.68 / +0.29 / −1.54%). The same-close **cheat-fill**
  probe comes out *worse* than the honest book (+0.05% vs +1.68%) — reported, not hidden: on a
  signal with no information a one-session-earlier fill is a different draw from the same noise,
  so that probe has no power here. The oracle probe is the one that carries the QA claim.
- **Controls.** T1 is orthogonal to everything the lab usually catches: rank-corr with mom20
  **−0.010**, mom126 +0.050, vol126 +0.118, log mcap −0.093, ROA +0.021, GP/A −0.015, foreign
  20-day flow +0.051, SUE +0.015. Residualising raises no red flag one control at a time
  (retention 27-137%), but the **joint** residual flips the sign (**−146%**), so A4 fails.
  Orthogonality did not save it — the same lesson as the parent: *two nearly uncorrelated
  rankings can still be picking up the same regime.*
- **Persistence (Q3, the mechanism decomposition) — and a measurement caveat.** Reporting
  habits are **strongly** persistent: the year-over-year rank correlation of the **raw** publish
  lag within firm × quarter is **+0.657** (n 1,951), and of the deviation from that season's
  pool median **+0.448**. The autocorrelation of `T1` itself is only **+0.135** (n 2,123), and
  the rank-corr of `T1` with `T1_lag1` is **−0.166** — both damped and partly sign-flipped by
  construction, because `T1` subtracts a rolling median that *contains* last year's lag, so an
  unusually early year mechanically lowers the next year's score. **The raw-lag number is the
  honest persistence statistic; the T1 numbers are contaminated by their own overlapping
  window** and are reported here so nobody quotes +0.135 as "earliness is not a firm trait".
  It is a trait. It just does not pay: the book that ranks on **last year's** earliness only
  (`T1_lag1`, no current-announcement information) earns TRAIN +3.71% / TEST −0.83% against the
  null, and the book that ranks on this year's deviation (`T1`) earns −12.66% / +2.44%. Neither
  the *act* of announcing early nor the *habit* of being early pays: the ordering is
  `a ≈ b ≈ c`, the third reading in the frozen decomposition — **the calendar**.
- **Look-ahead audit.** `grep -n "shift(-"` over the new code (`tim_data.py`, `harness.py`,
  `prefreeze.py`, `lead_null.py`) returns **no hits outside a docstring**. The three inherited
  backward-shifts are declared: `gy_factors.oracle_signal` (the QA probe, never a candidate),
  `pead_lib.next_event_index` (on the EVENT table — "when does this firm report again", which
  is what ends the hold and is observable at that announcement), and `pead_lib.run_book`'s
  gap-boundary mask (bookkeeping for the index-parking entry/exit cost, derived from target
  sets known at the rebalance). Every timeliness input is an announcement from a previous
  fiscal year whose effective date `tim_data.own_median_lag` asserts is strictly earlier.
- **Where the book buys.** T1's long leg has a "day of season" median of **8 sessions** after
  the first announcement of that fiscal period versus **9** for the pool — i.e. the
  firm-relative signal is calendar-neutral by construction, which is exactly why it cannot
  inherit the lead's number. Its month mix is nonetheless lumpy: 77% of July announcements make
  the long leg (July is the front of the Q2 season) against 13% in October.
- **Exposure, and why the primary hold is 60.** The primary book: 96% time in market, 4
  episodes, 62 cash sessions, ~5.98%/yr paid in costs at base35, 256 blocked buys, 482 blocked
  sells, 1 forced liquidation, median 17 names. At **H = 20** the same top-quintile rule holds a
  median of **one** name across all sessions and sits in cash for **45%** of them (only 37% of
  weekly rebalances carry ≥5 names) — measured before the freeze, which is why PREREG §4e made
  H = 60 the primary and H = 20 a reported secondary. The lead's own H = 20 book is less thin
  than that (its entries cluster, so it holds a median of 8 names *while invested*), but the
  general point stands: an H = 20 quintile book on a clustered announcement calendar is a
  seasonal on/off switch, not a continuously-held portfolio, and that is the object §3 measures.
- **Concentration.** Most-held in TEST: VND(95) TCH(83) SHS(79) HDC(73) HUT(66) — a broker/
  small-cap tilt. Dropping the five makes TEST **worse** (−5.75%), so no single name carries it.
  Financials are 21.2% of the long leg vs 22.7% of the pool: no bank tilt.
- **Survivorship, measured.** 17.06% of long-leg events are on names whose price series ends
  within 250 sessions, versus 14.83% for the pool — the early announcers are *slightly more*
  likely to disappear, which points against the "early = healthy firm" story rather than for it.
- **Restatement dates (PREREG §0d-2) bias this study toward "early is good"**, and it still came
  out dead. That makes the KILL *more* trustworthy: the direction of the undismissable bias is
  toward the conclusion we did not reach.
- **`current_state.csv` was NOT written.** BAR-A failed, so the 47 names whose 60-session window
  is open at 2026-08-28 are a diagnostic artifact and the harness deliberately withheld the file.

## 8. REGISTRY / GRAVEYARD LINES (for PM to paste)

**GRAVEYARD.md**

```
| Đợt công bố BCTC SỚM (timeliness) trên CỔ PHIẾU VN, sổ long-only | 4 (lịch) + 1 (bản đúng
nghĩa = zero-info) | Bản ĐÚNG CƠ CHẾ (sớm hơn CHÍNH FIRM 3 năm gần nhất, T1) CHẾT: vs null
CÙNG NGÀY-LỊCH khớp turnover (17,08 vs 17,15×/yr) TRAIN −12,66pp → TEST +2,44pp (đảo dấu, dải
chết ±2,83); chân mirror (công bố TRỄ) THẮNG chân long ở TRAIN (+11,07 vs −8,93% CAGR);
CAR[+2,+60] Q5−Q1 = −1,16% (t −0,89), nhóm sớm nhất RƠI −2,79% ngày +21..+60; residual JOINT
đảo dấu (retention −146%); BAR-A 2/5, BAR-B 0/4 (TRAIN −8,89 vs index +8,98%, TEST +2,07 vs
+12,54%, ex-2020&21 −15,01%, DSR 0,002 @n=44); G2g mom20 tái tạo 91% khoảng cách TEST =
"VN continues" lần thứ 7. LEAD của vn-pead (S4_parent H20) TÁI LẬP CHÍNH XÁC (TEST +15,64%,
DD −26,2%, +3,10pp trên index) NHƯNG = SỔ LỊCH: null cùng-ngày khớp turnover (12,95 vs 12,98×)
cho +23,74/+16,38%/yr vs sổ +23,34/+16,52% → excess −0,39/+0,15pp; sổ lịch (mua HẾT mã công bố
đúng những ngày đó) tái tạo **100%** phần hơn index (+7,73 vs +7,72pp); trên 160 phiên sổ vào
lệnh, "top quintile" ôm 518/524 = 98,9% số mã có sẵn. Chứng minh trước khi chạy bằng NGÀY:
sd trong ô (phiên × kỳ kế toán) = 0,088 ngày / tổng 15,7; 88,6% ô sd = 0 → S4 là hàm của NGÀY.
Zero-line cũ (rổ người công bố Z1) ở H20 quay 36,95×/yr vs sổ 12,95× = over-churn 2,85× → lỗi
7k lặp lại ở ô sống sót: "+23,26pp trên rổ" → +2,10pp (null cùng tuần) → +0,15pp (null cùng
ngày). T2 đóng băng DEGENERATE: rank trong kỳ-đến-nay của biến đơn điệu theo thứ tự đến có
trần ~0,5 (đo 0,531) → chân long RỖNG | không (trục timeliness đóng); phần dư = LỊCH MÙA
CÔNG BỐ, cần campaign riêng họ calendar (prior thấp, lab đã NOT-ADOPTED 2 lần) | `vn-earnings-timeliness-2026-09/` |
```

**ALPHA-INDEX.md** — replace the `vn-earnings-timeliness` row with:

```
| vn-earnings-timeliness (S4 early) | Công bố BCTC sớm; long-only 20-60 phiên | **KILL 4+1
2026-09-04** — control lịch đã chạy: null CÙNG NGÀY khớp turnover cho excess −0,39/+0,15pp;
sổ lịch tái tạo 100% phần hơn index; 518/524 = 98,9% mã cùng ngày nằm trong "top quintile";
bản firm-relative (T1) âm và đảo dấu. Confound #1 XÁC NHẬN | G0-G2 (BAR-A 2/5) | `vn-earnings-timeliness-2026-09/FINDINGS.md` |
| **vn-earnings-season-window** (MỚI, quarantined) | Nắm rổ rộng mã thanh khoản trong ~20 phiên
đầu MỖI MÙA BCTC, còn lại giữ index: TEST CAGR +20,26% vs index +12,54% (+7,72pp), TRAIN
+24,84 vs +9,08%, 100tr→405tr vs 205tr, sống ở 70bps (+2,48pp); NHƯNG DD TEST −32,8% > index
−29,0%, chỉ sống ở H=20 (H=60 = −4,60pp), là 1 ô nổi lên sau 44 look, và bracket fill 7i chạy
+22,18% (khớp giá thấp) → **−9,86%** (khớp giá cao), giá mở cửa +14,74% (+2,21pp) | **QUARANTINED
— OBSERVATION 2026-09-04**, KHÔNG phải lead timeliness; cần PREREG riêng họ calendar với ngân
sách đa phép thử trên TẤT CẢ luật lịch (lab đã NOT-ADOPTED calendar 2 lần) | — | `vn-earnings-timeliness-2026-09/FINDINGS.md` §3 |
```

**PREREG-CHECKLIST.md** — proposed **rule 7l** (text in §10 below).

## 9. LUẬT ĐỀ XUẤT 7l (cho PM duyệt)

> **7l. Một biến "sự kiện" phải chứng minh nó KHÔNG phải là ngày, TRƯỚC khi chạy tiền.** Đo độ
> lệch chuẩn của biến TRONG ô (phiên tín hiệu × kỳ sự kiện): nếu ~0 thì biến là hàm của NGÀY và
> zero-line bắt buộc là null CÙNG NGÀY khớp turnover (không phải rổ, không phải cùng tuần).
> Kèm: báo tỷ lệ "sổ ôm bao nhiêu % số ứng viên cùng ngày" — 98,9% nghĩa là không có chọn lọc
> nào cả. Đây là kiểm tra bằng NGÀY, chạy được trước khi đóng băng PREREG, tốn 5 phút, và ở
> campaign này nó đã tiên đoán đúng kết quả cuối cùng. (7g chặn KILL giả · 7k chặn PASS giả do
> turnover · 7l chặn PASS giả do LỊCH.)

## 10. CHO USER DÙNG TAY (tiếng Việt — nghiên cứu, KHÔNG phải khuyến nghị mua bán)

**Câu trả lời ngắn: KHÔNG. "Doanh nghiệp ra BCTC sớm" không phải tín hiệu mua.**

Đo trên 2.946 lần công bố BCTC quý của 100 mã thanh khoản nhất, 2019→2026:

1. **Bản đúng nghĩa của giả thuyết đã chết, và còn chỉ sai chiều.** "Công ty này nộp BCTC sớm
   hơn CHÍNH NÓ 3 năm gần đây" — mua nhóm đó thua rổ: giai đoạn 2019-2022 **−8,9%/năm** trong
   khi bốc NGẪU NHIÊN trong đúng những mã công bố **cùng ngày** được **+8,0%/năm**. Nhóm công
   bố **TRỄ** còn chạy tốt hơn nhóm sớm (+11,1% vs −8,9%). Trong cửa sổ sự kiện, nhóm sớm nhất
   **rơi −2,8%** trong tháng thứ hai sau khi công bố.
2. **Con số đẹp của campaign trước (+15,6%/năm, hơn VN-Index 3,1 điểm %) là THẬT — nhưng nó đo
   NGÀY, không đo doanh nghiệp.** Hai công ty nộp cùng một quý trong cùng một phiên nhận điểm
   y hệt nhau (lệch 0,088 ngày trên tổng 15,7). Bằng chứng quyết định: trong 160 phiên mà sổ
   này mua, nó ôm **518 trên 524 mã công bố hôm đó = 98,9%** — tức là **không lọc gì cả**. Và
   "sổ lịch" (mua HẾT mã công bố đúng những ngày đó, không đọc gì) hơn VN-Index **+7,73 điểm
   %/năm**, đúng bằng sổ "chọn mã sớm" **+7,72 điểm %**. Phần đóng góp của tín hiệu = **0,0**.
3. **Cái tưởng là "chọn mã" hoá ra là "cái rổ đối chứng quay quá nhanh".** Campaign trước so
   với rổ tất-cả-người-công-bố; ở nhịp giữ 20 phiên cái rổ đó quay **36,95 lần/năm** trong khi
   sổ chỉ quay **12,95** — nó tự trả thêm ~10 điểm %/năm tiền phí ảo. Sửa lại cho công bằng:
   "+23,3 điểm %" → **+2,1** (null cùng tuần) → **+0,15** (null cùng ngày).
4. **Và thứ còn sót lại vẫn là giá.** Một cái sổ chỉ nhìn giá 20 phiên trước ngày công bố tái
   tạo **91%** khoảng cách của tín hiệu — lần thứ **bảy** phòng lab đo được "ở VN cái gì đang
   chạy thì chạy tiếp".

**Bốn điều dùng được ngay:**

- **Đừng dùng lịch công bố BCTC để chọn mã.** Không có thông tin nào trong việc "ai nộp sớm".
  (Thói quen nộp sớm thì có thật — tương quan năm-này-năm-sau của độ trễ là **+0,66** — nhưng
  nó **không đẻ ra tiền**.)
- **Quy tắc so sánh, dùng được cho MỌI ý tưởng "mua vào dịp X":** hãy so với việc **mua hết mọi
  mã đủ điều kiện trong đúng những ngày đó**, chứ đừng so với "rổ trung bình cả năm". Nếu hai
  con số bằng nhau thì ý tưởng của anh là *cái lịch*, không phải *cái mã*.
- **Có một quan sát mới, CHƯA được kiểm chứng, đừng đem tiền vào:** "nắm một rổ rộng cổ phiếu
  thanh khoản trong ~20 phiên đầu mỗi mùa BCTC (giữa T1, giữa T4, cuối T7-đầu T8, giữa T10),
  còn lại giữ ETF chỉ số" — trong mẫu này hơn VN-Index ~7,7 điểm %/năm và sống được cả ở mức
  phí 70bps. **Nhưng**: sụt giảm sâu hơn chỉ số (−32,8% vs −29,0%), chỉ đúng ở nhịp giữ 20
  phiên (giữ 60 phiên thì THUA index 4,6 điểm %), và nó là 1 ô nổi lên sau 44 phép thử. Muốn
  tin nó thì phải có một campaign riêng cho **họ quy tắc theo lịch** — mà phòng lab đã hai lần
  kết luận "không nhận" với họ này.
- **Cẩn thận giá khớp, lần nữa.** Cũng cái sổ mùa-BCTC ấy: khớp được giá thấp trong phiên thì
  +22,2%/năm, khớp giá mở cửa +14,7%, còn **đuổi giá cao trong phiên thì −9,9%/năm**. Chênh
  lệch giữa "đặt ATC/giá thấp" và "đuổi giá" lớn hơn toàn bộ phần hơn chỉ số. **Đặt ATC, đừng
  đuổi giá.**

---

*Số liệu cuối: phiên 2026-08-28. Đây là nghiên cứu Tier-1/STAGE-1, chưa qua engine validation,
chưa forward-paper, và michu không có kênh thực thi nào ở VN.*
