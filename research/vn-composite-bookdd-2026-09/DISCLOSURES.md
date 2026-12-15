# DISCLOSURES — `vn-composite-bookdd-2026-09`

Protocol log, written incrementally so the PM can resume if the agent dies mid-run.

## CHECKPOINT 1 — FREEZE (2026-09-04)

- `PREREG.md` frozen, sha256
  **04872d17740380135bac467116eedd045a32b8223128060c117e13e7b5e7f19b**
  (recorded in `PREREG.sha256`), written BEFORE `harness.py` / `bdd_lib.py` existed and
  before any signal→return number of this campaign was computed.
- **Known-in-advance numbers are declared in PREREG §0b**: the parent's complete sensitivity
  grid (so Arm B's +11.53 / +27.45 and Arm C's +12.12 / +15.30 / −38.0% are reproductions,
  not evidence), the composite's own money table, and — the one real contamination in the
  fresh arm — the fact that the −15% stop threshold was chosen knowing where the book's
  drawdowns are (§0b-iii). §0c freezes the arithmetic of what a control can and cannot be
  credited for, including the pre-registered statement that P4 is largely unreachable and
  the realistic ceiling of this campaign is PARKED.
- Pre-freeze activity = reading prior campaigns + **the panel build only**
  (`research/vn-graveyard-transfer-2026-09/vn_store.py`, unmodified, read-only over
  `data_store/stock_vn`) into scratch
  `<tmp>`.
  Panel: 1,608 symbols kept (130 skipped), 5,636 sessions 2004-01-05..2026-08-28, FILLED
  20.3%, limit-UP 1.51% / limit-DOWN 1.26%, 287/1,608 (18%) series ending early, VNINDEX
  last close 1,832.12. No SMA, rank, composite, NAV, control, book, P&L or excess was
  computed before the freeze.
- Nothing written to `data_store/`, `configs/`, `hlbot/`, or to any other campaign's
  directory. No network call. No commit.

## CHECKPOINT 2 — TEST COMPLETE (2026-09-04)

- `harness.py <scratch> all` ran end-to-end in **28s**, exit 0, no exception, no NaN cell,
  all 9 sections written. Data gate **9/9 OK**. Split assertion held
  (2009-06-30 / 2019-10-17 / 2026-08-28) and the common-window assertion held
  (`W[0] == 2012-07-03`, 3,535 sessions).
- **Mechanical verdict: KILL.** No Arm-A primary passes the full bar P1..P9; no cell of any
  arm passes P1+P2+P3, so PARKED is not available either.
  Per-arm: A1 P2✗P3✗P4✗P5✗P7✗P9✗ · A2 P1✗P3✗P4✗P7✗P9b✗ (P2✓P5✓P6✓P8✓**P9a✓**) ·
  A3 P2✗P3✗P4✗P7✗P9✗ (P1✓P5✓P6✓P8✓).
- Best Arm-A by the frozen TRAIN-Sharpe rule = **A2_voltarget20** (+0.83 vs A1 +0.47,
  A3 +0.42); that choice was made by code, on TRAIN only, before any TEST cell was read.

### 2a. THE TEST WAS EXECUTED TWICE — what changed and what did not

The first execution produced the verdict. It is preserved verbatim as
**`out_run_v1_displaybug.txt`**. Two things were then fixed and the harness re-run:

1. **A display bug (no logic touched).** `dd_saved_train` / `dd_saved_test` are stored as
   fractions; three `f"...{x:+.1f}pp"` format strings printed them without ×100, so
   "saves −21.0pp" appeared as "saves −0.2pp". The **pass-bar comparison itself was always
   in fraction units and always correct** (`m_tr["maxdd"] − mL1_tr["maxdd"] >= 0.10`), as was
   every value written to `results.csv` and `verdict.json`.
2. **One pre-registered battery line that was never printed.** PREREG §11-11 promised
   crash-strip **on both sides** for the null battery; the first execution computed the
   matched nulls for Arm B / Arm C / X1 but only printed the z for the three Arm-A
   primaries. The re-run adds block **B11** with those four z values.

The run is deterministic (fixed seeds 0-49 and 1000-1049, no wall-clock input), so this is
the same computation, not a second look. **Proof:** `diff out_run_v1_displaybug.txt
out_run.txt` shows only the timestamp line, the runtime line, **15 changed display lines**
carrying 24 re-scaled `pp` numbers (identical underlying values ×100), and the 7 added B11
lines. `results.csv` is
**byte-identical** to the first execution; `verdict.json` differs by the single added key
`crash_strip_z_other`. **No frozen item — bar, arms, formulas, benchmark, trial list,
verdict — was altered after any number was seen, and the added battery item is
downgrade-only and could not have changed the verdict** (Arm B fails P2 by 2.77pp, so it
cannot reach PARKED under the frozen rule whatever its crash-strip shows).

### 2b. DEVIATIONS / IMPLEMENTATION CLARIFICATIONS

1. **Blind smoke run before the TEST.** To avoid crashing mid-TEST I first ran the harness
   with `BDD_SEEDS=3` writing to a scratch directory (`BDD_OUT`), and inspected the result
   **only** with `grep -c Traceback` (0), `grep "[warn]"` (0), the line count of section
   markers (9), a NaN scan (0), the declared trial count (8), and the shapes of
   `results.csv` / `verdict.json` / `current_state.csv`. **No result number was read**, and
   the smoke output was deleted before the TEST. The two env overrides (`BDD_SEEDS`,
   `BDD_OUT`) exist in `harness.py` for exactly this purpose and default to the frozen
   values (50 seeds, write into the campaign dir).
2. **Synthetic control checks before the TEST** (`qa_synth.py`, 11 printed checks, no VN data):
   `bdd_lib.apply_state` reproduces the parent's `qvo_lib.apply_overlay` **bit-identically**
   on 5 random states; `held == state.shift(2)` and `extra_delay=+1 → state.shift(3)`;
   the trailing stop fires only at/below its threshold and re-enters above SMA100; T+2
   blocks a sell within 2 sessions of its own buy; the vol target's exposure equals
   `min(1, σ*/vol60)` read at the month end and filled the next session; `monthend_state(0)`
   equals the parent's; `nav_sma_state` is inert while warming; `bracket_adjust` charges
   `|d| × gap` on fill days only; and a perfect state `1[ret_{t+2}>0]` captures exactly the
   sum of positive returns — which is a direct proof that the position earning `ret[j]` is
   `state[j−2]`, i.e. the timing contract in the docstring is the timing in the money.
3. **Bank-only control book (PREREG §11-12)** is the top quintile by B/M of the financial
   subset **with a floor of 3 names** — the financial subset of the quarterly top-100 is
   often 10-20 names, so a strict quintile would be 2-4 names anyway. Median leg = 3 names.
   The book is a control, not a candidate; its tiny size is reported, not hidden.
4. **X2 (does the book control ADD to the index overlay?)** is implemented as the index
   SMA200 daily overlay applied **on top of** the best Arm-A control's net return series —
   a sequential rule (book control first, then market filter) that double-charges cost on
   days both switch. That is the conservative reading and is what a person would actually do.
5. **`money()` reports the realised multiple** of the equity slice, not CAGR compounded over
   the nominal window (inherited from the parent).
6. **BM2 (E1VFVN30) TRAIN and FULL rows span a different window** (the ETF's VCI history
   starts 2016-01). Only its TEST row is comparable to BM1; flagged in the output itself.

## CHECKPOINT 3 — DIAGNOSTICS COMPLETE

All PREREG §11 battery items ran inside the harness (no separate post-TEST script, no
`g2_extra.py`). Simulator/control QA in the same run: **oracle(+21d) decays monotonically
with lag (+94.2% → +87.7% → +71.8%)**; cost is monotone across 25/35/50/70bps for A1 and A2
(A3 is non-monotone at 70bps — reported, and a symptom of a 7.8-switch/yr rule whose fills
land on different days at different cost levels); the reproduction checks match the parent
to the last printed digit on L1, Arm B and Arm C.

**One QA flag, reported rather than smoothed over.** The `extra_delay = −1` "same-close
cheat fill" probe is *worse* than the honest fill for A2 (+12.02% vs +12.25%) and A3
(+16.08% vs +16.63%), and better only for A1 (+11.28% vs +10.91%). This is **not** evidence
of look-ahead, and the probe is a weaker instrument here than the PREREG assumed: with
`extra_delay = −1` the position earning `ret[j]` is `state[j−1]`, which is still strictly
causal — the "cheat" only removes the one-session execution delay, it does not see the
future. A filter on a book that mean-reverts at a one-day horizon can therefore be *worse*
when it acts a day sooner. The actual no-leak evidence is (i) the oracle decay above,
(ii) `qa_synth` check 10, which proves the state→P&L map is exactly `state[j−2]`, and
(iii) the fact that every control is a pure function of a NAV path the simulator produced,
whose money path was audited line-by-line by the lab on 2026-08-30. I am flagging this
because the PREREG named the probe as a certification test and it did not behave as a
certification test; the honest statement is that the probe is uninformative for this design,
not that it passed.
