# PRE-REGISTRATION — campaign `macro-sweep-2026-09`

**Frozen 2026-09-11, BEFORE any market statistic is computed.**
Alpha Lab G0. Researcher: fable subagent. Adjudicator: PM (S0). Stage ceiling: **Tier-1 / STAGE 1**.

Nothing here is a live change, an order, or a recommendation to trade. Read-only public data
(Binance USDⓈ-M klines + official US release calendars). No file under `configs/`,
`hlbot/live/`, `hlbot/brokers/`, `data_store/` is touched. One new module is added:
`hlbot/signals/macro_events.py` (calendar + INFO model, written BEFORE the run; it contains no
statistic and its `status_tag` is filled with whatever verdict this file's bar produces).

---

## 1. QUESTION (the ONE claim being tested)

Owner observation, **2026-09-11 12:30 UTC**, US August Core CPI 0.3% vs 0.2% expected. BTC sat
~77 000 between two Coinglass liquidation bands (~76 300–76 400 below, ~77 700–77 900 above). On
the print the 1-minute candle swept to ~76 000 — *through* the lower band — and closed back
~77 200. Owner's question, verbatim:

> **"tin ra là cái cớ để săn thanh khoản?"**

Formally:

> **Is there a repeatable pattern — high-impact US macro release → spike → sweep of the nearest
> resting stop/liquidation cluster → reversal — and is it tradeable with resting MAKER limits?**

The claim has three separable parts and the bar (§7) grades them separately:
**(A)** event minutes are far more volatile than the same clock minute on non-event days
(expected, nearly tautological — a sanity check, not evidence);
**(B)** *conditional on a sweep*, price reverts back through the level more often than on matched
control days (the actual claim);
**(C)** a mechanical resting-limit book on those levels earns more than zero **and** more than the
identical book on control days, after fees and under a pessimistic fill model.

**(A) alone is worth nothing.** The lab has already killed a "the clock is volatile" story
(session/time-of-day, kill-type 2). Only (B) **and** (C) together make this a candidate.

## 2. MECHANISM (Foundation-Analyst field — required)

**Proposed mechanism (microstructure, not risk-premium):** market makers widen/pull into a
scheduled print because they cannot price the headline → the book thins seconds before the
release. The print lands; the first aggressive orders walk a thin book toward the nearest
*pre-existing* cluster of resting liquidity — which is where stops and liquidation triggers sit:
just under the recent swing low / previous-day low / round number (and mirrored above). Stops and
liquidations are **market** orders, so the cluster self-feeds a cascade. Once the cluster is
exhausted there is no more forced flow, quotes come back, and the (now very cheap) inventory is
bought back → price mean-reverts toward the pre-release level. Under this mechanism the profitable
side is the **passive** one: a limit order resting *beyond* the level is filled by the cascade at
a price nobody would pay voluntarily.

**Why this may be nothing (written before the run):**
- The lab has confirmed **"dumps continue"** five to six separate times (dump-on-volume, down-streak,
  post-crash bounce, post-limit-down VN, crash-event ISOLATED/SYSTEMIC). Every one of those is a
  prior *against* part (B).
- The **direction of the surprise** may simply dominate: a hawkish print sells off and *keeps*
  selling off for hours. Then the "sweep" is just the first leg of a trend, not a liquidity hunt.
- **Fill rate**: the wick may not travel far enough to reach the nearest structural level often
  enough for a resting order to matter; and if it does, the fill is exactly the adverse-selected
  fill that killed `rsi2-maker` (kill-type 2).
- **Regime**: this is a leverage/thin-book story. Post-ETF (2024+) books are deeper and the
  2020–22 half may carry the whole effect.

## 3. GRAVEYARD-CHECK (`research/alpha-lab/registry/GRAVEYARD.md`, `FORWARD-MONITORS.md`)

| Nearest corpse / prior | Why this campaign is not a repeat |
|---|---|
| **Session/time-of-day hourly — KILL type 2** (`opus5-sweep/session-structure`): an h21-UTC bump needed ≤3.8 bp of cost but costs 11–18 bp | That was an *unconditional* clock tilt traded with market orders. Here the clock only says *when to place a resting maker order*; entry cost is 0 bp (maker) and the claimed edge is the distance between a swept level and the pre-release price (tens of bp), not a few bp of drift. The corpse's lesson is retained as a rule: the pass-bar (§7-iii) is graded on the **pessimistic** fill leg, not the optimistic one. |
| **Liquidity-sweep + CHoCH on BTC 15m — KILLED, zero-info gross** (`priceaction-fable`, `TAGS['liquidity_sweep']`) | That model *discovered* sweeps from price and entered **after** them with a taker CHoCH close. Here the sweep window is fixed by an **exogenous public calendar** frozen before any price is read, and the entry is a **passive** limit resting beyond the level (filled by the cascade, not chasing it). Different conditioning variable, different side of the spread. |
| **Post-crash bounce / crash-event study — KILL type 1, "dumps continue"; bounce survives only in one halving band (M6)** (`crash-event-2026-08`) | Same directional claim (mean-reversion after a violent move) at a *very* different scale: that campaign conditioned on a large **price** move (endogenous, selected on the move itself) and measured 3–10 **day** horizons. Here the conditioner is a calendar minute and the horizons are 15/60/240 **minutes**. It is nevertheless the strongest prior against (B) and is quoted as such in §9. |
| **Jump-response XS daily ×6 — KILL 1+3** (`alpha-factory/jump-response`); its own note says A3 is "only worth revisiting as an event-conditioned Tier-2 entry" | This *is* that revisit, but with an exogenous event clock instead of a price-jump definition. Horizon and book construction differ completely (intraday resting limits vs daily XS ranks). |
| **M2 forward-monitor — fade post-up-jump drift, halving band H24-36 alive** | Same "fade" family; M2 is a daily cross-sectional monitor. No overlap in data, horizon or book. This campaign does not touch M2's scoring. |
| **Calendar / seasonality — KILL type 4** | Those bet *on a date* directly. This one also bets on a date — which is why **rule 7l is the centre of this PREREG** (§5). The entire control design exists to answer "is the event anything more than its clock minute?". |

## 4. DATA

- **Prices**: Binance USDⓈ-M perpetual klines via `hlbot/data/binance_loader.py`
  (`FUTURES_BASE_URL`), intervals `1m` (event window), `5m` (pre-release levels), `1h`
  (ATR(14) yardstick), `1d` (previous-day high/low). Only ±windows around events/controls are
  fetched; cached under `scratch/` (git-ignored).
- **Symbols**: `BTCUSDT`, `ETHUSDT` (all event types); `SOLUSDT`, `XRPUSDT` (primary events only,
  as cross-sectional agreement checks).
- **Sample**: `2020-01-01 → 2026-09-11`. An event enters the sample only if `t+240m ≤ cutoff`
  where cutoff = the fetch time; therefore **the owner's own 2026-09-11 CPI event is EXCLUDED from
  every statistic** and is reported only as a descriptive appendix (it is the discovery
  observation — including it would be selecting on the outcome).
- **Halves** (fixed now, not chosen later): **H1 = 2020-01-01 … 2022-12-31**,
  **H2 = 2023-01-01 … 2026-09-11**.
- **Event calendar** — `hlbot/signals/macro_events.py`, sources recorded in its docstring:
  - `CPI` — BLS, 08:30 ET, **official dates** (archived BLS schedules incl. the 2025 shutdown
    reschedules). n = 80 in sample.
  - `NFP` (Employment Situation) — BLS, 08:30 ET, **official dates**. n = 80.
  - `FOMC` — Fed, 14:00 ET, **official statement dates of SCHEDULED meetings only**; unscheduled
    2020 meetings/notation votes and the cancelled 2020-03-17/18 meeting excluded (irregular
    times). n = 54.
  - `ISM_MFG` (1st US business day, 10:00 ET) and `ISM_SVC` (3rd US business day, 10:00 ET) —
    **RULE-DERIVED**, not a scraped table.
  - `PCE` (BEA) and `RETAIL_SALES` (Census) — **BLOCKED-DATA**: census.gov returns 403 to both
    HTTP clients available here and the BEA news archive is a JS facet page. Lab rule 6 (no
    fabricated numbers/dates) ⇒ they are **absent**, not guessed. Declared as a coverage gap.
- **PRIMARY event set = {CPI, NFP, FOMC}** (≈ 214 events). **SECONDARY = {ISM_MFG, ISM_SVC}**
  (≈ 160, rule-derived). **The pass-bar in §7 is graded on the PRIMARY set only.** Secondary is
  reported for mechanism (does the effect scale with headline importance?) and carries an explicit
  caveat: a wrong rule-derived date turns that event into a control-like day, which **dilutes
  toward the null** — it can manufacture a false KILL on the secondary subset, never a false PASS.
- **Surprise sign**: **UNAVAILABLE**. Historical *consensus* forecasts live only on paid
  aggregators, which the campaign brief forbids scraping. §7-iv therefore uses the frozen
  substitute defined there (direction symmetry), and no statistic in this campaign is conditioned
  on a surprise value.
- **DST**: every release time is defined in America/New_York and converted with the US rule
  (2nd Sunday March 02:00 → 1st Sunday November 02:00). 08:30 ET = 12:30 UTC (EDT) / 13:30 UTC
  (EST); 10:00 ET = 14:00/15:00 UTC; 14:00 ET = 18:00/19:00 UTC.

## 5. CONTROLS — rule 7l is the centre of this campaign

The conditioning variable **is a date-time**: `sd(event indicator | clock-minute × day) = 0` by
construction. Rule 7l therefore *forces* the zero-line to be **the same clock minute on non-event
days, with matched turnover**, and forbids comparing against a generic "average minute" or a
buy-and-hold baseline. Three nulls are frozen:

1. **N1 — same-clock matched control (the zero-line for every headline number).**
   For each event at UTC instant `t`: candidate control days = the same weekday, at offsets
   `±7, ±14, ±21, ±28` calendar days, **at the same UTC hour:minute as the event**. A candidate is
   rejected if that calendar day contains *any* event in the full calendar (primary + secondary),
   or is a day-1 of a 2-day FOMC meeting, or lacks complete kline coverage. The **K = 5 nearest
   surviving** offsets are kept (fewer ⇒ the event is dropped from all event-minus-control
   statistics and the drop is counted).
   *Deviation from the brief, declared here, before any number:* the brief says "±2 weeks", which
   yields at most 4 same-weekday candidates; reaching K=5 with same-weekday matching requires
   ±28 days. Same-weekday matching is kept because crypto liquidity is strongly day-of-week
   dependent and NFP is always a Friday.
2. **N2 — random-minute null**: 200 draws per symbol, uniform over (day in sample × minute of
   day), excluding any day containing an event. Answers "is the event minute special, or is any
   minute like this?".
3. **N3 — turnover match (rule 7k)**: N1 and N2 run the **identical book** (same two resting
   orders, same 15-minute placement window, same 240-minute time stop, same fees). Order count per
   window is 2 on event days and 2 on control days by construction, so the book's turnover is
   matched **exactly**; FINDINGS reports orders-placed and fills-per-window side by side.
   Also reported (7l): **% of same-clock control windows on which the book places orders = 100%**
   — there is zero selection beyond the date, so the date must carry the whole effect.

**Every headline statistic in FINDINGS is reported as `event − control` (N1), with N2 beside it.**

## 6. MEASURES (frozen definitions)

All from 1m klines; a bar is named by its **open time**; `bar[k]` = the bar with open time
`t + k·60 000 ms`. Nothing after `t` is used to build anything dated before `t`.

- `P0` = close of `bar[-1]` (the last fully closed minute before the release minute).
- `ATR1h` = ATR(14) on the last **closed** 1h bar before `t`.
- `R15` = (max high − min low) over `bar[0..14]`; headline statistic `R15 / ATR1h`.
- **Pre-release levels** (all strictly from data before `t`):
  - swing low / swing high = 5-bar fractal pivots (`levels.fractal_pivots`, `k=2`) on 5m bars in
    `[t − 12h, t)`;
  - `PDL` / `PDH` = previous UTC day's low/high (1d klines);
  - round numbers = the minor step from `levels.round_step` (BTC 500, ETH 50, SOL 5, XRP 0.05),
    the nearest one below and above.
  - `L_below` = the **closest** of {swing low, PDL, round-below} strictly below `P0`;
    `L_above` = the closest of {swing high, PDH, round-above} strictly above `P0`.
    An event with no level on one side is dropped from that side's statistics.
- **Sweep** (within `bar[0..14]`): down-sweep iff `min low < L_below × (1 − 0.0005)`;
  up-sweep iff `max high > L_above × (1 + 0.0005)`. Both may be true.
- **First excursion**: the earlier bar index of the two sweeps; if both first occur in the same
  bar, the side whose level is **closer to `P0` in %** is declared first (tie-break frozen here).
- **Reversal | sweep**, at H ∈ {15, 60} minutes: for a down-sweep, `close(bar[H]) > L_below`;
  for an up-sweep, `close(bar[H]) < L_above`. (Horizon anchored at `t`, not at the sweep bar.)
- **Conditional returns**: `ret(t+15 → t+60)` and `ret(t+60 → t+240)` on closes, **signed so that
  positive = mean-reversion** (i.e. multiplied by +1 after a down-sweep, −1 after an up-sweep).
  Reported with `min_obs` and the count of NaN-truncated windows (rule 7b — no bare `nansum`).

## 6b. THE BOOK (the tradeable look)

One rule, two declared parameter variants, two declared fill models. Nothing else.

- **Orders**: BUY limit at `L_below × (1 − 0.0010)`, SELL limit at `L_above × (1 + 0.0010)`.
  Both legs always placed; they are independent trades.
- **Placement / eligibility window**: the orders are live for `bar[0..15]` (16 bars, i.e. `t`
  through `t+15m` inclusive); unfilled orders are cancelled at the end of `bar[15]`.
  *Deviation from the brief, declared before any number:* the brief says "place at t−5m". Orders
  are **decided** at `t−5m` from data before `t−5m`, but made **eligible only from `t`**, because
  the frozen TP1 = `P0` = close of `bar[-1]` is not known at `t−5m`; activating at `t` removes the
  look-ahead entirely. This is a restriction (it discards pre-release fills), not a relaxation.
- **Stop**: variant **S%** = `L_below × (1 − 0.0060)` (long) / `L_above × (1 + 0.0060)` (short);
  variant **SATR** = `L_below − 1×ATR1h` / `L_above + 1×ATR1h`.
- **Targets**: **TP1** = `P0`; **TP2** = midpoint of the pre-release 12 h range
  `(max high + min low)/2` over 5m bars in `[t − 12h, t)`.
- **Fill models (rule 7i — a fill model is a BRACKET, not a bound)**:
  - **OPT** (optimistic, touch): BUY fills iff some eligible bar's `low ≤ limit`.
  - **PESS** (pessimistic, penetration): BUY fills iff some eligible bar's
    `low ≤ limit × (1 − 0.0005)` (5 bp of price must trade *through* the order).
  Both are reported. **The bar is graded on PESS.**
- **Exit** (scanning `bar[fill..240]`): if a bar's range contains both stop and target,
  **the stop is assumed to hit first** (frozen, conservative). Otherwise first touch wins.
  Time stop = close of `bar[240]`.
- **Fees**: entry **0 bp** (maker, limit resting), every exit **5 bp** (taker) — including TP
  exits, deliberately conservative. Funding is not booked: max holding is 240 minutes and the
  legs are direction-balanced across events (declared; rule 7d applies to directional books held
  for days, not to a ≤4 h two-sided book).
- **Metrics**: fill rate (per leg, per event), hit rate, expectancy in **bps per filled trade**
  and in **bps per event-window** (fills × expectancy — rule 7h, the money unit), R-multiple with
  `R = |entry − stop|`, all per half, per symbol, per event type, and per year.
- **Zero-line**: the identical book on the N1 control windows (levels recomputed from each control
  day's own pre-window data). Headline = `event − control`.

## 7. PASS-BAR (frozen; graded on the PRIMARY set, PESS fill, both halves)

- **(i) Sanity** — event `R15/ATR1h` ≥ **2×** the N1 control median, on BTC and ETH.
  *(Expected to pass; passing it is worth nothing on its own.)*
- **(ii) The claim** — `P(reversal | sweep)`, event **minus** N1 control, ≥ **+10 pp**, with a
  2000-draw event-level bootstrap 95% CI excluding 0, **in both halves**, at H = 15 min
  (H = 60 min reported alongside), on BTC and ETH.
- **(iii) The book** — PESS fill: net expectancy per event-window **> 0** and **> control**, in
  **both halves**, with **≥ 40 fills per symbol** in the primary set, and the sign agreeing on
  BTC and ETH.
- **(iv) Not a directional-surprise story** — consensus surprise is UNAVAILABLE (§4), so the
  frozen substitute: `P(reversal | sweep)` must exceed its control **for BOTH excursion
  directions separately** (down-sweeps and up-sweeps). A pure surprise-direction story predicts
  *continuation* in the print's direction, so an effect present on only one side is graded as
  direction/beta, not liquidity-hunting (kill-type 4).
- **(v) Multiplicity** — `n_trials` declared **now**: book = 2 stop variants × 2 TP variants ×
  4 symbols = **16**; event-study = 2 horizons × 4 symbols × 2 event tiers = **16**;
  **total n_trials = 32** (fill models and per-year/per-type breakdowns are reported robustness of
  the same look, not separate trials — both counts are reported per rule 7j). DSR computed with
  n_trials = 32 must exceed 0.95 for any verdict above PARKED.

**Verdict mapping** (vocabulary is fixed by ARCHITECTURE §E, nothing added):
all of (i)–(v) ⇒ `PROMISING`. (ii) fails ⇒ `KILL type 1` (zero-info: the event minute is only
volatile). (ii) passes but (iii) fails on PESS ⇒ `KILL type 2` (fill/cost artifact). (ii)+(iii)
pass but (iv) fails ⇒ `KILL type 4` (direction/franchise in disguise). Effect confined to one half
⇒ `PARKED` with the frozen revival trigger written into FINDINGS. Effect only inside a single
halving band ⇒ `PHASE-LOCAL (FORWARD-ONLY)`.

## 8. MULTIPLICITY BUDGET / LOOK LIST (closed — adding a look after seeing a number = new campaign)

`{OPT, PESS} × {S%, SATR} × {TP1, TP2} × {BTC, ETH, SOL, XRP}` for the book;
`{H15, H60} × {BTC, ETH, SOL, XRP} × {primary, secondary}` for the event study;
breakdowns reported but **not** new looks: per year, per event type, per half, per sweep direction.

## 9. EXPECTED FAILURE MODES (written before the run — the honest prior)

1. **Most likely**: (i) passes hugely, (ii) fails — the sweep **continues**. That is the lab's
   modal result for every "violent move reverts" question (6 corpses). Prior weight ~55%.
2. **Second most likely**: (ii) passes weakly on OPT and dies on PESS — the "reversal" is the
   1-minute overshoot of a thin book, i.e. exactly the adverse-selected maker fill that killed
   `rsi2-maker`. Prior ~20%.
3. Fill rate too low for FOMC/ISM (the wick never reaches the nearest structural level), so
   `≥ 40 fills` is unreachable outside CPI+NFP. Prior ~10%.
4. Effect is real in H1 (2020–22, thin books, 100× retail leverage) and gone in H2 (post-ETF).
   ⇒ `PARKED`/`FORWARD-ONLY`, not a book. Prior ~10%.
5. Effect exists only for down-sweeps in a bull sample ⇒ long beta in disguise, kill-type 4.
6. Something passes everything. Prior ~5%. In that case the verdict is still only `PROMISING`;
   G3/G4/G5 and forward paper stand between it and any money.

## 10. DELIVERABLES / RUN DISCIPLINE

`events.py` (calendar + controls → `events.csv`), `fetch_data.py` (klines → `scratch/`, prints
coverage only — no hypothesis statistic), `harness.py` run **exactly once** → `out_run.txt`,
`results.csv`, `verdict.json`, `DISCLOSURES.md`, `FINDINGS.md`.
Freeze order: this file → `shasum -a 256 PREREG.md > PREREG.sha256` → code → data → single run.
