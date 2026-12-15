# FINDINGS — campaign `prism-2026-09` (the PRISM book, mechanised)

**Stage: Tier-1 / STAGE 1.** Nothing here is validated, deployable or a recommendation.
Pre-registration frozen 2026-09-19 before any signal→return number
(`PREREG.sha256` = `83738bc9d58ad7a5ab9ea918697c4531a39d0c520e3b97feeeb5bdd2a26de48d`).
Deviations: `DISCLOSURES.md` (D1-D7; **D1, D2, D6, D7 material**). Full log: `out_run.txt`;
every table below is printed by `report.py` (`scratch/out_report.txt`); cells in `results.csv`;
verdicts in `verdict.json`.

## 0. VERDICT

**The PRISM book, built faithfully (five axes, six phases named on the daily chart, chapter-11
entry, chapter-12 filters, no profit target), has no measurable edge on Binance perps 2020-2026.**

| look | what the book says | 1d | 4h |
|---|---|---|---|
| **L1** ch.11 Markup pullback (LONG) / Markdown rally (SHORT) — *the entry the bot ships* | "the final Dead bar of the pullback at the Dragon, close to an old node edge, while value holds steady and Stochastic still shows an upward range shift. This is where all five axes tell one story" (8.2) | **PARKED (n-blocked)**: fires **2 (long) / 4 (short) times across 73 symbols in 6.7 years** — the five axes essentially never tell one story on the same daily bar | **KILL type 1**: LONG n=27, **−0.50R vs a phase-matched random entry** (TEST −0.67, CI [−0.92, −0.39]); SHORT n=152, +0.29R but **TRAIN −0.37 / TEST +0.67**, CI covers 0 in both, and the lift is **entirely in the top-20 trades** (crash-strip lift −0.29) |
| **L2** ch.10/11 Re-accumulation low test (LONG) / Re-distribution (SHORT) | "Entry trigger: Like Accumulation, but with smaller size … Stop: Below the range low" | LONG **KILL 3** (+0.91R that is **one 2020 trade of +18R**; stripped −0.03; TEST +0.01) · SHORT **KILL 3** (n=23, stripped ≈ 0) | LONG **KILL 1** (−0.32R) · SHORT **KILL 4** (+0.13R; an EMA-200 pullback reproduces 104%) |
| **L3** ch.9 by-event: Test of Spring / LPS after SOS (LONG), UT-test / LPSY after SOW (SHORT) | "LPS … is usually the best risk-reward entry in the structure" | LONG **KILL 1** (n=379, +0.00R) · SHORT **FORWARD-ONLY** (n=109, FULL +0.84R, TEST +1.07 CI [+0.18, +2.27], **TRAIN +0.14 inconclusive**, majors n=7 **−0.87R**, 2025 carries it, DSR 0.00) | LONG **KILL 4** (+0.17R, but **−0.02R vs an SMA200-state random entry**; 2024 alt-pump band +1.82 carries it) · SHORT **KILL 4** (+0.09R; EMA-pullback control 2.4×) |

**Which axis carries the edge (H2)?** None on 4h: adding any single axis to the daily phase moves
expectancy by −0.005 … +0.08R. On 1d-LONG every single axis adds +0.22 … +0.38R over a random
entry *in the same Markup phase* (both halves positive) — **but the Markup phase itself is a
late, rare subset of the SMA200-UP state (4.4% of bars; 86% of it sits inside SMA200-UP, and it is
only 12% of SMA200-UP), and a random entry in Markup under the book's exit trails a random entry in
SMA200-UP by 0.3-0.5R.** The confirmation axes claw back part of what the Migration classifier
gives away. Net of the classifier, nothing is left.

**Chapter-12 filters** remove 10-30% of trades and change the lift by ±0.1-0.4R with no consistent
sign (better in 5 cells, worse in 7). **Parameter alternatives** flip L1-SHORT-4h between −0.12R
(14-day cycles) and +0.72R (strict Dead), i.e. the one positive L1 cell is a parameter artefact.

Kill-type summary: type 1 ×4 (zero-info), type 3 ×2 (tail), type 4 ×3 (redundant with regime /
price-only pullback), PARKED ×2 (n-blocked by construction), FORWARD-ONLY ×1.

---

## 1. WHAT WAS RUN

- Book: all 16 chapters read (`ESSENCE.md`, every rule quoted). The book states **no numeric
  parameter at all** — not the Sonic R periods, the VSA baseline, the profile lookback, the cycle
  length or the stochastic settings (the live EN/VI pages were checked). Sonic R convention
  (34/89/200) and declared readings were used and tested one-at-a-time (§4).
- Engine `prism.py` (pure, causal; unit tests `tests/test_prism.py`: VSA classes, ribbon and Dragon
  dwell, six-phase classifier on a synthetic markdown→accumulation→markup path, node detection,
  truncation/append causality, daily→4h as-of mapping, model fires once per dwell). Shipped
  `hlbot/signals/prism.py` verified bar-for-bar (`scratch/verify_shim.py`: 192 comparisons, 0
  mismatches).
- Data: Binance USDⓈ-M perps, **73 symbols** (survivorship-biased; hits book and null identically),
  1d and 4h, 2020-01 → 2026-08, TRAIN 2020-23 / TEST 2024-26. Daily phase, Migration and
  Stochastic mapped to 4h as-of the last closed daily bar.
- Exits (identical for book and nulls): **E1 book** = stop below the 10-bar extreme − 0.35 ATR, exit
  on thesis invalidation (L1: close through EMA89; all: daily money flow flips), 250-bar cap;
  E2 next node / VA edge target; E3 3×ATR trail; E4 fixed 2R. Entry next open; NET = 5 bps/side +
  Binance funding.
- Nulls, 200 draws, count-matched per symbol/period: **N1** any bar, **N2 (primary)** same daily
  phase, **N3** same SMA200 state (#014 control). G2g: count-matched Donchian breakout and EMA-n
  pullback in the SMA200 regime.
- Cells: 12 primary (3 looks × 2 sides × 2 TFs) × 4 exits; 36 ablation (leave-one-out + add-one-in),
  12 filters-OFF, 36 parameter alternatives; **n_trials = 12 independent / 132 nested**.

## 2. §A — THE FROZEN BAR: 0 of 12

E1, next-open, NET, vs N2. B1 = lift ≥ +0.25R with CI > 0 in both halves · B3 = price-only control
reproduces < 70% · B5 = gross lift > 0.

| cell | n FULL | n TR/TE | tr/yr/sym | hit | payoff | N2 payoff | expR | N2 expR | lift FULL | lift TRAIN [CI] | lift TEST [CI] | lift GROSS | bps | N2 bps | G2g | B1 | B3 | B5 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 L 1d | 2 | 1/1 | 0.18 | .00 | — | 3.28 | −0.82 | −0.71 | −0.11 | — | — | −0.13 | −607 | −779 | — | ✗ | ✗ | ✗ | PARKED (n-blocked) |
| L1 L 4h | 27 | 12/15 | 0.25 | .19 | 1.02 | 2.22 | −0.51 | −0.01 | **−0.50** | −0.32 [−0.84,+0.51] | **−0.67 [−0.92,−0.39]** | −0.51 | −115 | −44 | — | ✗ | ✗ | ✗ | **KILL 1** |
| L1 S 1d | 4 | 3/1 | 0.23 | .00 | — | 2.73 | −1.02 | +0.12 | −1.14 | — | — | −1.11 | −498 | +41 | — | ✗ | ✗ | ✗ | PARKED (n-blocked) |
| L1 S 4h | 152 | 62/90 | 0.47 | .20 | 5.22 | 1.79 | +0.20 | −0.09 | +0.29 | **−0.37** [−0.70,+0.12] | **+0.67** [−0.30,+2.05] | +0.30 | −19 | −65 | 0.14 | ✗ | ✓ | ✓ | **KILL 1 (sign flip)** |
| L2 L 1d | 38 | 18/20 | 0.22 | .08 | 23.1 | 3.66 | +0.92 | +0.02 | +0.91 | +2.02 [−1.90,+9.57] | +0.01 [−0.28,+0.51] | +0.92 | +468 | −321 | 0.25 | ✗ | ✓ | ✓ | **KILL 3** (tail) |
| L2 L 4h | 229 | 154/75 | 0.60 | .10 | 6.18 | 3.82 | −0.30 | +0.03 | −0.32 | −0.29 [−0.71,+0.25] | −0.46 [−0.96,+0.24] | −0.33 | −168 | −36 | — | ✗ | ✗ | ✗ | **KILL 1** |
| L2 S 1d | 23 | 3/20 | 0.23 | .26 | 3.25 | 1.02 | +0.09 | −0.27 | +0.36 | −0.22 [−0.41,+0.03] | +0.46 [−0.28,+1.27] | +0.33 | +58 | −869 | 0.45 | ✗ | ✓ | ✓ | **KILL 3** (tail) |
| L2 S 4h | 277 | 84/193 | 0.76 | .14 | 6.31 | 2.21 | +0.00 | −0.12 | +0.13 | +0.10 [−0.44,+0.75] | +0.13 [−0.28,+0.62] | +0.12 | +30 | −132 | **1.04** | ✗ | ✗ | ✓ | **KILL 4** |
| L3 L 1d | 379 | 233/146 | 0.97 | .16 | 4.55 | 6.14 | −0.14 | −0.14 | +0.00 | −0.23 [−0.78,+0.44] | +0.27 [+0.02,+0.60] | −0.02 | −30 | −337 | 1.73 | ✗ | ✗ | ✗ | **KILL 1** |
| L3 L 4h | 1967 | 1278/689 | 4.89 | .11 | 9.61 | 7.46 | +0.14 | −0.02 | +0.17 | −0.08 [−0.29,+0.15] | +0.66 [+0.04,+1.43] | +0.16 | +8 | −31 | — (N3 lift −0.02) | ✗ | ✗ | ✓ | **KILL 4** |
| L3 S 1d | 109 | 36/73 | 0.35 | .37 | 3.80 | 2.00 | +0.62 | −0.22 | +0.84 | +0.14 [−0.22,+0.55] | **+1.07 [+0.18,+2.27]** | +0.83 | +276 | −292 | 0.20 | ✗ | ✓ | ✓ | **FORWARD-ONLY** (D7) |
| L3 S 4h | 1033 | 433/600 | 2.57 | .18 | 4.36 | 4.22 | −0.04 | −0.13 | +0.09 | +0.09 [−0.15,+0.39] | +0.11 [−0.10,+0.34] | +0.08 | −3 | −73 | **2.41** | ✗ | ✗ | ✓ | **KILL 4** |

Rule 7h (money): the only cells with a positive NET bps/trade are L2-L-1d (+468, one trade), L3-S-1d
(+276 bps), L2-S-1d (+58) and L2-S-4h (+30). Everything else loses money per trade before
considering that these are ≤ 1 trade/yr/symbol. DSR (TEST, per-trade R, trial set = 64 E1 cells
with n ≥ 15; D7): **0.000 for every cell** at n_trials = 12 and 132; PSR vs 0 reaches 0.999 only for
L3-S-1d (n=73) and L3-L-4h (n=689, +0.07 SR/trade).

## 3. §B — THE CENTREPIECE: SETUP vs NULL, AND WHICH AXIS CARRIES IT

### 3.1 Exit decomposition (FULL, NET): the payoff belongs to the exit, again

| cell | exit | n | book expR | book payoff | N2 expR | N2 payoff | book/N2 hold |
|---|---|---|---|---|---|---|---|
| L1 S 4h | E1 book | 152 | +0.20 | 5.22 | −0.09 | 1.79 | 23/22 |
| L1 S 4h | E2 next node | 145 | −0.17 | 1.22 | −0.03 | 1.29 | 8/19 |
| L1 S 4h | E3 3×ATR trail | 144 | +0.05 | 2.98 | −0.02 | 1.71 | 13/23 |
| L1 S 4h | E4 fixed 2R | 143 | −0.16 | 1.82 | −0.04 | 1.86 | 11/28 |
| L1 L 4h | E1 book | 27 | −0.51 | 1.02 | −0.01 | 2.22 | 9/18 |
| L3 L 4h | E1 book | 1967 | +0.14 | 9.61 | −0.02 | 7.46 | 55/57 |
| L3 L 4h | E2 next node | 2603 | −0.09 | 1.24 | −0.09 | 1.33 | 17/19 |
| L3 S 1d | E1 book | 109 | +0.62 | 3.80 | −0.22 | 2.00 | 65/45 |
| L3 S 1d | E3 3×ATR trail | 113 | +0.71 | 1.90 | −0.02 | 1.49 | 34/28 |

The book's "no target, exit on invalidation" (E1) produces the highest payoff ratios in the
campaign — **for random entries too** (N2 payoff 3.7-7.5 in the L2/L3 cells). Under the task's
"next histogram level" target (E2) every cell is within ±0.1R of its null. As in
`rare-setups-2026-09`, changing the exit moves a cell more than changing the entry.

### 3.2 Axis ablation — L1, E1, lift vs the phase-matched null (N2) and the SMA200 null (N3)

Leave-one-out (`noX`) removes one axis' conditions; add-one-in (`onlyX`, D2) keeps the daily phase
and adds exactly one axis.

| cell | full | noR | noI | noS | noM | noStoch | onlyR | onlyI | onlyS | onlyStoch |
|---|---|---|---|---|---|---|---|---|---|---|
| **L1 L 1d** n | 2 | 17 | 63 | 8 | 7 | 4 | 146 | 88 | 203 | 281 |
| lift vs N2 | −0.11 | −0.08 | −0.09 | +1.86¹ | −1.04 | −0.46 | **+0.38** | **+0.30** | **+0.23** | **+0.24** |
| TRAIN / TEST | | +0.07/−0.69 | −0.06/−0.08 | +2.95/−0.13 | | | +0.46/+0.34 | +0.70/+0.16 | +0.49/+0.17 | +0.72/+0.06 |
| lift vs N3 (SMA200) | −1.27 | −0.59 | −0.63 | +1.08¹ | −1.04 | −1.04 | **−0.09** | **−0.14** | **−0.14** | **−0.16** |
| **L1 L 4h** n | 27 | 158 | 225 | 101 | 286 | 31 | 875 | 1300 | 2306 | 5508 |
| lift vs N2 | −0.50 | −0.08 | −0.11 | −0.24 | −0.33 | −0.42 | +0.07 | +0.04 | −0.01 | +0.02 |
| lift vs N3 | −0.57 | −0.17 | −0.22 | −0.30 | −0.32 | −0.56 | −0.05 | −0.09 | −0.15 | −0.10 |
| **L1 S 1d** n | 4 | 82 | 178 | 20 | 43 | 22 | 532 | 281 | 612 | 690 |
| lift vs N2 | −1.14 | +0.18 | +0.07 | −0.31 | +0.31 | −0.30 | +0.12 | +0.02 | +0.16 | +0.20 |
| TRAIN / TEST | | −0.04/+0.34 | +0.10/+0.09 | | −0.27/+0.57 | | +0.03/+0.30 | −0.05/+0.19 | +0.17/+0.26 | +0.20/+0.34 |
| **L1 S 4h** n | 152 | 734 | 937 | 379 | 1097 | 208 | 2496 | 3363 | 7947 | 14846 |
| lift vs N2 | +0.29 | +0.04 | +0.05 | +0.14 | +0.04 | +0.16 | +0.08 | +0.07 | +0.06 | +0.01 |
| TRAIN / TEST | −0.37/+0.67 | +0.06/−0.00 | −0.06/+0.11 | −0.08/+0.29 | −0.11/+0.18 | −0.30/+0.42 | +0.06/+0.10 | +0.12/+0.02 | +0.13/−0.00 | +0.08/−0.04 |

¹ n = 8, one +17R trade.

Reading: **(a)** on 4h no axis adds information (|lift| ≤ 0.08R at n = 875-14 846); the full L1
cells are worse than any of their parts because the conjunction of six gates leaves 27-152 trades
whose sign is period luck. **(b)** On 1d-LONG each axis alone adds +0.2-0.4R over a random Markup
entry with both halves positive — Rhythm (Dragon touch, +0.38) is the strongest, Intensity (quiet
candle after a Harmony impulse, +0.30) second — **yet all four are 0.09-0.16R below a random entry
in the SMA200-UP state**. The daily Markup phase (value migrating up for two completed months,
ribbon aligned, money flow not down) is a late trend label: random entries in it under the book's
exit average −0.22R, against +0.24R for random SMA200-UP entries. **(c)** Removing Migration
(`noM`, ribbon-only phase) does not rescue L1 (−0.33 / +0.04R on 4h).

**H2 answer:** the book's thesis — that the volume axes (Intensity, Migration) decide — is not
supported. Intensity alone adds about as much as Structure or Stochastic alone; Migration as the
phase-namer subtracts. Nothing survives the SMA200 control.

## 4. §C — CHAPTER-12 FILTERS ON/OFF AND PARAMETER READINGS

| cell | n ON | lift ON | n OFF | lift OFF | | cell | n ON | lift ON | n OFF | lift OFF |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 L 4h | 27 | −0.50 | 32 | −0.32 | | L2 S 4h | 277 | +0.13 | 295 | +0.08 |
| L1 S 4h | 152 | +0.29 | 214 | +0.24 | | L3 L 1d | 379 | +0.00 | 447 | +0.18 |
| L2 L 1d | 38 | +0.91 | 42 | +0.77 | | L3 L 4h | 1967 | +0.17 | 2313 | +0.20 |
| L2 L 4h | 229 | −0.32 | 237 | +0.10 | | L3 S 1d | 109 | +0.84 | 165 | +0.50 |
| L2 S 1d | 23 | +0.36 | 24 | +0.30 | | L3 S 4h | 1033 | +0.09 | 1273 | +0.14 |

The filters (silence, post-climax ban, aging trend) are a 10-30% haircut on n with no consistent
effect on quality — they neither create nor destroy an edge.

Parameter alternatives, L1 S 4h (the one L1 cell with n > 100): base +0.29 · ribbon 21/55/144
+0.05 · VSA baseline 100 +0.68 · strict Dead +0.72 (n=79) · profile 250 +0.21 · **14-day cycles
−0.12** · stoch 21,5,5 +0.29 · faint +0.39 · harmony 0.5 **−0.07** · stretch 0.5 +0.27. TRAIN is
negative in 9 of 10 readings. L1 L 4h is negative in 10 of 10 readings (−0.26 … −1.07).

## 5. §D — PRICE-ONLY CONTROLS AND THE PHASE vs SMA200

| cell | book N3 lift | Donchian-N (count-matched) | EMA-n pullback | best ratio |
|---|---|---|---|---|
| L1 S 4h | +0.27 | N=300d: −0.00 | n=200: +0.04 | 0.14 |
| L2 L 1d | +1.06 | +0.26 | +0.12 | 0.25 |
| L2 S 4h | +0.07 | −0.05 | +0.07 | **1.04** |
| L3 L 1d | +0.15 | +0.09 | +0.26 | **1.73** |
| L3 S 1d | +0.79 | −0.05 | +0.15 | 0.20 |
| L3 S 4h | +0.04 | −0.04 | +0.10 | **2.41** |

Phase occupancy (share of daily symbol-bars): NA 47.4% · Accumulation 12.1% · Markdown 13.5% ·
Re-distribution 11.7% · Re-accumulation 9.7% · **Markup 4.4%** · Distribution 1.3%. Overlap with
the #014 state: Markup∩SMA200-UP / Markup = **0.86**, Markdown∩SMA200-DOWN / Markdown = **1.00**;
SMA200-UP bars that are Markup = 0.12. The classifier is a strict, late subset of the overlay.

| cell | N1 (any bar) | N2 (phase) | N3 (SMA200) | N2 − N3 |
|---|---|---|---|---|
| L1 L 4h | +0.03 | −0.01 | +0.06 | −0.07 |
| L1 S 4h | −0.03 | −0.09 | −0.07 | −0.03 |
| L2 L 4h | +0.07 | +0.03 | +0.22 | −0.20 |
| L3 L 4h | +0.07 | −0.02 | +0.17 | −0.19 |

A random entry in the book's LONG phases is worse than a random entry in SMA200-UP in every 4h
cell; the phase classifier has negative marginal value as an entry condition.

## 6. §E — BATTERY

- **Per year (lift vs N2, E1):** L1 S 4h 2022 −0.34 (46) · 2023 −0.35 (14) · 2024 +0.60 (34) · 2025
  +0.59 (32) · 2026 +0.93 (24) — the whole lift is post-2024, i.e. TEST only. L3 S 1d: 2025 +2.70
  (19 trades) carries the cell. L2 L 1d: 2020 +18.4 (1 trade). L3 L 4h: 2024 +1.82 (296 trades,
  H06-18@2024) vs ≤ +0.28 in every other year.
- **Halving bands:** no band is same-signed across the two cycles for any cell with n ≥ 15 in
  both (L1 S 4h: H24-36 −0.56 @2020 vs −0.81 @2024 — consistent, but negative).
- **Crash-strip (7g, vs stripped null):** L1 S 4h **−0.29** (raw +0.29); L2 L 1d −0.03 (raw +0.91);
  L2 S 1d −0.00; L2 S 4h −0.20; L3 S 1d **+0.32** (raw +0.84); L3 L 4h +0.09; L3 S 4h +0.11.
- **Majors (BTC/ETH/SOL/XRP), FULL:** L1 cells have 0-3 trades (B2 unscoreable); L2 L 4h n=13
  −1.08R; L3 L 4h n=93 +1.09R (lift −0.06 vs N2); **L3 S 1d n=7 −0.87R**; L3 S 4h n=83 −0.47R.
  Symbol-cluster bootstrap CI > 0 only for L3 S 1d ([+0.19, +1.65]).
- **Fees/funding:** funding is +2 … +219 bps/trade on longs (L2 L 1d +219, L3 L 1d +118) and
  ≈ 0 on shorts; taker 16.4 bps changes expR by ≤ 0.13R. No cell's verdict depends on costs
  (KILL 2 nowhere).
- **Entry bracket (7i):** `open_{t+1} == close_t` on Binance perps, so the limit-at-close leg equals
  next-open; the adverse next-close leg is −0.07R for L1 S 4h (vs +0.20), −0.19 for L2 S 1d
  (vs +0.09), +0.68 for L3 S 1d (vs +0.62).
- **Clustering (7l cousin):** share of trades sharing a date with ≥ 3 symbols: L1 0-25%, L2 17-44%,
  L3 19-65% (L3 L 4h 65%: the 2024 band is a handful of market-wide events).

## 7. FAITHFULNESS AUDIT — every place the port deviates from the book, and why

| # | book | port | why / effect |
|---|---|---|---|
| 1 | Sonic R periods (never stated) | EMA34 high/low Dragon, EMA89, EMA200; alt 21/55/144 | convention of the public Sonic R system; alt tested (§4) |
| 2 | VSA "robust measurement … recent enough … long enough" (4.2) | rolling median/MAD(50) of volume and spread, MAD floored at 10% median; deviations taken from each bar's own trailing median (needs 2×50 bars) | approximation of a true windowed MAD; warm-up 250 covers it |
| 3 | "the final candle at Dragon" (4.8) | first quiet candle while price sits in the Dragon zone (state, D1) | "final" is ex-post; the model fires on the first, not the last |
| 4 | Histogram on a volatility-adapted, absolute-anchored grid (2.7) | fixed log-price step 1%/0.5% | stable and non-repainting; loses the book's slow volatility adaptation |
| 5 | Node "relative to its neighboring area, core removed" (2.9) | mean of bins ±8 excluding ±1, node ≥ 1.5×, zones = runs of ≥1× bins | the book's exact rule is not in the text |
| 6 | Signed-volume stubs, rail (Absorption / Unaccepted / Single print / Revisited), saddle/creek, gaps (5.3-5.9) | **not built** | none is an entry condition in ch. 11; gaps do not exist on perps; Unaccepted-as-stop replaced by the K-bar extreme (PREREG §3) |
| 7 | Value Area = "the Value Area" (no %) on calendar cycles "suited to a daily chart" | 70% POC-anchored, calendar month (alt 14 days) | standard Market Profile; alt tested |
| 8 | Dashboard lines: displacement "after adjusting for volatility and pace", shape change, VA fullness, time-in-VA | displacement in band widths; shape change / fullness / time-in-VA **not built** | none gates the ch.11 entry; time-in-VA needs TPO data the tool infers from OHLCV in an unstated way |
| 9 | Running band impulse/retracement test (6.8) | running-cycle POC ≥ previous VAL | the only literal reading of "value does not fall with the pullback" |
| 10 | Stochastic "slow version" (7.2) | 14,3,3 (alt 21,5,5); floor rule ±10 points | numbers not stated |
| 11 | Stop "below the structural level just used as support" (11.2) | K-bar extreme − 0.35 ATR (K = 10 / 40), node edge not used | keeps book and null in identical R units (rare-setups precedent) |
| 12 | Invalidation: "breaks this level and continues through a lower level … money flow turning" (11.2) | close through EMA89 (L1 only) or daily money flow flips; the "lower level" is the stop itself | literal reading; the book has no target and none was added to E1 |
| 13 | Distribution "is a process … scale out by pieces of evidence" (12.3) | SHORT entries are single LPSY / UT-test triggers | the book's own ch.11 gives exactly these triggers; scale-out is position management, out of scope |
| 14 | Relative strength, news/macro, wave volume, cross-TF shape (12.1) | not encodable | declared |
| 15 | Phase "assigned with confidence only after the Structure is complete" (12.5) | completed cycles + closed bars only; NA 47% of the time | faithful; it is why Markup is 4.4% of bars |

Faithfulness-first check on the bad result (playbook §D): the primary setup the book calls the
entry (ch.11 / 8.2) was tested, not a proxy; volume/context parts (VSA classes, money flow, cycle
Value Areas, running POC, chapter-12 silences) were built; the exit is the book's; OOS split and
the SMA200 benchmark were applied; the two most likely under-specifications (Dragon dwell D1,
the "final" bar) were resolved in the book's favour. What cannot be excluded: the indicator's
unpublished thresholds (brightness grades, node prominence, cycle choice) differ from the readings
here — but the one-at-a-time alternatives (§4) move nothing in a consistent direction.

## 8. WHAT THE BOT SENDS

`hlbot/signals/prism.py::PrismModel` (`name = "prism"`, 4h and 1d closes, needs the 1d frame)
emits the chapter-11 entry — LONG in a daily Markup / SHORT in a daily Markdown when a quiet
(No-Supply / No-Demand) candle sits at the Dragon after a Harmony impulse, at an old node, with the
running POC holding and the daily stochastic floor intact; SL = 10-bar extreme ∓ 0.35 ATR (the
structure filters of `levels.py` then choose TP zones, since the book has none). `reason` =
`"PRISM ch.11 · Markup · Rhythm ✓ Intensity ✓(no-supply) Structure ✓(node) Migration ↑ Stoch ✓ | <exit plan>"`;
`status_tag` = the verdict string above, so every Telegram message says it is a KILLED / n-blocked
setup. Expected frequency: **≈ 0.1-0.5 signals per year per symbol on 4h, ≈ 0.01 on 1d** — over
20 symbols, roughly one message a month. It is not wired into `default_models()`.

---

## 9. CHO USER

**PRISM như sách viết có edge không?** Không đo được edge. Sách được dựng đủ 5 trục (Rhythm =
dải Sonic R, Intensity = VSA effort/result, Structure = histogram node, Migration = Value Area
theo tháng + dòng tiền theo phiên, Stochastic chậm), 6 pha gọi trên khung ngày, điểm vào chương 11
(nến yên lặng cuối nhịp hồi tại Dragon, sau nhịp đẩy có Harmony, tại node cũ, value giữ, stoch giữ
đáy), bộ lọc chương 12, và **không có target** (đúng sách: thoát khi thesis vô hiệu).
- Trên **khung ngày**, điểm vào chương 11 gần như **không bao giờ xảy ra**: 2 lệnh LONG và 4
  lệnh SHORT trên 73 coin trong 6,7 năm. Năm trục "cùng kể một câu chuyện" là chuyện hiếm tới mức
  không kiểm định được → PARKED (n-blocked).
- Trên **4h**: LONG (27 lệnh) **thua entry ngẫu nhiên cùng pha −0,50R** (TEST −0,67R, khoảng tin
  cậy dưới 0). SHORT (152 lệnh) +0,29R nhưng TRAIN −0,37 / TEST +0,67, và bỏ 20 lệnh tốt nhất
  thì còn **−0,29R** — lãi nằm ở đuôi, đổi tham số (chu kỳ 14 ngày, Harmony 0,5) là đảo dấu.
- Hai chương "tái tích luỹ" (L2) và "theo sự kiện" (L3): 7/8 ô KILL (một lệnh +18R năm 2020 gánh
  cả L2-long-1d; L3-long-4h chỉ sống nhờ đợt altcoin 2024 và **không hơn entry ngẫu nhiên trong
  trạng thái SMA200-UP**). Ô duy nhất còn lại là **L3 SHORT ngày** (LPSY / test upthrust trong
  Distribution, 109 lệnh): TEST +1,07R nhưng TRAIN +0,14R không kết luận được, 4 coin lớn âm
  (−0,87R, n=7), năm 2025 gánh → chỉ được theo dõi forward, không phải tín hiệu.

**Trục nào mang edge?** Trên 4h: **không trục nào** (thêm từng trục vào pha chỉ đổi ±0,08R).
Trên 1d-long: từng trục riêng lẻ cộng thêm +0,2…+0,4R so với vào ngẫu nhiên *trong pha Markup*,
nhưng chính **bộ phân loại pha Markup (Migration) lại kém hơn trạng thái SMA200-UP đơn giản
0,3–0,5R** — Markup của sách là tập con muộn của SMA200-UP (chỉ 4,4% số phiên, 86% nằm trong
SMA200-UP). Các trục xác nhận bù lại được một phần cái mà Migration làm mất; cộng lại bằng không.
Luận điểm "volume quyết định" của sách (Intensity, dòng tiền) không được dữ liệu ủng hộ: Intensity
đơn lẻ không hơn Structure hay Stochastic đơn lẻ.

**Bot sẽ gửi gì?** `PrismModel` trên 4h/1d phát đúng điểm vào chương 11 (LONG trong Markup ngày,
SHORT trong Markdown ngày), stop dưới/trên cực trị 10 nến ∓ 0,35 ATR, `reason` ghi pha + các trục
đồng thuận, `status_tag` ghi rõ verdict KILL/n-blocked. Tần suất ≈ 0,1–0,5 tín hiệu/năm/coin trên
4h, ≈ 0,01 trên ngày — với 20 coin là khoảng một tin mỗi tháng. Không nên giao dịch theo nó; nó
tồn tại để theo dõi và để phương pháp của sách có thể được kiểm lại từng dòng.
