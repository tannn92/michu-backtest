# DISCLOSURES — `vn-quality-value-overlay-2026-09`

Protocol log, written incrementally so PM can resume if the agent dies mid-run.

## CHECKPOINT 1 — FREEZE (2026-09-04)

- `PREREG.md` frozen, sha256 **871bb852f0ec65fc92a761862e48d6df43fa87edf19181524bec99c92162b2da**
  (recorded in `PREREG.sha256`).
- Pre-freeze activity = reading prior campaigns + data QC only, enumerated in PREREG §14.
  **The quarantined E7 composite number from `vn-flow-fundamental-2026-09` was known to me
  before the freeze**; PREREG §0b states how it is handled (L1 = reproduction check, not
  evidence; verdict may not rest on L1; DSR budget carries the parent lineage at n=21).
- Panel built into scratch
  `<tmp>`
  via `research/vn-graveyard-transfer-2026-09/vn_store.py` (unmodified, read-only over
  `data_store/stock_vn`).
- Nothing written to `data_store/`, `configs/`, `hlbot/`. No network call. No commit.

## CHECKPOINT 2 — TEST COMPLETE (2026-09-04, single execution, exit 0)

- `harness.py <scratch> all` ran once end-to-end in **14s**, no exception, no NaN cell,
  all 8 sections written to `out_run.txt`; `results.csv`, `current_state.csv`,
  `verdict.json` produced.
- **Mechanical verdict: KILL.** P1 ✓ · P2 ✗ · P3 ✗ · P4 ✗ · P5 ✓ · P6 ✓ · P7 ✗ · P8 ✓;
  `overlay_helps` (maxDD strictly better than L1 in both halves) = **False**.
- Data gate 9/9 OK. Split assertion held (2009-06-30 / 2019-10-17 / 2026-08-28).

### 2a. DEVIATIONS / IMPLEMENTATION CLARIFICATIONS (none changes the frozen bar)

1. **The evaluation window starts 2012-07-03, not 2009-07.** The composite needs B4
   accruals, which need 4 quarters of *cash-flow* statements plus a year-ago balance; VCI's
   cash-flow coverage on VN mid-caps only reaches ~40 names before 2012. 11 of 66 quarterly
   rebalances (17%, all 2009-2012) fall below the frozen |P_d| ≥ 40 and are skipped — below
   the 25% that PREREG §9 would have called INCONCLUSIVE-POWER, so the run proceeds.
   **Effective TRAIN = 7.3 yr (2012-07 → 2019-10), TEST = 6.9 yr.** Every book, benchmark
   and null is measured on this same window, so comparisons are apples-to-apples, but the
   parent's *"loses to the index for ten years"* can only be tested over seven.
   The parent campaign's own B4 book started 2012-07-02 for the identical reason.
2. **PREREG §10-S8 "delay +1 extra session"** is implemented as `Frictions(lag=2)` for the
   stock book and `state.shift(3)` (`extra_delay=1`) for the overlay. That is the natural
   reading of "execute one session later"; recorded because the PREREG did not spell out the
   mechanism.
3. **`money()` reports the realised multiple** of the equity slice, not CAGR compounded over
   the nominal window — otherwise a book whose data starts in 2012 would be credited with
   17 years of compounding on a 14-year window.
4. **BM2 (E1VFVN30) rows in the TRAIN and FULL blocks span a different window** (2016-01 →),
   because the ETF's VCI history starts then. **Only its TEST row is comparable to BM1**;
   the `vs BM1` column on its TRAIN/FULL rows compares two different windows and must not be
   read. Flagged in FINDINGS §2.
5. **Blind smoke run before the TEST.** To avoid a crash mid-TEST I first ran a *copy* of the
   harness from the scratch directory with `N_NULL_SEEDS = 3` (the only change), writing to
   scratch, and inspected it **only** with `grep` for `Traceback` / `warn` / `nan` / `DONE`.
   Two sensitivity lines (S3) were visible incidentally in a grep result. Because the sole
   difference is the null seed count, that smoke's non-null numbers are the same as the
   TEST's — so this is disclosed as what it is: the TEST was effectively computed once, and
   **nothing in the frozen PREREG (bar, looks, formulas, benchmark) was altered after any
   number was seen.** The published `out_run.txt` is from the real 50-seed run.
6. Overlay machinery was unit-checked on **synthetic** data before the TEST (held ==
   `state.shift(2)`; an oracle state dominates; month-end cuts switches 38 → 12; T+2 blocks
   fire). No VN book P&L was involved.

## CHECKPOINT 3 — DIAGNOSTICS COMPLETE

All PREREG §11 battery items ran inside the single execution (no separate post-TEST script,
no `g2_extra.py`, i.e. **no post-hoc look was added at all** in this campaign). Simulator QA
inside the same run: oracle(+21d) decays monotonically with lag (+94.2% → +87.7% → +71.8%),
the overlay same-close cheat beats the honest fill (+18.58% vs +15.01% ⇒ no leak), and cost
is monotone across the 25/35/50/70bps bracket.
