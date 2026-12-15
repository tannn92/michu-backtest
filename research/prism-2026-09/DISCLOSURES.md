# DISCLOSURES — `prism-2026-09`

Every departure from the frozen `PREREG.md`
(`83738bc9d58ad7a5ab9ea918697c4531a39d0c520e3b97feeeb5bdd2a26de48d`) and every judgement call a
reader needs to discount a number. Entries D1-D4 were written **before any signal→return number**
(only rarity counts, `scratch/out_count.txt`, had been seen). Later entries say so explicitly.

---

**D1 — "at the Dragon" is a STATE, not the single touch bar (material, pro-faithfulness).**
PREREG §2 L1 condition 4 froze `bars_since_touch = 0` (the entry bar is the bar whose low first
reaches the Dragon). The book says the opposite: "It lets the trader view Price touching the zone
as a state, not an exact point" (3.1) and reads "the final candle at Dragon" (4.8) — a candle that
may come several bars after the first touch while price sits in the zone. The first-touch bar is,
by construction, the wide bar that travelled down to the zone, so the literal reading made the
"quiet candle at the Dragon" nearly impossible (BTC 1d Markup: 32 touch bars, 1 quiet). The swing
machine therefore has a third state: after the touch, every bar until price leaves the Dragon
again (`close > dragon_hi`) counts as "at the Dragon"; the retracement extreme keeps updating;
entry still requires `low ≤ dragon_hi ∧ close ≥ dragon_lo` on the entry bar. **Direction of
bias: raises n (BTC 1d Markup: 98 at-Dragon bars, 10 quiet); no return number was seen.**
Nulls/exits/bar unchanged.

**D2 — extra diagnostic cells added after the rarity count (nested; not pass candidates).**
The frozen L1 fires **4 (long) / 6 (short) times on 1d and 46 / 234 on 4h across 73 symbols in
6.7 years** (`scratch/out_count.txt`): the five axes almost never "tell one story" at the same
bar. To answer H2 (which axis carries any edge) with some power, three families of cells were
added **before any return number**, all nested under L1 and counted in the 7j budget:
(i) **add-one-in** cells `onlyR / onlyI / onlyS / onlyStoch` — the phase (Migration) kept, exactly
one other axis' conditions added; (ii) three **relaxation** parameter alternatives — `faint`
(`quiet_z = +0.5`: "not bright" instead of "below median"), `harmony05` (`harmony_z = 0.5`),
`stretch05` (`imp_min_stretch = 0.5`); (iii) filters-OFF run for all three looks, not only L1.
The bar is still judged on the frozen L1 (and L2/L3) cells; these are diagnostics. n_trials is
re-declared accordingly in `verdict.json` (both counts printed).

**D3 — per-bar profile Value Area uses the central-70%-of-volume quantiles.** The per-bar 120-bar
profile's VAH/VAL (used only as the E2 fallback target when no node lies above/below) is the
15%/85% cumulative-volume edge, not the POC-anchored greedy expansion; the calendar-cycle bands
that drive Migration DO use the POC-anchored expansion exactly as PREREG §2 states. Bias: none on
E1 (the primary exit); negligible on E2.

**D4 — Stochastic floors on the 4h looks are the DAILY floors as-of the last closed daily bar**
(book 7.2: read Stochastic on the phase timeframe), while the Dragon-touch, node and quiet-candle
conditions are 4h-native. This is what PREREG §1 says; it is restated here because it means a 4h
entry can be gated by a daily retracement floor that belongs to a different (daily) swing.

**D5 — one-cell smoke peek before the run (material for honesty, not for numbers).** The
harness was smoke-tested on ONE symbol (BTC) for ONE cell (L3 4h LONG) before the full run; those
numbers were seen (n=60, they are not the campaign's). Two defects were fixed as a result, both
before any full-universe number: (i) the E1 "book" invalidation applied the L1 trend-ladder rung
(`close < EMA89`) to L2/L3 as well, which exits an Accumulation-phase entry (price below EMA200 by
definition) on its first bar — the book's L2/L3 invalidation is money-flow / structure based, so
E1 now uses the EMA89 rung for L1 only and the money-flow flip for every look; (ii) the EMA-pullback
control grid (10/20/34/50) could not count-match a rare book (304 vs 60 trades) and was extended to
(…, 100, 200). Also observed there: on Binance perps `open_{t+1} == close_t`, so the 7i bracket's
"signal-close limit" leg is numerically identical to next-open; the bracket therefore has only the
adverse (next-close) leg.

**D6 — the run was executed twice; run 1's results were NEVER read.** After run 1 completed, the
causality unit test (`tests/test_prism.py`) found that the node background (`_background`) divided
by the number of bins that exist in the matrix, so a bin near the series' all-time high/low had a
different background depending on how far the price matrix extended — i.e. a *future* extreme could
change a *past* node. Fixed to a constant divisor (out-of-range bins are zero-volume bins), both in
the campaign engine and the shipped module, and the whole harness was re-run. Run 1's `results.csv`
/ `out_run.txt` were moved to `scratch/*_run1_unread.*` without being opened; no number from run 1
appears anywhere in this campaign.

**D7 — two gaps in the frozen verdict mapping, resolved after seeing results (adjudication, not a
number change).** (i) PREREG §5 had no branch for "B5 passes, B1 fails" other than *costs* (KILL 2);
the observed failures are not cost failures. Added, mechanically: crash-strip lift ≤ 0 while the
raw lift > 0 → **KILL 3 (tail)**; TRAIN in the 7e dead band (|lift| < 0.25R, CI covers 0) with TEST
≥ +0.25R and CI > 0 and G2g < 0.7 → **FORWARD-ONLY (TEST-only)**; otherwise **KILL 1 (below bar /
CI covers 0)**. (ii) The DSR trial set is restricted to E1 cells with TEST n ≥ 15: the 1-4-trade
cells post per-trade Sharpes of ±1, which inflate the cross-trial variance and drive every DSR to
0.000 regardless of the candidate (rule 7j's warning in the other direction). Both counts of
n_trials are still printed. Neither change turns any cell into a pass.
