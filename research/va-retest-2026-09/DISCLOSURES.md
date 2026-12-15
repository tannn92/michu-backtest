# DISCLOSURES — campaign `va-retest-2026-09`

Everything that differs from, or was decided after, the frozen `PREREG.md`
(sha256 `97b985717fc6f75ee27e4ae9f1557a81bcff259a5dc651b0124a827c2135ed36`). None of the items
below changed a signal, a level, an exit or a null; D1 and D2 are pre-freeze and declared in
PREREG §0; D3–D6 and D8 are post-freeze and touch only reporting.

| # | what | when | material? |
|---|---|---|---|
| **D1** | Two readings the author leaves implicit were fixed on BTC 1d 2026-08-10 → 09-18 (outside the battery window) by a signal-only pass: prior-range profile **365** bars (the task text said 180; 180 has no volume above 82.5k on BTC, so the author's 87k node is unreachable), stop anchor **5-day** extreme (the task text said "node"; a 10-day window let the impulse bars set the stop 8k below the tested node). Declared in PREREG §0 before the freeze; both alternatives (180 bars, 0.75 ATR stop) run as nested sensitivities. | pre-freeze | yes — the target level and R unit depend on them; the verdict does not (both alternatives are in §F of FINDINGS) |
| **D2** | The impulse gate uses "close above the WHOLE ribbon" instead of the task text's "ribbon fully ordered": the author's own BTC trade came out of a downtrend (EMA89 < EMA200 on 21/08/2026), so the ordered-ribbon reading would have excluded the very trade being mechanised. Declared in PREREG §2. | pre-freeze | yes — changes which impulses qualify |
| **D3** | `verdict()` in `harness.py` had two reporting bugs found on the first full run: (i) the TRAIN/TEST/FULL rows were unpacked in the wrong order (labels swapped: "n_full" printed the TRAIN count), (ii) the frozen mapping had no explicit precedence for the dead band (B6) — a cell with lift +0.001 vs N2 and E2 lift +0.02 was labelled "KILL 4-exit" by the `E2 < 0.15` branch. Fixed: correct unpacking; a cell inside the 0.1R dead band vs BOTH nulls with CIs covering 0 is labelled "KILL 1 (zero-info)" before the exit test is consulted. `results.csv` numbers are identical across the three runs (`scratch/results_run2.csv` kept); only labels changed. | post-freeze | no (labels only) |
| **D4** | Faithfulness printout bug: on the 4h look the impulse start/confirm dates were indexed into the 4h timestamp array with DAILY indices (printed 2021 dates). Fixed to use the daily array. Signal bars and levels were unaffected. | post-freeze | no |
| **D5** | The B3 price control's count match is loose: the smallest EMA-pullback book (EMA50, first pullback in ≥ 20 days, SMA200 state) has **2.4×** the setup's trade count (LONG 1179 vs 498; SHORT 2068 vs 732). The ratio is reported as is; the control's lift vs N2 (−0.05 LONG / +0.05 SHORT) is read qualitatively. A tighter match (longer gap or higher EMA) was not run post hoc. | post-freeze | minor — B3 is not the deciding criterion for any cell |
| **D6** | The frozen bar counts n_trials = 6 independent / 62 nested; the actual nested count is 6 cells × 5 exits + 8 parameter cells + 12 bracket rows + 6 control rows = 56 primary-family trials plus 6 SYM sub-pools; the DSR is printed at 6 and 62 as frozen (62 ≥ actual; conservative). | post-freeze | no |
| **D7** | The SHORT `imp_pct` sign note in `hlbot/signals/va_retest.py`: the first draft applied a transform to the mirrored ratio; corrected before any run (the ratio `c[e]/c[s] − 1` is sign-invariant under negation). Cosmetic (reason text only). | pre-run | no |
| **D8** | Third reporting fix, same class as D3: the frozen mapping's "PARKED (positive both halves, bar not met)" branch fired for L1 SHORT on TEST +0.004 [−0.07, +0.08]; rule B6 says a half inside the 0.1R dead band with CI covering 0 is INCONCLUSIVE, not a sign, so the branch now requires both halves to be outside the dead band. L1 SHORT → "KILL 1 (lift not reproduced in both halves)", consistent with L2 SHORT. Numbers unchanged; `out_run.txt` is the final (third) run, earlier logs in `scratch/out_run_{1,2,3}.txt`. | post-freeze | no (labels only) |

Not deviations, but stated so nobody has to guess: the weekly close is the last DAILY bar of the
ISO week (Sunday UTC) read from the daily series — no 1w klines were fetched; the 4h look's daily
context is as-of the last CLOSED daily bar, so on 4h the value-area edge lags one day relative
to the 1d look; funding is booked from Binance rates through 2026-08-31 and is identical for
setup and null; the universe is survivorship-biased (73 perps alive in 09/2026) and hits setup
and null alike.
