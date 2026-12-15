# PREREG — campaign `va-retest-2026-09` (the PRISM author's actual trade, mechanised)

**Tier-1 / STAGE-1.** Frozen 2026-09-19 **before any signal→return number was computed**. Freeze =
`shasum -a 256 PREREG.md` in `PREREG.sha256`. Later method changes go to `DISCLOSURES.md`.
Nothing here is validated, deployable or a recommendation.

---

## 0. THE QUESTION

`prism-2026-09` mechanised the PRISM *book*: the chapter-11 entry never fires on the daily chart
(2 LONG / 4 SHORT in 73 symbols × 6.7 y) and is KILL type 1 on 4h. The *author* (@prismtape),
however, trades — 8 posts 08–09/2026 (`scratchpad/prism_tweets/tweets.json` + charts, summarised
in `research/prism-2026-09/author_calls.json`): on **1d / 3d / 1w**, after the BTC impulse
64k → 82k (19–21/08/2026, Sonic R ribbon left far behind, three Harmony bars), price built a new
value area 76–81k; his call (04/09 02:12 UTC) "**Market rejected trades below 76k**" = the retest of
the value-area low held (bars close back above the node) → LONG ≈ 77.5k; **invalidation = weekly
close below 76k**; target "**closing my long at 87k. Pre POC, pre neg delta**" = the POC /
high-volume node of the larger-range profile above, exited before the POC or when cumulative delta
turns negative. He also reads "double outside bars below a swing high" and "thin liquidity below"
as continuation (no distribution). Our book port fired nothing in that window.

> **H1.** "Impulse → value-area retest → acceptance → POC target": after a with-trend impulse, the
> first retest of the developing value area's near edge that closes back inside (rejection of
> prices beyond value; quiet / no-supply bar or a with-trend Harmony bar) beats a matched random
> entry under the SAME exits by ≥ +0.25R (95% CI > 0) in both halves, net, against BOTH an
> unconditional null and an SMA200-state null; the lift is not reproduced by a plain
> "first N-day pullback in an uptrend" rule; and the payoff is not merely the exit's.
> **Mechanism (AMT):** auction acceptance — value migrates up after an impulse; participants who
> paid up defend the new value low; the old high-volume node above is where the next two-sided
> trade waits.

**Why it may be nothing (prior LOW, stated first):** (a) it is a with-trend pullback entry in a
different dressing — `rare-setups` S1 (first SMA200 pullback) was −0.17R vs null, `prism` L1 4h
−0.50R, `mechanical-PA` ×11 zero-info; the matched null and the SMA200-UP null will say; (b) POC
targets are far and rare → payoff is the exit's (rare-setups lesson), so exits are swapped on the
same entries; (c) 2020–21 and 2024 alt-pumps may carry it (per-year + halving bands); (d) the
short mirror has been negative in 7 prior campaigns.

### GRAVEYARD-CHECK
`rare-setups` S1 KILL 1 (payoff is the exit's, not the entry's) · S4 PARKED (edge absent on
majors) · `prism` L1 4h KILL 1 / 1d n-blocked; Migration phase = late subset of SMA200-UP ·
`pnf` KILL 4 (Donchian reproduces 104%) · `mechanical-PA` ×11 KILL 1 · `wyckoff-swing` S2-SOS
PARKED (≈ trend overlay). This campaign differs by (i) the entry being an *acceptance at a
volume-defined level* (value-area edge from a volume-at-price profile) rather than a moving
average, (ii) a *weekly-close* invalidation, (iii) a *volume-node* target, (iv) faithfulness to
a documented live trade rather than to a book.

### What was looked at BEFORE this freeze (declared; no return was computed)
Rule 7l-style signal-only pass: (1) the detector's fire/no-fire and levels on **BTC 1d
2026-08-10 → 2026-09-18** (outside the battery window, which ends 2026-08-31) — used to fix two
readings the author leaves implicit: the "prior larger range" for the target is **365** daily bars
(180 gives no node above 82.5k on BTC — the 87k node is Nov-2025–Feb-2026 trading), and the stop
anchor is the **5-day** extreme (the retest low itself; a 10-day window let the impulse bars set
the stop at 68.9k, 8k below the tested 76.9k node); (2) signal COUNTS per symbol on the 73-perp
cache (no prices after the signal were touched): L1 LONG 1.29 / L1 SHORT 1.88 signals per
symbol-year (≈ 507 / 736 signals over 392 symbol-years), BTC 12/12, ETH 15/13, SOL 5/10,
XRP 15/5; L3 ≈ 1.4× L1; 100% of BTC L1 LONG signals sit in SMA200-UP (majors 80–100%).
Everything else below was written without looking at any outcome.

## 1. DATA

- Binance USDⓈ-M perpetual klines (`hlbot/data/binance_loader.py`, `https://fapi.binance.com`),
  cached parquet `research/rare-setups-2026-09/scratch/klines` (symlinked to `scratch/klines`):
  **73 symbols** = every USDT perp onboarded ≤ 2021-06-01 and still trading (survivorship-biased;
  hits setup and null identically; levels not quotable, lifts are). Gate universe = **BTC, ETH,
  SOL, XRP**. Timeframes **1d** (primary) and **4h** (L2 retest bar). Weekly closes are read from
  the daily series (last bar of the ISO week, UTC = Binance weekly candle close); no 1w file.
- Window 2020-01-01 → 2026-08-31 UTC (klines from 2019-12-01 for warm-up). TRAIN 2020-01-01 →
  2023-12-31, TEST 2024-01-01 → 2026-08-31, by trade **entry** timestamp. TEST run once.
- Faithfulness data: BTC/ETH/SOL/XRP 1d + 4h refetched through 2026-09-18 (`scratch/klines_ext`)
  — used ONLY for the BTC Aug–Sep 2026 check and the open-trade status, never in the battery.
- Funding (rule 7d): Binance 8h funding per symbol (`rare-setups-2026-09/scratch/funding`),
  booked over the hold (long pays positive, short receives) — identical for setup and null. HL
  would be ~2× (stress, not run).
- Costs: taker **5 bps/side** primary (majors ≤ $10k clip); maker **1.5 bps/side** variant (fill
  assumed — an upper bracket, rule 7i); also 0 / 10 / 16.4 bps.

## 2. THE DETECTOR (frozen; formulas = `hlbot/signals/va_retest.py`, which the campaign imports)

All series causal (bar t uses bars ≤ t). `ATR` = Wilder ATR(14) daily. Ribbon: `d_hi = EMA34(high)`,
`d_lo = EMA34(low)`, `e_m = EMA89(close)`, `e_l = EMA200(close)`. VSA (prism.py, robust z over 50
bars, MAD floored at 0.1·median): Harmony `vz ≥ 1 ∧ sz ≥ 1` (bullish if close in the upper half);
Absorption `vz ≥ 2 ∧ sz ≤ 0.5`; **quiet** (no-supply / no-demand) `vz ≤ 0 ∧ sz ≤ 0 ∧ ¬Harmony ∧
¬Absorption`. Volume-at-price = prism.py `price_matrix` (body uniform, wicks tapering; log bins
**1.0%** daily). Value area = prism.py `value_area` (POC-anchored greedy expansion to **70%**).

**Impulse episode (LONG; SHORT = mirror on negated prices).** Bar e confirms an impulse when
`close[e] − min(close[e−10..e−1]) ≥ 2·k·ATR[s]`, s = the argmin bar (ATR at the START so the
impulse does not inflate its own yardstick), **k = 1.5** primary (sensitivity **1.0, 2.0**);
`close[e] > max(d_hi, e_m, e_l)[e]` (price above the WHOLE ribbon — the author's BTC trade came out
of a downtrend, so "ribbon fully ordered" is NOT required; declared); ≥ 1 bullish Harmony bar in
[s, e]. Episodes do not nest. Leg end L = first bar after e with `close ≤ close[−1]`; the
**developing profile** = bars [L, t−1] (≥ **5** bars, book 12.2 "thin sample" silence); its VA gives
`VA_low` (lower edge of the lowest VA bin) — the tested node. The episode ends on a full retrace
(`close[t] < close[s]`), a **weekly close < VA_low**, or **60** bars after e.

**Retest + acceptance at bar t (signal at the close):** `low[t] ∈ [VA_low − 0.5·ATR, VA_low +
0.25·ATR]` ∧ `close[t] > VA_low` ∧ (L1) bar t is **quiet or a bullish Harmony bar**. **One signal
per episode** = the FIRST bar satisfying all three; a bar in the band that closes ≤ `VA_low` is a
failed retest: no signal, episode continues (a later accepted retest may fire). Entry = **open of
the next bar**. Mirror: `high[t]` in `[VA_high − 0.25·ATR, VA_high + 0.5·ATR]`, `close < VA_high`,
quiet or bearish Harmony.

**Levels (identical formula for setup and null — rare-setups precedent):** anchor `node =
min(low[t−4..t])` (5-day low incl. t = the retest low); **hard stop = node − 1.5·ATR_1d[t]**
(sensitivity 0.75), `R = entry − stop`; **weekly invalidation**: at the last daily bar of an ISO
week, `close < node` → exit at the next open; **TP1** = the POC of the **prior-range profile** (the
**365** daily bars ending **20** bars before t; sensitivity 180) if it lies ≥ entry + 1·ATR, else
the highest-volume bin of that profile above entry + 1·ATR, else none; **TP2** = exit at the close
of the first bar after entry where the 20-bar cumulative delta proxy `Σ vol·(2·pos − 1)` (`pos` =
close position in the bar's range) is `< 0`, armed only after the running high has printed
≥ entry + 1R ("pre negative delta" is a profit-taking read, not a stop); **time stop 60 bars**.

**Looks.** **L1** = the above on 1d (primary) · **L2** = same 1d episode / VA / levels, but the
retest bar is a **4h** bar (4h low in the band, 4h close back inside, 4h VSA class; entry next 4h
open; exits on 4h bars; daily context as-of the last CLOSED daily bar; 5-day = 30 bars, 60-day
cap = 360 bars) · **L3** = L1 without the VSA condition (ablation: does "quiet or Harmony" carry
anything?) · **L4** = the SMA200-UP random-entry null (the S1 lesson; = N2 below). Each look has a
LONG and a SHORT (mirror) leg. Parameter alternatives (L1 only, one at a time, nested): k = 1.0,
k = 2.0, stop 0.75·ATR, prior range 180.

## 3. EXITS (identical for setup and null; used for the payoff decomposition)

| exit | rule |
|---|---|
| **E1 author (primary)** | hard stop · weekly invalidation · TP1 POC/node · TP2 delta<0 after +1R · 60-bar cap |
| E2 no target | hard stop · weekly invalidation · cap (is the payoff the target's?) |
| E3 TP1 only | hard stop · weekly invalidation · TP1 · cap (is TP2 worth anything?) |
| E4 trail | hard stop, then 3×ATR trail from the running extreme once +1R printed · cap (rare-setups exit) |
| E5 fixed 2R | hard stop · TP = entry + 2R · cap |

Fill conventions: stop → open if gapped through else stop price; TP → open if gapped else TP;
stop checked before TP within a bar; weekly invalidation → next bar's open; TP2 / cap → close;
entry-bar stops live. Entry bracket (7i): next-open (primary), signal-bar close (limit, optimistic),
next-bar close (adverse) — E1 only.

## 4. THE NULLS (200 draws, per symbol, count-matched to the setup per period, rule 7k)

- **N1 unconditional**: random warm bars (≥ 1 forward bar), same levels / exits / costs.
- **N2 SMA200-state matched (primary; = L4)**: random bars with `close_1d > SMA200_1d` (long) /
  `<` (short). Beating N2 = the impulse-VA-retest adds information beyond the #014 state.
Holding time endogenous for both; mean hold printed side by side. Rule 7g: crash-strip = drop
the top-20 R from the setup AND from every null draw; read the stripped lift. Rule 7h: every R
with bps/trade and R/yr/symbol. Rule 7l: the trigger depends on the candle (in-cell sd non-zero
by construction); the share of setup trades whose entry date is shared by ≥ 3 symbols is printed.

## 5. THE BAR (frozen — E1, next-open, NET 5 bps + funding)

| # | criterion | threshold |
|---|---|---|
| B1 | lift vs N1 **and** vs N2 | ≥ +0.25R with 95% bootstrap CI > 0, in BOTH TRAIN and TEST, for both nulls |
| B2 | cross-symbol | ≥ 3 of 4 majors with lift vs N2 > 0 and n ≥ 15 each (FULL); if unscoreable (n < 15 on ≥ 2 majors — SOL has 5 L1 LONG signals), the symbol-cluster bootstrap (500) of the ALL-pool lift must have CI > 0 |
| B3 | G2g price baseline | a count-matched "first N-day pullback in an uptrend" rule — in SMA200-UP, the first bar in ≥ 20 days with `low ≤ EMA_n ≤ close`, n ∈ {10, 20, 34, 50}, n chosen by FULL count match — reproduces < 70% of the lift vs N2 (only meaningful if the setup lift > 0; else "not scoreable") |
| B4 | DSR | > 0.95 on the TEST per-trade R series; n_trials = **6** independent signal cells (3 looks × 2 sides) and = **62** nested (6 × 5 exits + 8 parameter alternatives × 4 … counted exactly in `verdict.json`), both printed (7j) |
| B5 | gross | lift vs N2 > 0 at zero fee / zero funding |
| B6 | dead band (7e) | a half with `|lift| < 0.1R` and CI covering 0 is INCONCLUSIVE, not a sign |
| B7 | payoff decomposition | under E2 (no target) the lift vs N2 must still be ≥ +0.15R — else the edge is the exit's (kill-type 4-exit, reported as such) |

TEST `n < 15` → PARKED (n-blocked), never KILL.
**Verdict mapping**: all pass → PROMISING · B5 fails → KILL 1 · B5 passes, B1 fails on NET only
→ KILL 2 · B3 fails or (lift vs N2 ≤ 0 while vs N1 > 0) or B7 fails → KILL 4 · sign flip between
halves with both |lift| > 0.3R → KILL 1 unless a clean halving-band story → PHASE-LOCAL
(FORWARD-ONLY) · lift positive in both halves but B1 threshold/CI not met → PARKED (with the
trigger that would revive it) · TEST trades/yr < ⅓ TRAIN → KILL 5 · n-blocked → PARKED.
The shipped model's `status_tag` = the L1 LONG verdict string.

## 6. BATTERY (every primary cell, E1)

Per-year + halving bands (`alpha_lib` bands) for setup and N2 · crash-strip vs stripped null ·
fees 0 / 1.5 / 5 / 10 / 16.4 and funding on/off · entry bracket · exit decomposition E1–E5 setup
vs N1/N2 (same entries) · L3 vs L1 (VSA ablation) · L2 (4h bar) · parameter alternatives · G2g
pullback control · N2 − N1 gap and the share of setup signals inside the SMA200 state (overlay
redundancy) · majors sub-book and per-major lift · clustering share · **faithfulness: the exact
BTC 1d bars the detector fires on in 2026-08/09 (L1, L3, L2), the levels it prints (VA_low, node,
stop, TP1) against the author's 76k / 87k / weekly-close-below-76k, and the E1 trade path on the
data through 2026-09-18** (author entry_ref 77.5k, hard_stop_ref 74.9k, target 87k, status OPEN).

## 7. MULTIPLICITY

Independent signal cells 6 (L1/L2/L3 × LONG/SHORT); primary printed cells 30 (× 5 exits); nested
extras: 8 parameter-alternative cells (4 alts × 2 sides, L1, E1), 12 entry-bracket cells, 12 G2g
cells. Expected chance passes of a 5%-shaped bar: ~0.3 over 6, ~3 over 62. One passing cell is the
null result.

## 8. EXPECTED FAILURE MODES (before the first number)

F1 L1 ≈ N2 (|lift| < 0.1R): the acceptance bar is the same with-trend pullback the lab has
measured before. **Most likely.** F2 lift vs N1 > 0 but vs N2 ≈ 0 → the impulse gate is the
SMA200 state in AMT clothes (KILL 4). F3 the EMA pullback control reproduces ≥ 70% (KILL 4).
F4 E1 lift > 0 but E2 lift ≈ 0 → the POC target / delta exit is what pays, for random entries too
(KILL 4-exit). F5 short legs negative (8th confirmation). F6 TRAIN/TEST sign flip (2020–21 / 2024
alt pumps). F7 majors ≈ 0 while small alts carry it (S4 pattern). F8 L3 ≈ L1 → VSA adds nothing.
F9 the faithfulness check fires but on 28–29/08 (the first retest of the 76.9k edge) rather than
on the author's 01–03/09 bars — the author's "first retest" is a discretionary read of which dip
counts; declared, reported as is. F10 (interesting) L1 clears B1/B3/B5/B7 with L3 far below →
PROMISING ceiling; G3/G4/G5 out of scope.

## 9. DELIVERABLES

`PREREG.md` + `.sha256`, `va_retest.py` (campaign wrapper importing `hlbot/signals/va_retest.py`),
`harness.py`, `out_run.txt`, `results.csv`, `verdict.json`, `DISCLOSURES.md`, `FINDINGS.md`
(setup vs both nulls · exit decomposition · BTC Aug–Sep 2026 faithfulness · "Cho user"),
`hlbot/signals/va_retest.py` (`VARetestModel`, `reason` = "impulse +x% · retest VA_low y ·
acceptance (class) · POC z · invalidation weekly < node", `status_tag` = verdict),
`tests/test_va_retest.py`. Ruff clean. No commits.
