# DISCLOSURES — campaign `pnf-2026-09`

Every deviation from the frozen `PREREG.md` (sha256 `42865e661cf17f18dfccfb640a0ea0466072aad537cf917a1ab4a349063a30f0`),
with its direction of bias. Nothing here was written after seeing a P&L number unless the entry
says so explicitly.

---

## D1 — L5 anchor: the under-specified "no opposite column yet" branch
**PREREG §5-L5** says the new anchor on a BEAR→BULL flip is "the O column with the lowest bottom
since the last state change". It does not say what happens when **no O column exists yet** (a
chart that has only ever risen since the last flip). Found by a unit test, **before any campaign
number**. Completion adopted: fall back to the column at `line_since` itself
(`hlbot/signals/pnf.py`, the two `default=cols[line_since]` clauses).
**Bias: negligible** — it can only bind on the very first line of a chart, before any reversal,
and the frozen `min_cols = 6` rule already blocks every look until 6 columns exist.

## D2 — L6: the literal frozen horizontal-count rule can never fire
**PREREG §5-L6** froze: "walk left from column `j−1` while the column's `[bottom, top]` interval
contains `P`", with `P` = the level the breakout column broke. This is **geometrically
impossible** in P&F: a reversal column always starts *one box inside* the previous extreme, so no
column can contain the level that the next same-direction column breaks. Measured, not asserted:
across the whole grid the literal rule produced a count for **0 of 153,577** L1 signals
(`verdict.json → horizontal_count.hc_prereg_literal = 0`).
Fix: the classic **widest-row** count was implemented as `horizontal_count()` (base = the longest
contiguous run of columns ending at `j−1` that touches a common box row; objective =
`base ± w × reversal × box`; `w ≥ 3` required). It produced a count for **75,417 of 153,577**
(49%) L1 signals. The literal rule is kept as `horizontal_count_prereg()` and its (zero) firing
count is reported. Discovered at unit-test time, **before any campaign number**.
**Bias: the deviation can only HELP L6** — the frozen rule would have made L6 untestable, the
replacement gives it a real chance. L6 failed anyway (worst exit of the three tested).

## D3 — L5 `geom` line variant is POST-HOC
`build_pnf(..., line_scale="geom")` was added **after** seeing that the frozen arithmetic 45° line
sits ~99% long on a 6-year crypto chart. Reason: on an arithmetic scale a line anchored at a 2020
low with a 2020-sized box is meaningless once price has gone 10×; practitioners use a log scale for
such charts. `arith` remains the default and the **only** geometry that enters the frozen pass bar;
`geom` is reported beside it as a disclosed post-hoc repair attempt. **It also fails** (§H of
FINDINGS), so the disclosure does not rescue anything — but it must be read as post-hoc.

## D4 — Donchian trade-count matching fails for the rare looks (L2, L3, and 3 box cells)
The frozen control (§7.1-C2) picks `N` from `{10…300}` to minimise `|n_donchian − n_pnf|`. For the
rare looks the P&F count is far below what the sparsest available Donchian (`N=300`) produces:

| cell | n P&F | n Donchian (best match) | matched? |
|---|---|---|---|
| 1h L1 atr0.5 / atr1.0 | 1368 / 584 | 1333 / 572 | **yes** |
| 4h L1 atr0.5 / atr1.0 | 339 / 141 | 346 / 134 | **yes** |
| 1h L4 atr0.5 / atr1.0 | 1164 / 373 | 1148 / 406 | **yes** |
| 4h L4 atr0.5 / atr1.0 | 296 / 94 | 291 / 100 | **yes** |
| 1h L2 (all) · 1h L3 (all) · 4h L2/L3 (all) · 1h L1 atr2.0 · 4h L1 atr2.0 · 4h L4 atr2.0 | 2–270 | 48–396 | **no (2–70× gap)** |

Per rule 7k the redundancy ratio is only meaningful on a matched control, so the ratio for the
unmatched cells is reported but **must not be read as a pass** in either direction. The primary
look (L1) and its nested subset (L4) are matched at every box that has ≥30 trades, which is where
the verdict is decided. Additionally an **unmatched, fairer** benchmark was run (FINDINGS §B2):
the full Donchian `N`-sweep, letting Donchian use its own best parameter.

## D5 — `results.csv` does not use `alpha_lib.RESULTS_COLUMNS`
ARCHITECTURE §F fixes that schema for **cross-sectional alpha families** (`direction`, `hold`,
`corr_mom`, `beta_mkt`, `resid_sharpe` are XS-panel concepts). This campaign is a **trade book**,
not an XS alpha, so `results.csv` carries the trade-book equivalents (`n`, win%, gross/net PF,
gross/net bps per trade, net %/yr, maxDD, null lift, redundancy, per-bar pass flags). The
underlying per-cell rows remain in `scratch/grid_pooled.csv` and `scratch/cells_raw.csv`.

## D6 — printed-cell count is 3× the PREREG number
`PREREG §7.3` counted **320** all-cells for Claim A. That figure counted *entry* cells
(4 looks × 2 TF × 5 box × 2 rev × 2 sources). Each is actually run under **3 exit variants**
(opposing / SL-TP / L6 objective), so **960** cells are printed (480 per half). The
**independent-trial** count is unchanged at **18** (L4 is nested in L1 — measured at
**100.0%** containment, FINDINGS §C — and the exit variants share the same entries).

## D7 — funding proxy, as declared, with its measured coverage
Per PREREG §6. Actual coverage in the run: HL 8h funding from 2023-05 (BTC/ETH/SOL) and 2023-06
(XRP); before that, BTC/ETH use Binance funding × 2.0 (store covers 2019-09/2019-11 →); SOL/XRP
have **no** pre-2023 Binance funding in `data_store`, so their pre-HL era uses the coin's own HL
median 8h rate as a constant. **Bias as declared: the proxy under-states 2021's extreme positive
funding → it flatters LONGS and penalises SHORTS in the TRAIN half.** Since the campaign's finding
is that the whole edge sits in the LONG leg and TRAIN is not a pass criterion, this bias works
*against* the KILL and the KILL stands anyway.

## D8 — data actually used
Binance USDⓈ-M perp klines fetched fresh into `scratch/klines/` (not `data_store/`, which was read
only for funding). Rows: BTC/ETH 1h 58,440 · 4h 14,610 · 1d 2,435 (2020-01-01 → 2026-08-31);
SOL from its listing 2020-09-14 (1h 52,265); XRP from 2020-01-06 (1h 58,312). No gaps had to be
patched; no forward-fill anywhere.

## D9 — the 96-bar time stop, not the "classic P&F exit", is what usually closes a trade
Not a deviation (the time stop is frozen in §6) but it must be read with every number: with the
opposing-signal exit the mean hold is **85–96 bars of a 96-bar cap** — i.e. the classic P&F exit
is so slow that the frozen time stop is the binding exit in the large majority of trades. Whatever
these books measure, it is closer to "P&F breakout, then hold 96 bars" than to "P&F breakout until
the opposite P&F signal".

## D10 — a stronger null than the frozen one was added (post-hoc, and it makes the result worse)
The frozen C1 null keeps the book's long/short **proportion**, which lets a book whose edge is
entirely one-sided be compared against a null whose two legs cancel. A **per-leg** null
(same side, same hold distribution, 400 draws) was added post-hoc (FINDINGS §E, forensics §10).
It is a *stricter* control and it is reported because it weakens, not strengthens, the campaign's
best cells. No frozen number was changed.

## D11 — L6: an objective on the wrong side of the fill is not a target (found after a first pass)
`PREREG §5-L6` defines "no count" **only** for `w < 3`. It says nothing about a count that lands
on the **wrong side of the entry price** — a bearish objective *above* the fill, or a bullish one
*below* it. That is a real property of the classic count whenever the congestion is tall relative
to `w × reversal × box`, and it is common: **28.5–37.1%** of all L1 counts (1h/4h × atr0.5/atr1.0;
n = 224–3423 per cell). In the **first** pass those became instant exits on the entry bar, which
made L6 look catastrophic (TEST gross PF 0.45–0.80).
Guard added: such a count is treated as "no objective" and the trade falls back to the frozen
2R target. **Both sets of numbers are reported; FINDINGS quotes the guarded ones.**
**Bias: the fix can only HELP L6**, and it did — the corrected L6 is *indistinguishable from a
plain 2R target* rather than catastrophic. The L6 verdict changed its *grounds* (from "worst exit"
to "adds nothing over a plain 2R target, and every target-based exit throws away most of the edge")
but not its outcome. Nothing in the frozen §7.2 pass bar uses the objective exit, so `results.csv`
is **bit-identical** before and after this fix — verified.
