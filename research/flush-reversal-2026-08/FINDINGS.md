# FINDINGS — flush-reversal-2026-08

**Alpha Researcher (opus) · 2026-08-30 · PREREG frozen before any forward return was computed.**
Artifacts: `PREREG.txt` · `flush_study.py` · `out_run.txt` · `results.csv` (329 rows).

## VERDICT: **NOT MECHANISM-CONFIRMED → dump-continues survives its strongest available challenge.**
### Kill-type **4 (redundant-with-price)**, with kill-type 1 (zero-info) at the 6h horizon.

The sharpest scientific objection to the lab's four "dump continues" kills was that all four
conditioned on **price + volume** and therefore could not see **positioning**. This campaign
supplied the missing variable — Binance USDT-M **open interest**, 2020-09 → 2026-06 — and
split every large 4h down-bar into a forced-flow leg (OI collapses) and an information leg
(OI survives). The split itself is real and large: mean ΔOI is **−6.57%** in FLUSH versus
**+2.47%** in INTACT. **The forward returns do not follow.** Two of three horizons cleared the
frozen numeric bar, and **both then died on the mandatory price control**: a matched-count
split of the *same 427 events* on a *pure-price* quantity reproduces **99.0%** of the 24h gap
and **186.9%** of the 72h gap. Under the frozen §7(b) rule (≥70% ⇒ KILL type 4) neither
survives, so verdict rule V5 fails and MECHANISM-CONFIRMED is unavailable.

**The cleanest single number: across the 14 registered looks the smallest block-bootstrap p is
0.0152, against a Bonferroni threshold of 0.05/14 = 0.00357; the largest naive |t| anywhere on
the powered 4h grid is 1.56.** Nothing is significant after the campaign's own multiplicity
budget — before any control is even applied.

Per the frozen rule, **no Tier-2 event-strategy design is noted** (that was licensed only on
MECHANISM-CONFIRMED), and **no cell receives candidate status** under any outcome.

---

## 1. DATA COVERAGE — verified, and the brief was exactly right

| store | files | rows | range | note |
|---|---|---|---|---|
| `data_store/effort/BTCUSDT/4h` | 78 | 14237 | 2020-01-01 00:00 → 2026-06-30 20:00 | **OI non-null 12772, starts 2020-09-01** |
| `data_store/effort/BTCUSDT/1d` | 78 | 2373 | 2020-01-01 → 2026-06-30 | OI non-null 2129, starts 2020-09-01 |
| `data_store/binance/BTC/4h` | 78 | 14230 | 2020-01-01 → 2026-06-29 16:00 | price (SPOT) |
| `data_store/binance/BTC/1h` | 80 | 58273 | 2020-01-01 → 2026-08-26 08:00 | price; 32 bars missing vs full grid |
| `data_store/binance/BTC/1d` | 80 | 2429 | 2020-01-01 → 2026-08-25 | price |

Columns present: `ts, cvd, cvd_delta, oi, oi_value, oi_delta, funding, ls_ratio, taker_ratio`.
**The brief's claim "OI starts 2020-09; series ends 2026-06-30" is CONFIRMED exactly** (first OI
bar 2020-09-01 00:00, last 2026-06-30 20:00). Joined 4h research sample = 14230 bars, of which
**12743 usable** after the frozen exclusion rule (2020-09-01 04:00 → 2026-06-29 12:00, 5.82 yr).
14 bars were dropped: `oi` contains **10 exact zeros** (which make the ratio infinite) plus **2
null-OI bars, both on 2024-02-16**. No interpolation, no fill.

**Two unit/provenance facts pinned before the freeze, both load-bearing:**
1. `oi` is in **base units (BTC)**: median(`oi_value`/`oi`/close) = **0.9997** (q05 0.9977,
   q95 1.0023). So `oi_value` = oi × price and is *mechanically* dragged down by the very price
   drop being conditioned on. **`oi_value` was banned by the PREREG; only `oi` is used.** Using
   the notional column would have manufactured the result this campaign was testing for.
2. `oi` at bar *t* is the **last 5-minute reading inside bar t**, so it is complete at that
   bar's close ⇒ ΔOI over bars *t..t+1* is known at the **close of bar t+1**, which is the
   frozen decision anchor. No look-ahead exists at that anchor.

Price is Binance **spot**; OI is the **USDT-M perp** (no OI exists for spot). The 4h close equals
the 1h close at (bar_open+3h) with **max relative difference 0.000e+00** over 14223 shared bars,
so the 1h series is an exact refinement of the 4h grid and legitimately anchors the 6h horizon.

---

## 2. EVENT COUNTS

Drop event = 4h return ≤ −2·σ(60 bars, **shifted 1** so the event bar is excluded from its own
threshold): **n = 427 = 3.35% of usable bars**, present in every year —
2020: 23 · 2021: 76 · 2022: 76 · 2023: 59 · 2024: 71 · 2025: 73 · 2026: 49.
Non-overlapping clusters: 402 (≥2 bars apart), 329 (≥6), 257 (≥18).

| cell | rule (ΔOI over t..t+1) | n | HALF-1 (2020-09→2023) | HALF-2 (2024+) | mean event-bar ret | mean ΔOI |
|---|---|---|---|---|---|---|
| **FLUSH** | ΔOI ≤ −2% (primary) | **177** | 111 | 66 | −337.1 bps | **−6.57%** |
| **INTACT** | ΔOI ≥ −0.5% | **192** | 97 | 95 | −289.1 bps | **+2.47%** |
| FLUSH3 | ΔOI ≤ −3% (sensitivity) | 143 | 94 | 49 | −352.4 bps | −7.55% |
| MIDDLE | −2% < ΔOI < −0.5% (descriptive) | 58 | 26 | 32 | −263.6 bps | −1.25% |
| AFTERDROP_ALL (baseline B1) | all drop events | 427 | 234 | 193 | −305.5 bps | −1.78% |

All four verdict-relevant n-gates are met: n ≥ 40 per cell on the full sample **and** in each
half (V3, V4). This campaign is not blocked on sample size at 4h. (One event loses its price
anchor per horizon ⇒ 176 usable in FLUSH.)

---

## 3. THE FLUSH vs INTACT TABLE (the campaign's central result)

Forward return from the **close of bar t+1**, in **bps**. All-bars baseline B2 = every usable bar
from its own close. Bar = **26.0 bps** (2 × 13 bps costs, the brief's literal wording; the softer
13 bps line is shown only as a marker).

| horizon | FLUSH mean / median (n) | INTACT mean / median (n) | **GAP** | median gap | HALF-1 gap | HALF-2 gap | t | p_boot | vs 26 bps |
|---|---|---|---|---|---|---|---|---|---|
| **6h** | **−3.07** / +6.48 (176) | −11.83 / −0.84 (192) | **+8.76** | +7.32 | +6.22 [110/97] | +15.89 [66/95] | 0.41 | 0.679 | **fail** |
| **24h** | **+62.67** / +42.70 (176) | +19.13 / +39.35 (192) | **+43.54** | +3.35 | +11.37 [110/97] | +72.29 [66/95] | 1.23 | 0.223 | PASS |
| **72h** | **+73.07** / +20.43 (176) | +13.62 / +50.18 (192) | **+59.45** | **−29.75** | +67.24 [110/97] | +31.59 [66/95] | 1.00 | 0.367 | PASS |

Context rows (same run):

| horizon | B2 all-bars | B1 after-drop-uncond | FLUSH − B1 (p_boot) | INTACT − B1 | FLUSH − B2 | INTACT − B2 |
|---|---|---|---|---|---|---|
| 6h | +3.67 | −16.26 | +13.19 (0.249) | +4.43 | −6.74 | −15.50 |
| 24h | +12.07 | +14.07 | **+48.60 (0.0152)** | +5.06 | +50.60 | +7.06 |
| 72h | +36.69 | +18.95 | +54.12 (0.147) | −5.33 | +36.38 | −23.07 |

Sensitivity threshold −3% (FLUSH3 − INTACT): 6h **+2.15** (halves −1.34 / +12.73 — **sign flips**),
24h **+33.87** (halves −2.03 / +68.25 — **sign flips**), 72h **+73.18** (halves +79.22 / +41.52).

**Read it straight.** The *sign* is on the hypothesis's side everywhere: FLUSH ≥ INTACT at all
three horizons, on both thresholds, in both halves at −2%, and on the 1d grid too. That is the
strongest thing this campaign found and it deserves to be stated. But three facts sit on top of
it: the 6h gap is 8.76 bps (below even the 13 bps marker, t = 0.41 — economically nothing); the
**median gap at 72h is −29.75 bps while the mean is +59.45** (the mean is a tail, not a
tendency); and no gap is significant after multiplicity.

### 1d grid — BLOCKED-N, declared in advance
61 drop events, FLUSH n=38, INTACT n=19 — both **below the n ≥ 40 bar, which PREREG §5 predicted
before the run and refused to loosen**. Gaps: 24h **+96.25**, 72h **+247.45**, both halves same
sign. These are the biggest numbers in the campaign and they are **not evidence**: they are driven
by a 19-event INTACT cell (24h mean −88.90, 72h −176.56). Reported for completeness, labelled
BLOCKED-N, and given zero verdict weight.

---

## 4. KILL-ONLY BATTERY — where the two qualifying cells died

Both 24h and 72h @ −2% passed V1 (≥26 bps), V2 (same sign both halves), V3 and V4 (n ≥ 40 full
and per half). The battery is what settles them.

| check (PREREG §7) | 6h | **24h** | **72h** | reading |
|---|---|---|---|---|
| (a) sensitivity −3% sign agrees | +2.15 ok | +33.87 ok | +73.18 ok | full-sample sign agrees; **its halves flip at 6h/24h** |
| **(b) PRICE PLACEBO** (matched count) | +14.29 = **163%** | +43.11 = **99.0%** | +111.09 = **187%** | **KILL type 4 at every horizon** |
| (c) VOLUME PLACEBO (matched count) | −15.09 = −172% | −23.24 = −53% | +28.37 = +48% | does **not** reproduce ⇒ this is *not* the dump-on-volume corpse |
| (d) cost ×1.5 (39 bps bar) | fail | PASS (43.54) | PASS (59.45) | 24h clears by 4.5 bps |
| (d) entry delay +1 bar | 8.76 → **+40.61** | 43.54 → **+17.57 (fail)** | 59.45 → +73.62 | wild instability, both directions |
| (e) crash-strip top-20 \|fwd\| | 8.76 → +0.62 | 43.54 → +42.09 | 59.45 → +45.25 | **not** an event lottery (survives) |
| (f) cluster dedupe | 8.76 → +10.04 | 43.54 → +50.30 | 59.45 → **−22.22 (SIGN FLIP)** | 72h gap lives in *repeat firings inside one cascade* |
| (g) phase breakdown (10 cells) | 7+/3− | 8+/2− | **5+/5−** | 72h is a coin flip across phase |
| (h) MIDDLE monotonicity | −70.99 | **−150.18** | −127.59 | **non-monotonic — MIDDLE is the WORST cell everywhere** |

**(b) is decisive and is the campaign's answer.** The placebo re-splits the *same 427 events* by
`p2 = close[t+1]/close[t−1] − 1` — the **price** move over the identical two-bar window the OI
response is measured over — cutting at the quantiles that reproduce the FLUSH (177) and INTACT
(192) counts. The event sets are genuinely different (FLUSH ∩ PRICE_LOW = 96/177, i.e. 54%
overlap), yet the pure-price version delivers the same advantage at 24h and **twice** the
advantage at 72h. Whatever the FLUSH cell is picking up, price alone picks it up at least as
well. That is the CVD campaign's lesson applied and it is the frozen definition of kill-type 4.

Mechanically this is unsurprising in hindsight: within drop events ΔOI correlates **+0.322** with
the two-bar price move (rank 0.149, measured pre-freeze), so "big OI drop" is partly "deeper
two-bar fall", and entering at the close of a deeper fall buys a lower base. The volume placebo
*not* reproducing the gap (row c) is the useful complement: the axis at work is 2-bar price
continuation, not trading intensity.

**(h) is the strongest internal contradiction.** If forced-flow intensity drove a bounce, the
dose-response should be monotone: MIDDLE (mean ΔOI −1.25%) should sit *between* FLUSH and INTACT.
It does not. MIDDLE is the worst cell at every horizon (−70.99 / −150.18 / −127.59 bps) while
both flanking cells are ≥ 0 at 24h and 72h. With n=58 and σ≈435 bps at 24h that is ≈2.6 SE below
zero — most plausibly noise given 14 looks, but under either reading it is evidence *against* a
graded forced-flow effect, never for one.

Phase breakdown (mandatory, §5/G2c) was run on the event set for FLUSH, INTACT, FLUSH3, MIDDLE
and AFTERDROP_ALL — covering every cell with |Sharpe_event| ≥ 0.7 (FLUSH 24h 1.01, FLUSH3 24h
0.78 / 72h 0.77, MIDDLE 6h −0.97 / 24h −1.09, AFTERDROP 6h −0.67; the only ≥0.7 rows not covered
are `B2_ALLBARS`, which is BTC's own overlapping-window drift and not an alpha, and the two
kill-only placebo cells). 177 phase rows are in `results.csv`. Per-phase 24h gaps span −114.22
(H24-36@2020|down) to +225.65 (H06-18@2020|down); at 72h they span −148.99 to +476.06 and are
5 positive / 5 negative. No phase-local pocket is claimed: with n as low as 5-11 per phase cell
and a sample covering ~1.5 halving cycles, these are descriptive only.

---

## 5. THE MECHANISM VERDICT, PLAINLY

**The Coval-Stafford / Campbell-Grossman-Wang prediction is not visible on BTC at 4h resolution
over 2020-09 → 2026-06.** Positioning data was the one thing the four prior kills lacked; it is
now in hand; conditioning on it does not produce a distinguishable bounce. The FLUSH−INTACT sign
points the hypothesised way at every horizon and never contradicts it, but the difference (i) is
economically nil at 6h, (ii) fails multiplicity at 24h and 72h, (iii) is fully reproduced by a
pure-price split of the same events, (iv) has no monotone dose-response, and (v) inverts at 72h
under cluster dedupe. **Dump-continues survives its strongest available challenge.**

One correction the campaign *does* make to the corpus, and it should not be over-read: at
BTC-single-asset 4h scale, post-drop returns are not notably *negative* either. B1 after-drop
means are **−16.26 / +14.07 / +18.95 bps** at 6/24/72h against all-bars **+3.67 / +12.07 /
+36.69**. So "large BTC down-bars keep falling" is not what these data show; they show post-drop
returns ≈ the unconditional drift (a touch under it at 72h). The prior kills were mostly
cross-sectional/altcoin/daily (dump-on-volume XS daily, crash-event ISOLATED −8.6%/10d); the
statement this campaign licenses is narrower and cleaner: **on BTC, neither direction is
exploitable after a −2σ 4h drop, and knowing whether leverage was destroyed does not change
that.**

### Scope of the null (what is NOT killed)
This is a null about **one asset, one venue's OI, one bar resolution**. It does not kill:
(1) the **XS version** — F12 Tier-B on `hl_forward/ctx` OI across 176 coins, where forced flow in
a thin alt is a far larger fraction of its book than in BTC (still BLOCKED-DATA until ~2026-12);
(2) **sub-4h resolution** — a real cascade resolves in minutes, and the t..t+1 window may contain
both the flush and its bounce, making a genuine effect invisible after the window (PREREG §6.5,
declared before the run);
(3) **cross-venue flush** — Binance perp OI is one venue's positioning.

---

## 6. ANOMALIES (for QA)

1. **MIDDLE inversion** (§4h): the intermediate OI bucket is the worst cell at all three horizons.
   No dose-response. Worth a QA eye — it is the single most unexpected number in the run.
2. **Entry-delay instability**: shifting entry one bar takes the 6h gap 8.76 → 40.61 and the 24h
   gap 43.54 → 17.57. A mechanism robust enough to trade should not swing like that; this is the
   texture of noise.
3. **−3% halves flip** at 6h and 24h (HALF-1 −1.34 / −2.03) even though the full-sample sign
   agrees with −2%. Threshold-fragile.
4. **72h cluster-dedupe sign flip** (+59.45 → −22.22, n 133/139): the 72h gap does not survive
   removing repeat firings inside the same cascade — i.e. it is not carried by independent
   episodes. Note it survived the crash-strip, so it is *clustering*, not a tail lottery.
5. **72h mean +59.45 vs median −29.75**: the only horizon where mean and median disagree in sign.
6. **HALF-2 structural shift in INTACT**: 24h mean +57.63 (HALF-1) → −20.18 (HALF-2). Post-ETF,
   drops with intact OI look more like continuation — the one fragment of the story that is alive
   in the recent half — but FLUSH weakens too (69.00 → 52.11) and the whole comparison still
   fails the price control. HALF-2 FLUSH n=66 vs HALF-1 111: **flush events are becoming rarer**
   (66 in 2.5yr vs 111 in 3.3yr) while INTACT events are not (95 vs 97) — consistent with a
   less leverage-driven, more spot/ETF-driven market. That trend, if it continues, is itself an
   argument that the F12 XS campaign should not wait too long.
7. **Data**: 10 exact zeros in `oi` plus 2 null bars (2024-02-16) ⇒ 14 bars dropped (0.11%). One
   event loses its price anchor at each horizon (176 of 177 usable in FLUSH).
8. `B2_ALLBARS` shows Sharpe_event 1.14/1.85/3.29 — that is BTC's own drift measured on
   *overlapping* windows, not an alpha, and must not be quoted as one.

---

## 7. DEVIATIONS FROM PREREG (full disclosure)

1. **The script ran three times.** Run 1 produced every frozen number. Runs 2-3 changed
   **printing only**: fixing a display bug (`df.sample` resolved to the DataFrame *method*, so the
   final summary table printed empty), printing the already-registered §7d entry-delay gap, adding
   a naive t (arithmetic on already-reported std/n), and extending the mandatory phase breakdown
   from {FLUSH, INTACT} to every cell with |Sharpe| ≥ 0.7 as §5 requires. The RNG is seeded
   (`default_rng(20260830)`), and **every number is identical across runs** — verifiable by
   comparing the gap lines. No threshold, cell, horizon, anchor, baseline or pass-bar changed.
2. **The kill-only battery was computed at all horizons**, not only for cells reaching
   MECHANISM-CONFIRMED as §7 says. Justification: by construction these checks can only
   invalidate, never promote, so running them everywhere adds scrutiny and cannot rescue a failing
   cell. The §7(b) 70% rule was applied exactly as frozen to the two cells that did reach V1-V4.
3. Look budget: **14 registered looks, all 14 reported**, none reaching MECHANISM-CONFIRMED.
   Bonferroni 0.05/14 = 0.00357; smallest observed p = 0.0152 (FLUSH − B1 at 24h).

---

## 8. PROPOSED REGISTRY LINES (PM adjudicates; researcher does not edit the registry)

**GRAVEYARD** —
`| Post-drop reversal conditioned on OI flush (BTC 4h, 2020-09→2026-06) | 4 (+1 at 6h) | Split is real (ΔOI −6.57% vs +2.47%) but forward gap is fully reproduced by a matched-count PURE-PRICE split of the same events (99% at 24h, 187% at 72h); no monotone dose-response (MIDDLE worst cell); 72h inverts under cluster-dedupe; min p 0.0152 vs Bonferroni 0.00357 | XS version on hl_forward/ctx OI (F12 Tier-B) and sub-4h resolution remain UNTESTED — this kill is BTC/4h/Binance-perp only | research/flush-reversal-2026-08/ |`

**Meta-lesson for ARCHITECTURE §E** — the price-baseline control (born in cvd-effort) has now
killed a second campaign whose raw numbers passed the frozen bar. Recommend it be promoted from
a per-campaign §7 item to a **standing G2 requirement for every conditional-return study**: any
conditioning variable must be scored against a matched-count split of the *same events* on the
price shadow of that variable over the *same window*. Two campaigns, two different data families
(order flow, positioning), same failure mode.

**FORWARD-MONITORS candidate (free, $0)** — flush-event frequency is decaying (111 events in
3.3yr → 66 in 2.5yr while INTACT holds flat). If the F12 XS campaign is to run on a market that
still deleverages, the ctx-OI panel should be checked for flush occurrence *before* 2026-12
rather than after.
