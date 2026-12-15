# PRE-REGISTRATION — campaign `pnf-2026-09` (Point & Figure)

**Frozen 2026-09-08, BEFORE any signal / column / position / P&L number is computed on any
series.** Alpha Lab G0. Researcher: opus5 subagent. Adjudicator: PM (S0).
Stage ceiling: **Tier-1 / STAGE 1** — this campaign may say "worth researching further" or
"kill". It may never say "validated" or "deploy".

Nothing here is a live change, an order, or a recommendation to trade. Read-only public data
(Binance USDⓈ-M klines, cached under `scratch/`; funding read-only from `data_store/`).
This campaign writes **one** file under `hlbot/`: `hlbot/signals/pnf.py` (+ `tests/test_pnf.py`).
It writes nothing under `configs/`, `hlbot/live/`, `hlbot/brokers/`, `data_store/`.

---

## 1. QUESTION (the ONE claim being tested)

Owner's request, verbatim: *"dùng đồ thị P&F xem có ra alpha gì không"*.

Point & Figure (P&F) removes **time** and **small noise** from a chart. Price is quantised into
**boxes**; a column of X grows while price makes new box-highs, a column of O grows while price
makes new box-lows, and the chart only turns when price retraces **n boxes** (the reversal). A bar
that does not move price a full box changes nothing at all. The classic signal vocabulary is
structural, not temporal: double-top breakout, double-bottom breakdown, triple-top/bottom,
catapult, signal reversal, 45° bullish-support / bearish-resistance trend lines, and horizontal /
vertical counts as price objectives.

> **Does quantising price into ATR-scaled boxes and trading the classic P&F signal set produce
> information that (a) is not reproduced by a plain N-bar Donchian breakout, and (b) for the trend
> line, is not simply the SMA200 overlay (#014) in a different costume?**

Two separate claims, tested separately and with separate bars:

- **Claim A (signal looks L1–L4):** the P&F structural signals have **entry information** — a
  positive gross edge that survives the matched random-entry null, is consistent across the four
  majors, and is **not reproduced ≥70%** by a trade-count-matched Donchian breakout.
- **Claim B (overlay look L5):** the P&F 45° trend line, used as a long/flat holding overlay,
  delivers the **#014 claim (drawdown reduction)** at least as well as SMA200 on the same series
  and the same cost model — or is decorrelated enough from it to add something in combination.

## 2. MECHANISM (Foundation-Analyst field — required)

**Why it could be different from what the lab already killed.**

1. **The noise filter is scaled to volatility, not to the clock.** Every mechanical-PA corpse in
   this lab (Brooks ×4, Volman ×3, Wyckoff ×2, candlestick, rsi2, rsi-divergence) reads *bars*.
   A bar is a fixed slice of time; in crypto the information per bar varies by an order of
   magnitude between a dead August weekend and a March liquidation cascade. P&F with an
   ATR-sized box makes the *unit of chart movement* proportional to current volatility, so a
   "double-top breakout" means the same statistical thing in both regimes. If the lab's PA
   corpses died partly of a **time-sampling** defect rather than a **price-structure** defect,
   removing time is the one change that has not been tried.
2. **Signals fire on structure, not on a bar closing.** Compression-breakout TS (KILL type 1)
   asked "does an expansion after compression have a direction?" and found expansion is
   symmetric. P&F asks a different question: "has price taken out the level where the previous
   attempt failed?" — a *level* question, and the level is defined by the chart's own history,
   not by a rolling window ending today.
3. **The trend line is a hysteresis state machine with a slope.** SMA200 is a zero-slope,
   fixed-lookback state machine. A 45° P&F line re-anchors at each structural extreme, so its
   exit threshold rises with the trend instead of dragging 200 days behind it. If #014's
   drawdown reduction is really about *getting out*, a rising exit threshold should get out
   earlier in a topping process.

**Why it is probably nothing (the honest prior).**

- **(a) Redundancy with a breakout.** A double-top breakout is, mechanically, "price exceeded a
  recent local high by at least one box". That is a Donchian/ATR-channel breakout with a
  data-dependent lookback. Compression-breakout TS and the `ii_breakout` / `squeeze_breakout` /
  `breakout_pullback` family are already dead in this repo. **This is the single most likely
  outcome and it is why the Donchian control is the centrepiece of this campaign, not an
  afterthought.**
- **(b) Redundancy with #014.** A 45° P&F line long/flat is another slow trend-state machine on
  the same series. `wuyx-state` (ALPHA-INDEX row: 18 looks) tested precisely this shape — a
  hysteresis long/flat state machine sent in by the user — and found it **≈ or worse than SMA200
  daily** (BTC 0.95 vs 0.98, ETH 0.98 vs 1.14) and that *hysteresis did not even reduce the
  switch count at daily frequency*. P&F trend lines are the same animal with a slope term.
- **(c) Box size is a free parameter.** k ∈ {0.5, 1.0, 2.0} × ATR plus {1%, 2%} plus reversal
  {2, 3} plus {close, high/low} source is a 24-way grid per timeframe per look. Without a frozen
  primary and an honest trial count, something will look good. Hence §7.

## 3. GRAVEYARD-CHECK (mandatory; `registry/GRAVEYARD.md` + `ALPHA-INDEX.md`)

| Corpse | Kill-type | What it forbids me from claiming | How this campaign is (or is not) different |
|---|---|---|---|
| Mechanical PA ×11 (Brooks/Volman/Wyckoff/candlestick 15m) | 1 zero-info-gross | That a hand-book pattern has entry info on crypto | P&F removes the time axis; if L1–L4 gross PF ≈ 1.0 this is corpse #12 and the mechanism note above is refuted |
| RSI divergence (2026-07-21) | 1 | That a lucky single cell means anything | Same house method used here: frozen bar, GROSS vs NET, cross-symbol gate, n ≥ 30 |
| Compression-breakout TS | 1 | That a volatility-gated breakout has direction | P&F is not volatility-gated; it is level-based. But if Donchian reproduces it, same corpse |
| `ii_breakout` / `squeeze_breakout` / `breakout_pullback` (repo strategies, no live claim) | — | That "breakout" is unexplored territory | Used here as the redundancy control family |
| wuyx-state hysteresis (18 looks) | KILL/NULL | That a hysteresis long/flat state machine beats SMA200 daily | L5 is the same shape + a slope; bar for L5 is therefore *beat SMA200*, not *beat hold* |
| Path/drawdown geometry ×6 | 4 redundant | That path-shape features survive momentum-neutralisation | The Donchian control is this campaign's momentum-neutralisation analogue |
| Dual-momentum TS×XS | 1/4 | That combining trend reads adds anything | L5+SMA200 combination is reported, but only passes if it *reduces DD further*, not if it merely differs |
| Listing-drift SHORT | 3 killed-by-tail | That a crypto short book's mean is its expectation | Expected failure mode for L1/L2 short legs: a single squeeze eats the book (§8) |
| "Dumps continue" ×5 (dump-on-volume, post-crash bounce, down-streak, post-limit-down, jump-response) | 1 | That mean-reversion after a breakdown works | This is the one lab prior that *favours* a P&F double-bottom **short**: the lab has found five times that downside continues. If any leg of this campaign works a priori, the short leg is the candidate |
| Session/time-of-day, XS funding-carry, coinbase-premium… | 2/3 | — | Not touched here |

**Nothing in the registry is a P&F campaign.** ALPHA-INDEX has no row for Point & Figure; this is
a new family, not a re-run. The closest neighbours are wuyx-state (for L5) and
compression-breakout (for L1).

## 4. THE ENGINE — frozen algorithm (`hlbot/signals/pnf.py`)

Pure functions. **No network, no wall clock, no RNG.** Every value at bar `t` is a function of
bars `≤ t` only. A causality unit test (`tests/test_pnf.py`) asserts that appending future bars
never changes any past column, signal or line state.

### 4.1 Inputs
- A bar series `(ts, open, high, low, close)` on one source timeframe.
- **Price source** (declared per run):
  - `close` (**PRIMARY**): `hi_t = lo_t = close_t`.
  - `hl` (**SECONDARY / declared sensitivity**): `hi_t = high_t`, `lo_t = low_t`.
- **Box size at bar t**, `box_t`, causal:
  - `atr` mode (**PRIMARY**): `box_t = k · ATR14_t`, ATR = Wilder ATR(14) on the same timeframe
    (`hlbot.strategies.indicators.atr`), computed on bars ≤ t. Grid `k ∈ {0.5, 1.0, 2.0}`,
    **primary `k = 1.0`**.
  - `pct` mode (sensitivity): `box_t = p · close_t`, `p ∈ {0.01, 0.02}`.
- **Reversal** `rev` boxes: **primary `rev = 3`**, sensitivity `rev = 2`.
- **Warm-up**: the chart is seeded at the first bar index `t0 ≥ 30` with a finite, strictly
  positive `box_t`. Seed column = **X**, `bottom = top = lo_{t0}`, `n_boxes = 0`,
  `box = box_{t0}`. The seed direction is a convention; **no signal of any look may fire until
  at least 5 columns have been completed**, so the seed cannot influence any traded signal.

### 4.2 Column update at bar `t` (this is the whole engine)
Let the current column `C = (dir, top, bottom, box B, n_boxes)`.

- **If `dir == X`:**
  1. **Extension first** (classic rule: continuation is checked before reversal — matters only in
     `hl` mode where one bar can do both): `m = floor((hi_t − top) / B)`. If `m ≥ 1`:
     `top ← top + m·B`, `n_boxes ← n_boxes + m`, event = `extend`.
  2. **Else if** `(top − lo_t) ≥ rev · B`: **reversal**. Close `C`. Open a new **O** column with
     `box B' = box_t` (the box is re-read **only at a column start** — history is never
     repainted), `top' = top − B` (classic: the new column starts one box below the previous
     extreme), `m' = max(1, floor((top' − lo_t) / B'))`, `bottom' = top' − m'·B'`,
     `n_boxes = m'`, event = `reverse`.
  3. **Else**: event = `none`; nothing about the chart changes.
- **If `dir == O`:** exact mirror (extension `m = floor((bottom − lo_t)/B)` downward first, then
  reversal on `(hi_t − bottom) ≥ rev·B` into a new X column with `bottom' = bottom + B`).

Note (declared, not hidden): the **reversal test** is measured in the *old* column's boxes `B`;
the *extent* of the new column is measured in the *new* column's boxes `B'`. When `B' = B`
(constant box) this reduces **exactly** to the classic textbook algorithm, which is what
`tests/test_pnf.py` verifies on hand-built series.

### 4.3 State record
Every bar emits `(ts, col_index, dir, top, bottom, box, n_boxes, event)`. Signals are computed
**after** the bar-`t` update from the completed-column list plus the current column.

## 5. THE LOOKS (frozen)

Columns alternate strictly X,O,X,O…, so "the previous X column" = index `cur − 2`.
Every look fires **at most once per column** — on the first bar at which its condition becomes
true. `LONG` and `SHORT` legs are reported **separately as well as pooled**.

- **L1 — double-top breakout / double-bottom breakdown (PRIMARY look).**
  LONG when the current X column's `top` first exceeds the `top` of the previous X column.
  SHORT when the current O column's `bottom` first falls below the `bottom` of the previous O.
- **L2 — triple-top / triple-bottom.** LONG when the current X `top` first exceeds
  `max(X_{−1}.top, X_{−2}.top)` **and** `|X_{−1}.top − X_{−2}.top| ≤ max(box of those two
  columns)` (the two prior tops are "equal" to within one box). Mirror for SHORT.
- **L3 — catapult.** Bullish: an L2 triple-top breakout occurred in column `j`; column `j+1` is
  the O pullback (any depth); LONG fires when column `j+2` (X) first exceeds `col_j.top`.
  Mirror bearish. (`j+2` must be the immediately following X column; if a further reversal
  intervenes the setup is dead.)
- **L4 — bullish / bearish signal reversal.** Maintain P&F signal state `S ∈ {NONE, BUY, SELL}`:
  any L1 LONG sets `S = BUY`, any L1 SHORT sets `S = SELL`. **L4 LONG** = an L1 LONG that fires
  while `S == SELL` (it *flips* a standing sell signal); mirror for SHORT. L4 is a declared
  **subset of L1** — a nested trial, not an independent one (see §7).
- **L5 — 45° trend-line long/flat overlay** (this is Claim B; daily and 4h; BTC/ETH).
  Line state machine, evaluated on completed/updating columns; `L(j) = p_a + s·(j − a)` where `a`
  is the anchor column index, `p_a` the anchor price and `s = ±B_a` (the anchor column's box).
  - Init: `state = BEAR`, anchor `a = 0` (seed column), `p_a = col_0.top + B_0`, `s = −B_0`.
  - **BEAR → BULL** when the current X column's `top > L(j_cur)`. New anchor = the O column with
    the **lowest bottom** since the last state change; `p_a = that bottom − B_a`; `s = +B_a`.
  - **BULL → BEAR** when the current O column's `bottom < L(j_cur)`. New anchor = the X column
    with the **highest top** since the last state change; `p_a = that top + B_a`; `s = −B_a`.
  - Position: `pos = 1` while `BULL`, `0` while `BEAR`. State change decided at the close of the
    bar that changed it; **executed at the next bar's open**.
- **L6 — price-objective exit (horizontal count) vs structural exit.** Not a new entry: an
  **exit variant** measured on the L1 trade set. Bullish horizontal count at an L1 LONG in column
  `j` breaking level `P = X_{−1}.top`: walk left from column `j−1` while the column's
  `[bottom, top]` interval contains `P`; let `w` = number of such columns and `base = min(bottom)`
  over them; objective `= base + w · rev · B_j`. Requires `w ≥ 3`, else **no count** and the trade
  falls back to the primary exit. Mirror for SHORT (`objective = base_top − w·rev·B_j`).
  Compared against (i) the primary opposing-signal exit and (ii) the structural TP1/TP2 from
  `hlbot/signals/levels.py::choose_levels` on the same entries.

## 6. MONEY MODEL (frozen)

- **Universe:** BTC, ETH, SOL, XRP — Binance USDⓈ-M perp (`*USDT`). *Survivorship caveat: these
  four are named ex post as surviving majors; the claim is about majors, not about crypto.*
- **Window:** 2020-01-01 → 2026-08-31 (SOL from its listing 2020-09-14; XRP from 2020-01-06).
- **Split:** TRAIN 2020-01-01→2023-12-31, TEST 2024-01-01→2026-08-31. **Every pass/fail number
  in §7 is a TEST number**; TRAIN is used only for the sign-consistency check.
- **Timeframes:** L1–L4 on **1h and 4h**; L5 on **1d and 4h**.
- **Entry:** the **next bar's OPEN** after the signal bar. Bracket per rule 7i:
  `{signal-bar close (optimistic), next-bar open (PRIMARY), next-bar close (pessimistic)}`.
  If an edge exists only at the optimistic end it is **not certifiable** and the verdict says so.
- **Book:** one position at a time per (symbol, TF, look). A same-direction signal while already
  in that direction is ignored (no pyramiding). An opposing signal **closes and reverses**.
- **Exits:** (i) **PRIMARY** = the opposing signal of the same look (classic P&F exit);
  (ii) **time stop = 96 bars** (hard, applies to every variant); (iii) SL/TP variant: SL at the
  opposite extreme of the entry column ∓ 1 box, TP at `rr = 2R`; (iv) L6 objective variant.
- **Costs — declared with order size (rule 7c):** taker **5.0 bps per side** (10 bps round trip),
  which is the michu constant band for **majors at ≤ $10k clip** (lab-measured live taker
  4.5 bps; 5 bps is the conservative round number the task freezes). This constant is **not**
  transferable to a wider universe (HL median coin = 16.4 bps/side). Maker variant **1.5 bps per
  side** is reported as a *sensitivity only* and is explicitly **not certifiable** (rsi2-maker
  lesson: a maker fill model is a bracket, not a bound).
- **Funding (rule 7d — directional books must book funding):**
  `F(coin, t)` = Hyperliquid 8h funding from `data_store/funding/hyperliquid/<COIN>` where it
  exists (BTC/ETH/SOL from 2023-05, XRP from 2023-06); before that, BTC/ETH use Binance funding
  (`data_store/funding/binance/<PAIR>`) **× 2.0** (lab-measured HL/Binance ratio: BTC long
  −12.77 %/yr vs −6.46 %/yr), and SOL/XRP use their own **median HL 8h rate** as a constant.
  **Declared bias:** a median/scaled proxy under-states the extreme positive funding of the
  2021 bull, so it **flatters longs and penalises shorts in the TRAIN half**.
- **GROSS = zero fees, zero funding** (= "is there entry information at all?").
  **NET = 5 bps/side taker + funding.** Both are reported for every cell, everywhere.
- **Metrics (rule 7h — money units mandatory):** `n`, win%, gross PF, net PF, **gross bps/trade**,
  **net bps/trade**, net %/yr compound, maxDD, average holding bars, trades/yr.
- **sign(0) (rule 5):** a trade whose return is exactly 0 counts as a **loss** for win% and
  contributes 0 to both PF sums.
- **Missing bars (rule 4):** the bar series is used exactly as the exchange returns it; any gap
  is reported in DISCLOSURES. No forward-filling.

## 7. CONTROLS, PASS BAR, MULTIPLICITY

### 7.1 Controls
- **C1 — matched random-entry null (rules 6, 7k).** Per cell: 200 draws. Each draw takes the same
  `n` entries, drawn uniformly from the warm bars of the same symbol/TF/window, the same
  long/short proportion, and **holding periods sampled with replacement from the real book's own
  holding-period distribution** (so the null's trades/yr matches the book's, not a repainted
  rebalance). Same cost model. Reported: null median gross PF / gross bps-per-trade, the book's
  percentile, and **`lift = book gross PF / null median gross PF`**. The null's trades/yr is
  printed next to the book's.
- **C2 — G2(g) Donchian redundancy (the centrepiece).** Per cell, a plain Donchian breakout:
  LONG when `close_t > max(high_{t−N..t−1})`, SHORT when `close_t < min(low_{t−N..t−1})`, one
  position, reverse on opposite, identical time stop / entry rule / costs. `N` chosen from
  `{10,15,20,25,30,40,50,60,80,100,120,150,200,250,300}` to **minimise |n_donchian − n_pnf|**
  (trade-count matching, per the task). Reported: `redundancy = donchian gross bps-per-trade /
  P&F gross bps-per-trade`, plus the entry **overlap** (fraction of P&F entries within ±2 bars of
  a same-side Donchian entry). **If the P&F gross edge ≤ 0 the ratio is undefined and FINDINGS
  must print "không chấm được" instead of a pass** (rule 7k).
- **C3 — L5 head-to-head vs SMA200** on the identical series, identical cost model, identical
  funding: state correlation, switch count, cost paid, in-market %, maxDD, Sharpe, ann return,
  for **both halves separately** and full. Plus the combination `pos = min(PnF, SMA200)` and
  `pos = mean(PnF, SMA200)`.
- **C4 — crash-strip read against a crash-stripped null (rule 7g).** Drop the top 5% of trades by
  pnl from both the book and every null draw; the comparison is book-stripped vs
  null-median-stripped, never against zero.
- **C5 — phase breakdown (G2c).** `alpha_lib.halving_band` (calendar) × `alpha_lib.btc_state`
  (already shift-1) for any cell with |TEST gross bps/trade| large enough to matter, and for
  every KILL, so a phase-mismatch kill is not mistaken for zero-info.

### 7.2 Pass bar — frozen
**Claim A (L1–L4), a look "matters" only if ALL of:**
1. TEST **gross PF ≥ 1.10** (pooled across the 4 symbols, primary box/rev/source, per TF);
2. TEST **net PF ≥ 1.05**;
3. **null lift ≥ 1.15×** (C1) and the book above the 95th percentile of the null;
4. **cross-symbol gate**: ≥ **3 of 4** symbols with the same sign of net bps/trade, each with
   **n ≥ 30** TEST trades;
5. **G2(g) redundancy < 70%** (C2) — at ≥ 70% the verdict is **KILL type 4**;
6. **sign consistency** TRAIN vs TEST, with the mandatory dead band (rule 7e): if TRAIN gross PF
   ∈ [0.97, 1.03] the cell is `TRAIN-INCONCLUSIVE` — neither pass nor fail on that criterion.

**Claim B (L5), the overlay "matters" only if:**
- **T1 (#014 verbatim):** maxDD ≤ hold's maxDD **in both halves** and both assets;
- **T2 (#014 verbatim):** Sharpe ≥ hold's Sharpe − 0.05 tolerance in a majority of asset×half cells;
- **AND head-to-head:** either (i) **beats SMA200 on maxDD in both halves** at **≤ its cost**
  (switches × cost), or (ii) **|state correlation| < 0.7** with SMA200 **and** the combination
  (C3) reduces maxDD below the better of the two alone, in both halves.

Anything that passes Claim A or B is `PROMISING` at most — G3/G4 are not in this campaign's scope.

### 7.3 Multiplicity budget (rule 7j — independent trials, both counts)
- **Independent trials (signal- or universe-distinct)** — the DSR-relevant count:
  **Claim A: 3 looks (L1, L2, L3) × 2 TF (1h, 4h) × 3 box-k = 18.** (L4 ⊂ L1 by construction and
  L6 is an exit variant on L1's entries → **nested**, not counted as independent.)
  **Claim B: 1 look (L5) × 2 TF (1d, 4h) × 3 box-k = 6.**
- **All-cells count** (every number printed, including nested and sensitivity):
  Claim A: (L1,L2,L3,L4) × 2 TF × (3 ATR-k + 2 pct) × 2 rev × 2 sources = **320**;
  Claim B: L5 × 2 TF × 5 box × 2 rev × 2 sources = **40**. Both counts go in FINDINGS.
- **No "best-N by TRAIN" selection of any kind** (rule 3): the primary cell
  (`k = 1.0`, `rev = 3`, `close` source) is declared **here, before any number**. Everything else
  is reported as sensitivity and can only *weaken* the verdict, never rescue it.

## 8. EXPECTED FAILURE MODES (written first, so a hit is not a surprise)

1. **Most likely (≈60%): Claim A dies as kill-type 4.** Donchian at a matched trade count
   reproduces ≥ 70% of the P&F gross edge, with a high entry overlap. P&F is then a
   volatility-scaled Donchian with extra vocabulary.
2. **(≈25%) Claim A dies as kill-type 1**: gross PF ≈ 1.0 for L1 on both TFs — the twelfth
   mechanical-PA corpse, and the "removing time fixes it" mechanism is refuted outright.
3. **(≈10%) Claim A's long leg is positive and its short leg is destroyed by a squeeze**
   (kill-type 3, the listing-drift signature): the pooled book looks fine on the mean while a
   handful of short trades carry a fat right tail. C4 catches this.
4. **Claim B most likely fails the head-to-head, not T1/T2.** A 45° line will probably reduce
   drawdown (any trend state machine does) while switching **more** than SMA200 and correlating
   > 0.9 with it — the exact wuyx-state result. Then L5 is **redundant**, not wrong.
5. **A box-size cell will look excellent.** With 320 printed cells, ~16 will clear a 5% bar by
   chance. The primary-cell declaration in §7.3 is the defence; any excitement about a
   non-primary cell must be reported as multiplicity, not as a finding.
6. **The 2021 funding proxy could flip the short leg's sign** in TRAIN. Declared in §6.

## 9. VERDICT VOCABULARY (no additions)
`KILL` (type 1 zero-info-gross · 2 killed-by-costs/fill · 3 killed-by-tail ·
4 redundant-with-franchise/momentum · 5 self-gating) / `PARKED` / `FORWARD-ONLY` /
`PHASE-LOCAL (FORWARD-ONLY)` / `PROMISING` / `PASS-AS-PRIOR`.
The campaign verdict string is written into `PnFModel.model_status_tag` in
`hlbot/signals/pnf.py` **after** the run, so the code carries its own honesty label.

## 10. PREREG-CHECKLIST COMPLIANCE (rules 1–7l, one line each)
1. XS pool — **N/A**, no cross-sectional statistic in this campaign.
2. "Weekly" integer — **N/A**, no weekly horizon.
3. Best-N by TRAIN — **none**; primary cell declared a priori (§7.3).
4. Gap bars — exchange series used as returned; gaps reported in DISCLOSURES (§6).
5. `sign(0)` — a zero-return trade is a **loss** for win%, contributes 0 to PF (§6).
6. Hit-rate needs base-rate + lift — every win%/PF is printed beside the C1 null and its lift.
7a. Regime labels shift-1 — `btc_state` is already shifted in `alpha_lib`; `halving_band` is a
    calendar label and needs no shift.
7b. No bare `nansum` on fixed event windows — trade-level accounting only; every aggregate
    prints `n`, and any truncated window is reported.
7c. Fee constant carries an order size — 5 bps/side @ **majors, ≤ $10k clip** (§6); explicitly
    not transferable to a wider universe.
7d. Directional books book funding — yes, HL-first funding model in §6, for both P&F and SMA200
    identically, plus a zero-funding spot variant for comparability with #014's published numbers.
7e. Sign-consistency dead band — TRAIN gross PF ∈ [0.97, 1.03] ⇒ `TRAIN-INCONCLUSIVE` (§7.2-6).
7f. Null distribution quoted properly — this campaign computes its **own** matched null (C1) and
    quotes it, rather than importing the panel numbers.
7g. Crash-strip vs a crash-stripped null — C4.
7h. Expectancy in money units — bps/trade **and** %/yr compound everywhere (§6).
7i. Friction that helps ⇒ bracket fill — entry bracket {signal close / next open / next close};
    edge only at the optimistic end ⇒ not certifiable (§6).
7j. DSR budget counts independent trials — both counts declared (§7.3).
7k. Null matches the book's turnover — C1 samples holding periods from the book itself, and the
    Donchian control is **trade-count matched**; a non-positive P&F gross edge makes the ratio
    undefined and it must be printed as such.
7l. "Event" must be shown not to be a date — P&F signals are path-defined, not calendar-defined;
    the analogue here is C2 plus the printed overlap between P&F entries and Donchian entries.
7 (HL lifecycle blindness) — **N/A**: 4 named majors on Binance, no HL-store universe; the ex-post
    choice of survivors is disclosed in §6 as the campaign's survivorship caveat.

## 11. DELIVERABLES
`PREREG.md` (this file) + `PREREG.sha256`, `hlbot/signals/pnf.py`, `tests/test_pnf.py`,
`harness.py`, `out_run.txt`, `results.csv`, `verdict.json`, `DISCLOSURES.md`, `FINDINGS.md`
(centrepiece = the Donchian-redundancy table and the SMA200 head-to-head; Vietnamese "Cho user"
section answering "P&F có ra alpha không" plainly). Ruff clean. No `git commit` by the researcher.

**Any deviation from this document — including one forced by data — goes in `DISCLOSURES.md`
with its direction of bias.**
