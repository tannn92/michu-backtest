# PREREG — `vn-etf-flow-2026-09`
## ETF primary-market flow as forced order flow on VN30 (STAGE-1, Tier-1)

*Alpha Researcher, 2026-09-04. FROZEN before any signal→return number is computed.
Everything below the line "FREEZE" is committed; deviations go to `DISCLOSURES.md`.*

---

## 1. HYPOTHESIS + MECHANISM (Foundation field)

VN ETF creation/redemption is **in-kind**: an authorised participant (AP) must first BUY the
constituent basket to create units, or SELL it to redeem. The units-outstanding series is
therefore a **public record of a trade that was already forced to happen**, published with a
~1-session lag by VSDC. The sibling mechanism — index rebalancing, where the same ETFs are
forced to trade a named list on a named day — is the ONLY VN mechanism that has paid in this
lab (`vn-index-add`, +2.21%/trade, volume 1.67× on E−1, PARKED-FORWARD), and it paid with a
**non-price volume fingerprint**. This campaign asks whether the *continuous* version of that
forced flow carries information or pressure.

Two competing predictions, both frozen, both with their prior stated:

* **H-persist (primary)** — creation flow is autocorrelated (foreign allocation waves arrive
  through Thai DR / Korean / Taiwanese feeder demand, and an AP that created yesterday is
  likely creating tomorrow). Net creation over the last 5–20 sessions therefore predicts a
  POSITIVE VN30 return over the next 5–20 sessions. Long-only expression: an E1VFVN30
  long/flat book. **Prior: weak-positive** (the only VN mechanism that has paid is a
  forced-ETF-flow mechanism).
* **H-reverse (declared, ≤2 looks)** — forced buying is temporary price pressure that reverts:
  heavy creation predicts a NEGATIVE forward return, heavy redemption a bounce. The long-only
  expression is "buy after heavy redemption". **Prior: AGAINST.** "Dumps continue" has now been
  confirmed six times on VN and four times on crypto (`GRAVEYARD.md`); this leg is declared so
  that a positive result is interpretable, and it is expected to fail.

### Why it may be nothing (written before running)
1. **Flow chases returns → mom20 in disguise.** The nearest corpse, `khối ngoại mua ròng`
   (`vn-flow-fundamental-2026-09`), died exactly here: a price-only control reproduced **445%**
   of its gap. G2(g) is decisive and is scored as a hard BAR-A item.
2. **The dose is mechanically tiny.** Pre-freeze measurement (§3-D): F20/ADV60 has sd ≈ 0.21–0.29
   *days of VN30 basket turnover* over 20 sessions ≈ **~1% of one day's VN30 turnover per day**.
   No price-pressure story can survive that; only an *information* channel could pay. A pressure
   result (h=5 alive, h=20 dead) would therefore be a red flag for an artifact, not support.
3. **AP pre-hedging.** The AP buys the basket *before* the swap; VSDC publishes *after*. By
   `usable_from` (1 session after the swap in 768/1035 measured E1 cases) the pressure is spent.
4. **2020–21 carries everything** on VN (three campaigns in a row). ex-2020&21 is a hard bar.
5. **n_eff is small.** E1VFVN30 is 1.52 bn of the 3.7 bn units ever created across 12 ETFs; the
   "flow series" is largely one fund's AP desk. 96 state switches in 11.6 y ≈ 8/yr.
6. **Redundancy with the franchise.** If creation clusters in up-trends, the flow state is the
   SMA200 state wearing a different hat → kill-type 4. Measured explicitly (§7-B8).

### GRAVEYARD-CHECK
| Corpse | Why this is (or is not) different |
|---|---|
| `Khối ngoại mua ròng 60d/ADV` — KILL 4 (price control 445%) | Different variable: that was **discretionary** secondary-market foreign buying of *stocks*; this is **forced primary-market** creation of *ETF units*, an accounting event, not a trade decision. Same failure mode is nevertheless the #1 expected outcome → G2(g) is a bar item, and the discretionary series is *also* a residualisation control (§7-A5) so the two can be told apart. |
| `PEAD / earnings timeliness` — KILL 4 (calendar) | Those variables turned out to be functions of the *date*. Rule 7l is executed pre-freeze in §3-C: the flow state has R² ≤ 0.032 on calendar dummies and notices land on 65% of sessions with no weekday/day-of-month clustering → **the variable is not a date**. |
| `Post-limit-down bounce` / `dump-on-volume` / `crash bounce` ×6 | This is the prior AGAINST H-reverse. Declared, ≤2 looks. |
| `vn-index-add` — PARKED-FORWARD 6/8 | The sibling that *paid*. Different in that index-add is a discrete, scheduled, named-list event; this is continuous and unscheduled. If this campaign pays, the two must be checked for double counting (both are "ETF forced flow"). |
| `SMA200 overlay on E1VFVN30` — TRANSFERS (DD-claim) | The incumbent book on the same vehicle. **This campaign must beat it or be declared redundant with the franchise (kill-type 4).** |
| `vn-composite-bookdd` — KILL 4+2, "hướng composite-làm-sổ ĐÓNG" | Unrelated axis (financial statements), but supplies the lab prior that *every* VN book so far loses to VN-Index outside 2020-21. |

---

## 2. DATA (frozen sources; every path read-only)

| What | Path | Range used | PIT rule |
|---|---|---|---|
| VSDC creation/redemption notices | `data_store/stock_vn_alt/etf_flow/vsdc/<SYM>.parquet` (12 ETFs, 3 994 notices) | 2014-10-16 → 2026-09-03 | **`hlbot.data.vn_etf_flow.usable_from(published_ts, sessions)`** — the shipped helper, not a re-implementation. Notice posted before 14:30 VN on D → usable at the CLOSE of D; at/after 14:30 → next session; stamp exactly 00:00:00 (7 legacy 2014 notices) → next session. `effective_date` is NEVER used as availability. |
| ETF / index / stock prices | `data_store/stock_vn/<SYM>/1d/*.parquet` | VN30 2012-02-06→2026-09-04; E1VFVN30 2014-10-06→2026-09-04; stocks →2026-08-28 | close of day t is known at close of day t. Prices are **adjusted** (split+dividend) and in thousand VND → ×1000 to VND. E1VFVN30 hold is therefore a **total-return** proxy; VN30 is a **price** index (dividends ≈1–2%/yr are absent from the index but affect all quintiles equally, so they cancel in a spread). |
| VN30 PIT membership | `data_store/stock_vn/_meta/index_membership_snapshots.csv` | 31 snapshots 2012-02-06 → 2026-08-03 | basket in force on t = last snapshot with `effective_date` ≤ t. |
| Stock-level foreign net buy (control) | `data_store/stock_vn_alt/foreign/<SYM>.parquet` (`net_val`, VND) | 2008→2026-08-28 | end-of-day publish → usable from t+1 (shift 1), as in §2c of DATA.md. |
| ETF's own foreign net buy (parallel channel) | `data_store/stock_vn_alt/foreign/E1VFVN30.parquet` | 2014-10-06→2026-09-04 | shift 1. |
| VanEck VNM NAV/AUM (parallel channel) | `data_store/stock_vn_alt/etf_flow/vaneck/VNM.parquet` | 2009-08-11→2026-09-03 | as-of US close of D → usable on VN session **D+1**. |

**Exclusions frozen:** only rows with `parse_ok == True` **and** `kind == "swap"` enter the flow
(this drops the 8 non-swap notices flagged in `PROBE.md` §2 and the 3 unparsed E1 rows). The two
known units-consistency breaks (E1 #100 = a 500 k *registration* not a swap; FUEVFVND 2026-04-15
−16.2 M with no matching notice) do not enter, because the flow is built from
`units_created − units_redeemed`, not from Δ`units_outstanding`.

**Data gate (must PASS before the run; if any fails → BLOCKED-DATA, no numbers):**
1. VSDC store present with the `{"event":"done","group":"vsdc"}` marker in `_meta/manifest.jsonl`.
2. E1VFVN30 last **usable** date ≥ 2026-08-28.
3. VN30 last bar ≥ 2026-08-28; E1VFVN30 last bar ≥ 2026-08-28.
4. VN30 membership snapshots ≥ 30 with a basket of 30 names in force at the end.

---

## 3. PRE-FREEZE DESCRIPTIVE MEASUREMENTS (run BEFORE this document was frozen; no signal→return)

Script: `scratch/probe_prefreeze.py`. Window 2015-01-05 … 2026-08-28, 2 908 sessions.

**A. Coverage.** 3 963 parse_ok swap notices across 12 ETFs; 0 with an undefined `usable_from`;
12 events (FUEABVND, pre-listing) have no ETF close and are dropped.

**B. Frequency.** ≥1 usable notice on **64.7%** of sessions (all ETFs) / **51.9%** (E1VFVN30 only);
mean 1.36 notices/session, max 12. This is a step function with gaps, not a dense daily panel —
which is what a *forced-flow* test wants.

**C. Rule 7l — the variable is NOT a date.**

| cut | share of sessions with a notice | mean daily flow (tỷ VND) |
|---|---|---|
| Mon / Tue / Wed / Thu / Fri | 0.700 / 0.579 / 0.632 / 0.657 / 0.670 | −1.9 / −2.0 / +6.5 / −1.1 / +0.9 |
| day-of-month 1-5 … 26-31 | 0.603 / 0.614 / 0.654 / 0.669 / 0.662 / 0.676 | +5.2 / −4.6 / −3.2 / +3.5 / +0.6 / +1.9 |
| months (12 buckets) | 0.542 … 0.711 | −24.5 … +19.5 |

R² of the frozen **state** (d20>0) on calendar dummies (month + weekday + day-of-month bucket)
= **0.011 – 0.032** across the three flow series; adding *year* dummies only reaches 0.10–0.15
(that is regime drift, not a calendar). A date-only book cannot mimic this state series →
**7l PASSES**, and the zero-line may therefore be a turnover-matched random-state null (7k)
rather than a same-calendar-day null.

**D. Magnitude (this is the economic headline and it is bad for the pressure story).**
VN30 basket ADV60 over the window: median 1 769 tỷ VND/session, mean 3 402 tỷ. The dose
F20/ADV60 has sd 0.212 (E1) / 0.286 (all ETFs) and max 1.38 — i.e. **20 sessions of net ETF
creation are typically worth ~0.2 of ONE day of VN30 basket turnover (~1% of daily turnover)**.
Written down before any return is computed: a mechanical price-impact story is *implausible* at
this size; only an information/allocation-wave story can pay.

**E. Base rates (this is how the threshold below was chosen — exposure/turnover only, no returns).**

| series | share d20 > 0 | switches (11.6 y) | share d20 > trailing median(250) | switches |
|---|---|---|---|---|
| E1VFVN30 | 0.449 | 96 | 0.485 | 117 |
| all 12 ETFs | 0.517 | 91 | 0.479 | 91 |
| VN30 trackers | 0.463 | 98 | 0.473 | 106 |

Both candidate thresholds give a sane low-frequency book (~8 switches/yr, 45–52% exposure).
**`d > 0` is frozen** as the single threshold: it is the mechanically meaningful line (net
creation vs net redemption), it is the one a person can apply by hand, and it costs fewer
switches. The trailing-median variant is NOT run.

---

# ===== FREEZE =====

## 4. THE FLOW SERIES (frozen definitions)

For every parse_ok swap notice `i` of ETF `e`:

```
net_units(i)  = units_created(i) − units_redeemed(i)                       # CCQ
u(i)          = usable_from(published_ts(i), sessions=VN30 calendar)       # shipped helper
flow_vnd(i)   = net_units(i) × close_e(u(i)) × 1000                        # VND; NAV proxy = ETF CLOSE
F_S(D)        = Σ_{i ∈ S, u(i)=D} flow_vnd(i)      for a set of ETFs S; 0 on days with no notice
```

`close_e(u)` is the ETF's own last close on or before `u` (≤10 calendar days stale, else the
event is dropped). **The NAV proxy is the ETF's market close, not NAV** — declared: E1VFVN30
close vs NAV has TE 13%/yr daily (`vn-etf-overlay` DATA-fact), which is noise on a *value*
weighting and cannot create a sign.

Denominator (PIT, shift-1 so the day itself is never used):
```
ADV60(t) = rolling60_mean( Σ_{s ∈ VN30 basket in force at t} close_s×1000×volume_s ).shift(1)
```
Dose, in units of *days of VN30 basket turnover*:
```
d_k^S(t) = ( Σ_{j=t-k+1..t} F_S(j) ) / ADV60(t)          k ∈ {5, 20}
```

**Flow-series variants, declared once (3 independent signals):**
* **S-E1 (PRIMARY)** — E1VFVN30 only. Longest history (2014-10), dominant fund, one AP ecosystem.
* **S-ALL** — all 12 HOSE ETFs in the store.
* **S-V30** — the four VN30-tracking ETFs only (E1VFVN30, FUEMAV30, FUEKIV30, FUESSV30); this is
  the most faithful to "forced order flow **on VN30**", but only E1VFVN30 exists before 2020.

**Parallel foreign-channel series (declared, ≤2 looks each):**
* **P-VNM** — VanEck VNM: `shares_out = aum/nav`; `flow_usd(D) = Δshares_out(D) × nav(D)`, usable
  on VN session D+1; dose = Σ20 flow_usd / mean60(aum). Dimensionless → **no FX assumption**.
* **P-FOR** — E1VFVN30's own SSI foreign `net_val` (VND), shift 1; dose = Σ20 net_val / ADV60.

---

## 5. EXECUTION / COST MODEL (frozen; bit-identical to `vn-etf-overlay-2026-09`)

* Decide at the close of t → **fill at the close of t+1** → the position earns `r(t+2)`
  (`BASE`, i.e. `shift(2)`, exactly the overlay's convention). `FAST = shift(1)`,
  `SLOW = shift(3)` are the declared sensitivity lags.
* **T+2**: a sell fill is postponed until ≥ buy-fill-day + 2 trading sessions.
* Cost per side charged on the fill day. ETF, tier A, MEDIAN level:
  commission 0.15% + half-spread 0.05% per side, **plus 0.10% transfer tax on the sell**
  → buy **0.20%**, sell **0.30%**, **RT 0.50%**. Sensitivity `RT 70bps` = buy 0.30% / sell 0.40%.
* Cross-section (VN30 stocks) uses the lab's VN stock frictions verbatim
  (`research/opus5-sweep-2026-08/vn-factors/vn_sim.py`: lag 1, min_hold 2, price-limit blocking,
  cost_buy 0.15% / cost_sell 0.25%).
* Sharpe = mean/sd of the per-trading-day net series (flat days = 0.0) × √252, rf = 0.
* **Money units are mandatory (7h)**: every book is reported as *100 triệu VND →  X triệu*, per
  half and overall, next to Sharpe/CAGR/maxDD.

## 6. WINDOW AND SPLIT (frozen)

* Evaluation window: **2015-01-05 → 2026-08-28** (2 908 sessions, 11.54 y). Start = first session
  of the year after 60 sessions of E1VFVN30 flow history exist (first usable notice 2014-10-20);
  end = last session on which the *whole* stack (VN30, E1VFVN30, member ADV, member foreign flow)
  exists. Every book — candidate, hold, overlay, null — is evaluated on this identical window.
* Split: **TRAIN 2015-01-05 … 2019-10-17** (lab standard cut, ~4.8 y) · **TEST 2019-10-18 …
  2026-08-28** (~6.9 y). "Both halves" = TRAIN and TEST.
* Per-year table and an **ex-2020&21** table (calendar years 2020 and 2021 dropped from the daily
  series and the remainder re-compounded) are mandatory for every book.

## 7. THE LOOKS (frozen, complete; nothing may be added after a number is seen)

### BAR-A — signal level (does the variable carry information?)
| id | look |
|---|---|
| A1 | Quintile spread of forward VN30 return, sorting sessions on `d20^E1`, horizon h=20; TRAIN and TEST. Overlapping windows → **circular block bootstrap, block = h, 200 draws** for the null and the z. |
| A2 | Same at h=5 with `d5^E1`. |
| A3 | Spearman IC of `d20^E1` vs forward VN30 h=20 (and h=5), reported with a block-bootstrap sd. |
| A4 | **G2(g) PRICE-BASELINE CONTROL**: rebuild A1 verbatim but sort on `mom20(VN30)` (and `mom5`), matched count, same window. `repro = spread_price / spread_flow`. |
| A5 | **Residualisation**: OLS `d20^E1 ~ 1 + mom5 + mom20 + foreign20` where `foreign20` = Σ20 of the PIT-VN30-member SSI foreign `net_val` / ADV60 (shift 1). Rebuild A1 on the residual. `retain = spread_resid / spread_flow`. |
| A6 | **Crash-strip vs null-strip (7g)**: drop the 20 best pnl days of the TEST book and of *each* null draw; compare the stripped book with the stripped-null distribution. |

**BAR-A scoring (mechanical).**
* **A-i** TEST spread > 0 **and** > the matched-null mean, TRAIN likewise; if `|TRAIN spread| <
  0.5 × sd(null TRAIN)` → `TRAIN-INCONCLUSIVE` (7e dead zone, neither pass nor fail — recorded and
  counted as a FAIL for the bar but reported as inconclusive).
* **A-ii** `retain ≥ 0.50` (A5).
* **A-iii** `repro < 0.70` (A4). Per 7k: if the raw gap is ≤ 0 the ratio is **not scored** — the
  cell prints "not scorable" and A-iii fails.
* **A-iv** stripped book ≥ stripped-null mean (A6).

### BAR-B — the book (money)
| id | look | counts as an independent trial (7j)? |
|---|---|---|
| B1 | **PRIMARY**: state = `d20^E1(t) > 0` → long E1VFVN30, else flat. BASE lag, T+2, MEDIAN cost. | **yes** |
| B2 | benchmark: buy & hold E1VFVN30 on the same window (one entry cost) | no (benchmark) |
| B3 | benchmark: `SMA200(VN30) → execute E1VFVN30`, same lag/cost/T+2 (the franchise incumbent) | no (benchmark) |
| B4 | **matched null (7k)**: the PRIMARY state series' spells (alternating long/flat, with their lengths) are randomly re-ordered — this preserves the exposure share and the switch count **exactly** — 200 seeds. Turnover of the null is reported next to the book's. | no (null) |
| B5 | variant flow series **S-ALL**, same book | yes |
| B6 | variant flow series **S-V30**, same book | yes |
| B7 | variant horizon **`d5^E1 > 0`**, same book | yes |
| B8 | **REDUNDANCY**: (a) corr and agreement of the flow state with the SMA200(VN30) state; (b) book = `SMA200 AND flow>0`; (c) book = `SMA200 OR flow>0`. Does the flow filter ADD anything to the incumbent? | yes (one trial: "flow as an overlay filter") |
| B9 | cost sensitivity **RT 70bps**; lag sensitivity FAST/SLOW; T+2 on/off | no (nested) |
| B10 | **7i fill bracket** — reported **only if a friction HELPS** (T+2-on > T+2-off, or SLOW > BASE): fills at CLOSE (base), OPEN, ADVERSE (buy at the day's HIGH, sell at the LOW) and FAVOURABLE (buy LOW / sell HIGH) | no (nested) |
| B11 | per-year + ex-2020&21 for B1/B2/B3 | no |
| P1 | parallel channel **P-VNM** book (state = dose > 0) + its quintile spread | yes |
| P2 | parallel channel **P-FOR** book (state = dose > 0) + its quintile spread | yes |
| R1 | **H-reverse**: state = `d20^E1 < 0` → long (buy after net redemption). Prior AGAINST. | yes |
| R2 | **H-reverse** signal level: the A1 spread with the sort reversed (Q1−Q5). | no (mirror of A1) |
| X1 | **cross-section**: on sessions in the top quintile of `d5^ALL`, rank PIT VN30 members by `w_i / ADV20_i` where `w_i` = the member's share of trailing-60-session basket turnover (**declared approximation** — shares-outstanding is not in the store, so the brief's "mcap-proportional capped 10%" is replaced by a *liquidity-proportional* weight, which is PIT over the whole window; the cap is applied at 10% all the same); long the top tercile EW, hold 20 sessions, vn_sim frictions; vs the same turnover-matched null. | yes |
| X2 | X1 mirror: the same book on heavy-**redemption** sessions | yes |
| X3 | X1 with hold = 5 sessions | no (nested) |
| X4 | X1 price-baseline control: rank members by `mom20_i` instead of the dose | no (control) |

**BAR-B scoring (mechanical).**
* **B-i** the PRIMARY book beats **hold** on Sharpe AND maxDD in **both** halves **OR** beats the
  **SMA200 overlay** on Sharpe AND maxDD in both halves. Failing both → kill-type 4
  (*redundant with the franchise*).
* **B-ii** at RT 70 bps, the TEST CAGR still exceeds the matched-null mean.
* **B-iii** ex-2020&21 excess over hold > 0.
* **B-iv** `DSR > 0.95` at the declared independent trial count.

**Multiplicity budget (7j).** Independent trials = **10** (different SIGNAL or UNIVERSE):
B1, B5, B6, B7, B8, P1, P2, R1, X1, X2. Nested cells (cost levels, lags, T+2 on/off, fill
bracket, h=5 vs h=20 inside a signal-level look, controls) are NOT counted as independent but are
counted in the "all cells" number, and DSR is reported at **n ∈ {4, 10, all-cells}** with n = 10
being the bar. Trial Sharpes fed to DSR = the daily excess-vs-hold Sharpe of every declared cell.

## 8. VERDICT MAP (frozen)

```
nA = #{A-i..A-iv}, nB = #{B-i..B-iv}
nA == 4 and nB == 4                    -> PROMISING
nA == 4 and nB <  4                    -> TRANSFERS-AS-SIGNAL
nA == 3 and A-iii and A-iv             -> PARKED   (resurrection trigger written in FINDINGS)
otherwise                              -> KILL
kill-type, in priority order and reported additively ("KILL 4+1"):
  4  if A-iii fails (a price-only control reproduces ≥70%) OR B-i fails only against the overlay
  3  if A-iv fails (the edge is 20 days)
  2  if the gross spread/book is positive but the net book is at or below the matched null
  1  otherwise (zero-info gross)
```
The **primary look (B1) is the verdict**; everything else is evidence. STAGE-1 language only:
this campaign may say "worth researching further" or "dead", never "validated".

## 9. EXPECTED FAILURE MODES (frozen predictions; scored honestly in FINDINGS)
1. *Most likely*: G2(g) reproduces most of the spread → KILL 4, the third VN "non-price variable"
   to turn out to be momentum (foreign flow 445%, PEAD 116%, timeliness 91%).
2. The state series is ~the SMA200 state (agreement > 0.7) → KILL 4 against the franchise.
3. Gross spread positive at h=20, dead at h=5 → *information*, not pressure — the only outcome
   that would be interesting, and the one §3-D says is the only one physically possible.
4. Everything lives in 2020-21 → B-iii fails.
5. H-reverse pays → treat with suspicion, check it is not just "buy after a drawdown".
6. A friction helps (T+2 or SLOW) → 7i bracket, and if the ADVERSE end ≤ 0 the cell cannot be
   certified regardless of the headline.

## 10. DELIVERABLES / PROTOCOL
`PREREG.md` + `PREREG.sha256` (frozen now) → `harness.py` → **one** TEST run (`nohup`,
`out_run.txt`) → `results.csv` + `verdict.json` written by the harness → `FINDINGS.md`.
No `git commit`; nothing is written to `data_store/`, `configs/`, `hlbot/`. Any deviation from
this document is written to `DISCLOSURES.md` with the reason and its direction of effect.
