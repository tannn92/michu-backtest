# PRE-REGISTRATION — WYCKOFF-VN-PANEL-2026-09

**Drop-in re-run of the frozen Wyckoff S2-SOS-long (cell "flat-state") on the FULL
Vietnamese equity panel.** Frozen 2026-09-03 **BEFORE any Wyckoff number of this campaign
exists**. This is a **COHORT/VENUE EXTENSION, not a redesign**: zero detector parameter is
touched, the S2-SOS-long definition is inherited verbatim, and the only new code is a
market **ADAPTER** (VN data schema + VN execution/accounting) declared in §6.

Stage: **Tier-1 / STAGE 1 event-study**. michu has **no VN venue**. Nothing here can
authorise a config change, capital, or any live action. Mainnet OFF.

---

## 0. WHY THIS CAMPAIGN EXISTS (resurrection trigger + what is genuinely new)

GRAVEYARD row: `Wyckoff daily S2-SOS (flat-state) | PARKED | ... C1 nested 100% trong C0
(không phải bằng chứng độc lập); C2 HL-native ÂM ở liquidity ≥$1M ... | Hồi sinh: G4 QA
repro; forward-only ...` (`research/wyckoff-cohorts-2026-08/`).

State of the evidence being re-judged:
* **C0** (682 Binance perp, published): S2-SOS-long, cell B (flat), $1M guard, NET →
  n=150, PF_net 1.84, expR_net **+0.545**, ShA +1.15 → POSITIVE.
* **C1** (Binance ≥2024 listings): n=32, expR_net +0.641 — but the pre-declared nested
  check found **0/197 events outside C0**: C1 is a coin-age re-slice of C0, **not** an
  independent replication.
* **C2** (HL-native, the venue michu actually trades): n=11, expR_net **−0.493** at the
  $1M guard; the positive part lives entirely **below** $1M/day → kill-type 2 for HL.

So the item has **exactly one genuinely independent replication attempt to date, and it was
negative at investable liquidity.** What is new here: **Vietnam** — a different asset class
(single-name equities), a different microstructure (price-limit bands, T+2/T+3 settlement,
retail-dominated, no practical single-name shorting), a different cost regime (~40bps RT vs
13bps RT), a different sample era (2004→2026 vs 2019→2026), and a **survivorship-controlled**
panel (18% of series end early). If a "range-boundary supply-absorption" mechanism is real,
it should not care which continent the range is on. This is the cheapest available
independent replication and it closes the Wyckoff-VN file either way.

**This campaign does NOT re-litigate a KILL** — the item is PARKED, and this is a new-venue
replication, which is exactly the kind of evidence the epitaph asks for.

---

## 1. INHERITED FROZEN DEFINITION (verbatim, cited — nothing redefined here)

**DETECTOR** = `research/wyckoff_swing_test.py`, imported as a module, **ZERO edits**,
exactly as `wyckoff-pristine/pristine_test.py` and `wyckoff-cohorts-2026-08/cohorts.py` do.
Used: `indicators()`, `build_flags()`, `find_setup()` and ALL frozen constants:
`RANGE_LOOKBACK=60, VOL_MA=20, ATR_N=20, WIDTH_MAX=0.45, TREND_MAX=0.20,
SPRING_UPPER=0.50, TEST 1-5, LPS 1-8, SOS_SPREAD=1.5×ATR20, SOS_VOL=1.5×vol_ma,
STOP_BUF=0.5×ATR20, SMA_N=200, ENABLE_ADDENDUM=False`.

**S2-SOS-LONG source of truth** (frozen 2026-07-02) = `research/wyckoff-swing-prereg.md`
§"Mechanical definitions" → "S2 — SOS + LPS (Phase-D long)":
1. SOS bar closes `> RH` with bar range `≥ 1.5×ATR20` **and** volume `≥ 1.5×vol_ma`;
2. LPS within the next 1–8 bars = a pullback whose low holds **above RH** on volume `< vol_ma`;
3. entry = next bar's open after the LPS; stop = LPS low − 0.5×ATR20;
4. target = entry + (RH − RL), or exit on close back below RH.
Code realisation = `wyckoff_swing_test.py:208-218` (`find_setup`, `fam="S2_sos"`).
Ambiguity resolutions **A1–A9** of that file's docstring are part of the frozen spec.

**ARBITER LOCKS 1–10** (`wyckoff-swing-prereg.md`) inherited UNCHANGED, in particular
#1 primary = S1+S2 (no addendum), #8 report S2-alone, #9 **LONGS-ONLY**.

**SEQUENTIAL BOOK (inherited convention, PRIMARY):** the sim runs WHOLE — S1/S2 longs and
S3/S4 shorts all active and competing for the single position slot — and `S2_sos` longs are
FILTERED OUT afterwards for the verdict. Identical to `pristine_test.py:122` /
`cohorts.py`. Running S2 alone would change which setups get taken = a redesign; it is not
done in the PRIMARY. Because VN has no practical single-name shorting, a **longs-only book**
(shorts never occupy the slot) is declared **a priori** as a named sensitivity leg (§9-L6);
it is reported next to the primary and its disagreement, if any, is disclosed in the
headline. It **cannot** create the verdict.

---

## 2. HYPOTHESIS + MECHANISM (Foundation-Analyst field, required)

**H:** A Wyckoff SOS+LPS breakout-and-hold on DAILY bars has positive net expectancy in R on
the LONG side of Vietnamese equities, and it earns it in the **empty seat** — names/periods
where that stock's own SMA200 trend-overlay holds no position.

**MECHANISM (why predictability could exist):** the SOS bar is a supply-absorption event
(wide spread + ≥1.5× normal volume closing above a 60-bar range top); the LPS is the retest
that fails to bring supply back. In a name with no established SMA200 uptrend that
transition is the FIRST evidence of a regime change, so it carries information the overlay
cannot yet hold. Where the name is already above SMA200 the same event is redundant with the
trend the overlay already monetises — the A/B asymmetry observed 3/3 in crypto cohorts.
Family: behavioural / microstructure — range-boundary liquidity absorption.
**VN-specific prior in FAVOUR:** a retail-dominated market with binding short-sale
constraints cannot arbitrage away an over-supply/absorption asymmetry on the long side, and
the ±7% price-limit band mechanically *creates* multi-day absorption sequences.
**VN-specific prior AGAINST:** 40bps round-trip (3× the crypto 13bps) and the T+2/T+3 lock
both attack a stop-based swing book directly.

**FAILURE MODES EXPECTED (declared before any number):**
(a) the whole thing is VN's structural long drift — killed by the drift-matched null;
(b) net-negative purely on the 40bps cost + the T+2 lock (kill-type 2), i.e. gross>0 net<0;
(c) n concentrated in illiquid UPCOM names where 1 tỷ VND/day ≈ US$38k = not investable
    (the C2/HL failure mode reproduced on a second venue);
(d) the tail is carried by <10 trades (crash-strip kills it);
(e) it works only pre-2015 (a different, thinner market) and dies in the modern era.

---

## 3. DATA + PANEL (PIT, survivorship-controlled)

Source: `data_store/stock_vn/<SYM>/1d/YYYYMM.parquet` (ts ms, prices in THOUSAND VND),
listing meta `data_store/stock_vn/_meta/listing_20260902.csv`.

Panel builder = `research/vn-graveyard-transfer-2026-09/vn_store.py`, imported **verbatim,
zero edits** (it is the frozen data layer of the parent VN campaign; using it makes this
campaign's panel bit-identical to the one whose zero-line and null constants are cited).
Rebuild executed BEFORE this freeze; the printed build facts are DATA facts, not results:

```
[vn_store] symbols kept 1608 (skipped 130) · sessions 5636 · 2004-01-05..2026-08-28
[vn_store] stock-days 4,394,022 · FILLED (no print, ffilled close, vol 0) 890,646 = 20.3%
series ENDING early (delisted/suspended) = 287/1608 (18%)   <- survivorship control
price-limit locks: UP 1.51% of stock-days, DOWN 1.26%
```
Venues kept: HSX 403 · HNX 299 · UPCOM 741 · DELISTED 165.

**BAR CONVENTION (the key schema decision, inherited in spirit from
`pristine_test.load_panel_symbol`):** the crypto loader drops interior halt rows
(`df = df[df["trades"] > 0]`) and runs the detector on **REAL bars only**. The VN analog is
`panel["traded"] == True` (a real print on that session). So each symbol's frame =
its real sessions only, with the panel's `open/high/low/close/volume` (which are the true
tape values on traded sessions; on filled sessions the panel sets H=L=C and vol=0, and those
rows are dropped here). `quote_vol = close × volume` in VND.
Rationale, declared: keeping vol=0 filled bars would manufacture fake "volume < vol_ma" LPS
bars — i.e. it would silently redefine the detector. Dropping them is the inherited
convention, not a new choice.

**MEMBERSHIP (PIT, declared before counting any trade):**
* symbol `type == STOCK` in the listing meta (no ETF/CW/BOND/FU), and
* **≥ 250 real bars** (detector warmup 82 + SMA200 headroom).
Pre-freeze DATA fact (counts only, no Wyckoff number): **1,499 of 1,608 symbols qualify**
(HSX 396 · HNX 299 · UPCOM 667 · DELISTED 137), **3,488,339 real bars**.

**COHORTS (survivorship check, pre-declared):**
`HSX` · `HNX+UPCOM` · `DELISTED`. The DELISTED bucket is the survivorship control: a
long-only setup study on names that survived to 2026 is biased IN FAVOUR, and this bucket
measures how much.

---

## 4. CELLS = OVERLAY STATE (inherited verbatim from wyckoff-pristine §STRUCTURAL CELLS)

Assigned at the **DECISION bar t = (entry bar − 1)**, all causal. `sma` = `indicators()`
`sma200` (200-bar SMA of close, `.shift(1)`); `c = close[t]`:
* **CELL A** = sma exists AND `c > sma` → LONG-STATE (overlay already long)
* **CELL B1** = sma is NaN → flat-state, overlay cannot exist yet
* **CELL B2** = sma exists AND `c ≤ sma` → flat-state, overlay is out
* **CELL B = B1 + B2 = FLAT-STATE = the empty seat = the DECISIVE cell.**
The cell uses the **STOCK'S OWN SMA200** (per-name overlay analog), exactly as the original.
Note `sma200` is computed on the symbol's REAL-bar index (§3), i.e. 200 traded sessions.

**VN-NATIVE SENSITIVITY CELL (declared a priori, reported, cannot create the verdict):**
`M-FLAT` / `M-LONG` = VNINDEX close vs its own 200-session SMA at the decision bar
(market-level overlay state). This answers "is the empty seat a per-name or a market
property in VN?" It is a 4th reported lens, not the unit of verdict.

---

## 5. LIQUIDITY GUARD (inherited shape, VN-denominated legs declared a priori)

A trade counts only if, at its decision bar t, the trailing-30-real-bar **MEDIAN** quote
volume (causal, bars t−30..t−1, `.rolling(30).median().shift(1)`) ≥ threshold, in VND:
* **PRIMARY / DECISIVE : 1,000,000,000 VND/day (1 tỷ)** — the threshold named in the task.
* ROBUSTNESS LEG 1 : 5 tỷ VND/day
* ROBUSTNESS LEG 2 : 20 tỷ VND/day
* CONTEXT LEG : 0 (no guard) — context only, can NEVER create a verdict.

**MANDATORY DISCLOSURE, made before the run (checklist 7c — order size):** 1 tỷ VND ≈
**US$38k/day**, 5 tỷ ≈ US$190k, 20 tỷ ≈ US$760k. The inherited crypto guard was **US$1M/day**
≈ **26 tỷ VND**, so the leg closest to the inherited guard is the **20 tỷ** leg, and the
PRIMARY VN leg is ~26× **looser** than the crypto primary. At 1 tỷ/day a realistic order
(1–2% of daily turnover) is 10–20 triệu VND ≈ US$400–800: the primary leg is
**capacity-microscopic** and must be read as an information test, not a deployable book.
Pre-freeze DATA fact: 26.1% / 13.2% / 6.2% of real stock-days clear 1 / 5 / 20 tỷ.

---

## 6. VN ADAPTER — EXECUTION + ACCOUNTING (the ONLY new modelling; detector untouched)

The detector's `simulate()` models a crypto perp: symmetric bps fees, no settlement lock, no
price-limit halt. VN needs three additions. Per the task, the detector file is **not edited**;
the adapter reimplements `wst.simulate` as `vn_simulate()` with these frozen rules, and the
port is proven faithful by an **ABORT-CHECK** (§6E).

**6A. Costs** (charged on notional, both legs; the crypto formula shape is kept):
`frac_net = (X/E)·(1−c_sell) − (1+c_buy)`; `R_net = [(X−E) − (c_buy·E + c_sell·X)] / R`.
* **COST-PRIMARY (verdict): buy 15 bps, sell 25 bps** = brokerage 0.15%/side + 0.10% sell
  transfer tax → **40 bps round trip.**
* COST-BRACKET: 25 / 25 bps (= 50 bps RT, the `wyckoff-fable` VN convention "0.25%/side").
* COST-2× (battery): 30 / 50 bps (= 80 bps RT).
* COST-ZERO: gross discriminator, reported everywhere as `*_gross`.

**6B. Settlement lock (T+2 / T+3).** Inherited from `vn-factors/run_factors.py:19-29`:
first sellable session is **T+3 before 2022-08-29** and **T+2 from 2022-08-29**. A position
opened on real-session index `e` may be sold only on sessions `j ≥ e + mh(date_e)`, with
`mh ∈ {3, 2}`. Sessions are counted in the symbol's REAL-bar index (a session on which the
name did not print is a session on which it could not be sold either).

**6C. Price-limit blocks.** From the panel's `lim_up` / `lim_dn` (per-exchange band, ±5→7%
HSX, ±7→10% HNX, ±10→15% UPCOM, widened 2013-01-15; DELISTED gets the narrowest = HSX
schedule; lock detected at ≥98.99% of the band):
* **BUY blocked** on a limit-UP session → the entry is **abandoned** (the setup is skipped,
  scan continues at t+1, exactly as the inherited loop does for a degenerate plan).
* **SELL blocked** on a limit-DOWN session.

**6D. Exit path under the two blocks (frozen, conservative):** the trigger scan is the
inherited one — for `j` from the entry bar onward: SL if `L[j] ≤ stop` (priority), else TP if
`H[j] ≥ tgt`, else structural exit if `C[j] < RH_s`; if none fires, mark-to-market at the
final close (inherited A8). **New:** when the first trigger fires at bar `j`, the sale
executes at the first session `j' ≥ max(j, e + mh)` with `not lim_dn[j']`; the fill price is
the trigger price (`stop` / `tgt` / `C[j]`) if `j' == j`, and **`O[j']` (the open of the
first session the stock can actually be sold)** if `j' > j`. This is deliberately
conservative: it hands the book the gap risk of the settlement lock and of a limit-down
sequence, which is exactly what a real VN participant eats. If no `j'` exists before the end
of the series, the position is marked at the final close (reason `EOD-LOCKED`).

**6E. ABORT-CHECK (faithfulness of the port).** `vn_simulate()` run in **CRYPTO-PARITY MODE**
(`c_buy = c_sell = 6.5 bps`, settlement lock OFF, limit blocks OFF) must return a
**bit-identical trade list** to `wst.simulate()` on the same VN frames, for a fixed
pseudo-random sample of **300 symbols (seed 20260903)** — same n, same family, same entry
dates, same `R_net` to 1e-12. Any mismatch = **the campaign ABORTS and is reported as a port
failure**, exactly as the C0 reproduction check governed `wyckoff-cohorts`.

**6F. Entry delay leg.** Battery leg `delay+1`: entry at `O[t+2]` instead of `O[t+1]`
(one extra session between the signal and the fill), all else identical.

---

## 7. METRICS (frozen definitions — no metric chosen after seeing a number)

Per (cohort × cell × family × guard × cost), gross AND net:
`n, win rate, PF_gross, PF_net, expR_gross, expR_net, median R_net, sum frac_net,
top-contributor share, sharpe_trade, sharpe_ann`.

* **PF is computed in R UNITS** — inherited verbatim from `pristine_test.agg` and from the
  `wyckoff-cohorts` resolution of exactly this ambiguity (PREREG §1 inheritance beat the
  frac-unit parenthetical there). `pf_frac_*` is reported as a secondary column and
  **never** participates in the judgment rule. (Checklist rule: units declared up front.)
* `sharpe_trade = mean(R_net)/std(R_net)`; `sharpe_ann = sharpe_trade × sqrt(n/years_span)`,
  `years_span` floored at 0.5. **DECLARED LIMITATION (inherited):** trades from different
  names overlap in time and are cross-sectionally correlated, so `sharpe_ann` is
  OPTIMISTIC; it is a screening statistic, never a deployment claim.
* `sign(0)` convention (checklist #5): a trade with exactly `R_net == 0` counts as a LOSS in
  win-rate and contributes 0 to PF numerator and denominator.
* Pool for every cross-sectional statistic (checklist #1): **MEMBERS** = the trades that pass
  the guard leg being reported. No full-panel pooling anywhere.

**NULL / ZERO-LINE (checklist 7f + 7g — measured on THIS universe, never assumed 0).**
`NULL-R`, drift-matched random-entry benchmark, **200 draws, fixed seed 20260903**:
for each real trade `k` (symbol `s`, entry bar `e_k`, duration `D_k = exit_idx − entry_idx`,
risk `R_k`), draw an entry bar `e'` uniformly from `s`'s real bars in
`[e_k − 250, e_k + 250]` restricted to `e' ≥ warmup` and `e' + D_k ≤ n−1`; the null trade
buys at `O[e']`, holds exactly `D_k` sessions, sells at `C[e' + D_k]`, and pays the SAME
COST-PRIMARY; it is expressed in R using the SAME `R_k`. A trade with fewer than 20 candidate
bars is dropped from the null comparison and the dropped count is reported.
Draw `m` across ALL trades forms **pseudo-book m**; 200 pseudo-book means give the null
distribution. `excess = expR_actual − mean(expR_null)`; `p = P(pseudo-book mean ≥ actual)`.
**Declared limitation:** the null randomises the ENTRY TIMING only and time-exits at the
matched duration, so it tests the *package* (entry timing + stop/target rule) against a
zero-information entry with matched drift and matched holding period — the same construction
`wyckoff-fable` used on VN.

**CRASH-STRIP (checklist 7g — read against a crash-stripped NULL, never against 0).**
Strip the **top-10 trades by `R_net`** from the actual book → `expR_strip`. Strip each
pseudo-book's OWN top-10 → null strip distribution.
`z_strip = (expR_strip − μ_null_strip)/σ_null_strip`, `p_strip = P(null_strip ≥ expR_strip)`.

**PHASE / REGIME BREAKDOWN (Lab rule, run UNCONDITIONALLY so no selection can enter):**
`alpha_lib.halving_band` / `btc_state` are crypto labels and do **not** apply to VN — declared
deviation. The VN analogues, computed from the panel's VNINDEX with the **same shift-1
discipline** (checklist 7a): `vnindex_state ∈ {up, down, side}` by VNINDEX vs its 200-session
SMA and 20-session slope sign, and `era ∈ {2004-2009, 2010-2014, 2015-2019, 2020-2026}`.
Trade-level aggregation (n, expR_net, PF) — `alpha_lib.phase_stats` takes a daily pnl series
and does not apply to an event study (same declared deviation as `wyckoff-cohorts` §6).

---

## 8. FROZEN JUDGMENT RULE (the verdict is decided ONLY by this)

**UNIT OF VERDICT:** `S2_sos`, `dir=+1` (long), **cell B (flat state)**, guard **1 tỷ VND**,
**COST-PRIMARY (40 bps RT)**, PRIMARY sequential book, all cohorts pooled, **NET**.

PASS (**all six**, conjunction, no substitution):
1. `n ≥ 30`
2. `PF_net > 1.3` (R units)
3. `expR_net > +0.30`
4. **Sign consistency across halves:** entry-date halves `2004-01-01→2015-01-01` and
   `2015-01-01→2026-09-01`; both halves must have `expR_net > 0`.
   **DEAD BAND (checklist 7e):** a half with `n < 15` is `HALF-INCONCLUSIVE` — the bar
   cannot be passed on an inconclusive half, and the verdict is capped at `PARKED`.
5. **Beats the drift-matched null:** `excess > 0` AND `p ≤ 0.10`.
6. **Survives the crash-strip against the matched null:** `expR_strip > μ_null_strip`
   AND `p_strip ≤ 0.10`.

VERDICT MAP:
* **PROMISING** — all six hold. (Tier-1 only; still needs G3 DSR + G4 QA; and michu has no
  VN venue, so even a PROMISING here changes nothing operationally.)
* **KILL** — `n ≥ 30` and (`expR_net ≤ 0` OR `PF_gross ≤ 1.0`), i.e. the effect is absent or
  negative on its own decisive cell at adequate n. **A kill-type is MANDATORY.**
* **PARKED** — anything else (fails a robustness/consistency criterion without being
  negative, or `n < 30`, or a HALF-INCONCLUSIVE half), with the blocking criterion named.

No robustness leg, no cohort, no cost bracket, no other cell, no other family, and no
diagnostic can change this verdict. **Kill-type taxonomy** (ARCHITECTURE §E) is mandatory on
a KILL: `1 zero-info-gross · 2 killed-by-costs/fill · 3 killed-by-tail ·
4 redundant-with-franchise/momentum · 5 self-gating`.

---

## 9. BATTERY (declared a priori; reported whatever the verdict)

* **L1 halves:** 2004-2015 vs 2015-2026 (also the bar-4 input).
* **L2 cohort:** HSX · HNX+UPCOM · DELISTED (survivorship control).
* **L3 cost:** COST-PRIMARY / COST-BRACKET(25-25) / COST-2×(30-50) / COST-ZERO.
* **L4 delay:** entry at `O[t+2]` (§6F).
* **L5 guard:** 1 / 5 / 20 tỷ VND (+ no-guard context).
* **L6 book convention:** longs-only book (shorts never take the slot) vs the inherited
  book with shorts competing for the slot.
* **L7 cells:** A / B1 / B2 / B, plus the VNINDEX-state lens (§4), plus family `S1_spring`
  and the `S1+S2` pool — the same table the original campaigns printed.
* **L8 benchmark:** equal-weight buy-and-hold of the signalling names over the campaign
  window and the VNINDEX over the same window (context for "is this just VN drift?" — the
  decisive drift test is the NULL of §7, not this line).
* **L9 friction decomposition:** the same run with the settlement lock OFF and with the
  limit blocks OFF, to price what each VN friction costs (diagnostic only).

---

## 10. FORKING-PATHS BUDGET (declared; anything else computed is post-hoc and labelled)

* **DECISIVE: 1 look** (§8 unit). One number decides the campaign.
* REPORTED CONTEXT (inherited report format, not new hypotheses): cells A/B1/B2 × families
  S1/S2/S1+S2 × 4 guard legs = the original table.
* BATTERY: L1–L9 above.
* DIAGNOSTICS: leave-top-name-out (cell B), year/era thirds, VNINDEX-state breakdown,
  friction decomposition = 4.
* **ZERO detector-parameter variations. ZERO new families. ZERO new entry/exit rules.**
* **TEST IS RUN ONCE.** `harness.py` is executed a single time; its stdout is `out_run.txt`
  verbatim. A crash → mechanical bug fix → re-run **disclosed in DISCLOSURES.md with the
  reason** and with a statement of which numbers had already been printed.

---

## 11. GRAVEYARD-CHECK (mandatory, ARCHITECTURE §A)

* **`Wyckoff daily S2-SOS (flat-state) | PARKED`** — this IS that item, on a new market. Not
  a re-litigation of a kill; the epitaph explicitly wants independent replication.
* **`Mechanical PA ×11 (Brooks/Volman/Wyckoff 15m)` kill-type 1** — DIFFERENT: that was 15m
  intraday, gross PF≈1.0. This is daily swing where gross PF>1 was established. The
  discriminator here is cost+lock survival and the null, not gross information.
* **`wyckoff-fable` VN test (2026-07)** — the closest prior corpse and it must be addressed
  head-on: 26 VN30 survivors, `wyckoff_lib.py` (springs/UTAD/BUEC/LPSY), 25bps/side, LONG
  side excess **−26 bps vs drift-matched random (p=0.65)**, every name trailing B&H.
  **WHY THIS IS NOT A DUPLICATE:** (i) different engine — that campaign never implemented
  the S2 SOS+LPS Phase-D structure this detector defines (its long setups were
  spring/spring_test/buec); (ii) 26 survivor names vs **1,499 names incl. 137 delisted**
  (that test was survivorship-gifted **+9.65%/yr**, per `vn-graveyard-transfer`); (iii) no
  flat-state cell — the whole finding under test is that the edge lives ONLY where the
  overlay is flat, and a pooled long book mixes the two cells that C0/C1/C2 showed have
  opposite signs; (iv) no T+2/limit modelling. **Prior registered before the run: the
  wyckoff-fable result makes a VN null MORE likely, and if this campaign also nulls, the two
  are mutually reinforcing rather than redundant.**
* **`vn-graveyard-transfer-2026-09`** — same panel, same frictions family, different question
  (XS factor books vs event study). Its lessons are *imported as constraints*: crash-strip
  against a matched null (7g), zero-line measured on the universe, survivorship gift +9.65%/yr.
* **`Listing-drift SHORT` / coin-age H23** — relevant because cell B1 is young-name-heavy;
  B1 vs B2 is reported separately for exactly that reason.
* **`Compression-breakout TS` kill-type 1** ("expansion symmetric; the gate picks the WORSE
  breakout") — the live mechanism-competitor: if S2-long is just a plain breakout, this
  corpse predicts ~zero. That is a genuine falsifiable prediction of this run.

---

## 12. CHECKLIST COMPLIANCE (`research/alpha-lab/PREREG-CHECKLIST.md`)

1 pool = MEMBERS (§7) · 2 no "weekly" ambiguity (event study, durations are per-trade) ·
3 no best-N selection anywhere · 4 gap days: real bars only, gap sessions dropped (§3) ·
5 `sign(0)` declared (§7) · 6 no hit-rate claim without base rate — the null IS the base
rate (§7) · 7a regime labels shift-1 (§7) · 7b no bare `nansum` on fixed windows; the null
uses explicit candidate-count minima with the dropped count reported (§7) · 7c order size
disclosed, and the VN guard's USD equivalence spelled out (§5) · 7d funding N/A (cash
equities, no funding leg) — the directional-book cost analog is the 40bps RT + settlement
lock, both modelled (§6) · 7e dead band on the sign-consistency gate (§8-4) · 7f null
distribution quoted from THIS universe, not assumed (§7) · 7g crash-strip read against a
crash-stripped null (§7).

---

## 13. CAVEATS CARRIED FORWARD

* Daily bars only; positions still open at series end are marked at the final close
  (inherited A8) — mildly optimistic, and the frequency is reported.
* The liquidity guard is a turnover proxy, not order-book depth.
* The one-position-per-symbol sequential book drops overlapping setups; identical to the
  original, so the cohort comparison is like-for-like.
* VN price data is split/dividend-adjusted by the provider; the panel reports 1.677% of
  stock-days with a return beyond the band by >2% (adjustment artifacts) — these can create
  spurious wide/high-volume "SOS" bars. Declared as a known noise floor, not corrected.
* **michu has no VN venue.** Whatever the verdict, no config, no capital, no live change
  follows. Tier-1 only; not engine-validated (Tier-2), not forward (Tier-3). Mainnet OFF.
