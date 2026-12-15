# DISCLOSURES — `vn-pead-2026-09`

Protocol log. Every deviation from PREREG, every re-run, every known limitation is here.
PREREG frozen `sha256 dc003a6811e5c63453820c27e3d6ec63dcb2aba89b47322c85bfcc3d39bb8d24`
at `2026-09-04T01:44:02Z` (`PREREG.sha256`), **before any signal→return number existed**.

---

## 1. WHAT EXISTED BEFORE THE FREEZE

- `pead_data.py` (the event-table builder) was written **before** the freeze and was used to
  produce the pre-freeze counts quoted in PREREG §0c-2/3, §3b, §4a and §4b. It computes dates,
  seasonal differences and their scale — **no return, no rank against a return, no portfolio**.
- The price panel was built pre-freeze (`vn_store.py`), which computes closes, returns,
  turnover and limit flags. Identical numbers to the three incumbent VN campaigns
  (1,608 symbols · 5,636 sessions · FILLED 20.3% · lock UP 1.51% / DOWN 1.26%).
- **After the freeze**, `pead_data.symbol_events` gained two columns, `shares` and
  `owners_equity`, to serve the log-market-cap control declared in PREREG §11-C4. No frozen
  formula changed; the surprise definitions and the PIT rule are untouched.
- `pead_lib.py`, `harness.py`, `qa_smoke.py` were written after the freeze.

## 2. KNOWN LIMITATIONS THAT CANNOT BE PATCHED (declared in PREREG, repeated for FINDINGS)

1. **Restatement survivorship** (PREREG §0c-1). Stored fundamentals are the latest restated
   version; a quarter restated upward is recorded as a bigger positive surprise than the market
   ever saw. This biases the study **toward** a positive result and is why `PROMISING` is not
   available to this campaign whatever the pass-bar says.
2. **`publish_date` is the reviewed-report date for most of Q2** (PREREG §0c-2): 60.2% of Q2
   rows have `publish_date > created_date + 20d`, median lag 50 days versus 26 for Q1/Q3.
   Late, never early — conservative for the drift, wrong for S3's announcement window on Q2.
   Handled by the exclude-Q2 cell and the per-quarter breakdown.
3. **No intraday timestamp.** A report published after the close and one published at 09:30
   share a date; the anchor `a` is therefore the last session ≤ `publish_date`, and the
   announcement window is [−1, +1] around it rather than a same-session event window.
4. **No sector table.** `model_type` (non-financial / broker / bank / insurer) is the only
   industry proxy this store carries; §11-B11 uses it and claims nothing more.
5. **`shift(-1)` inside `pead_lib.next_event_index`** is on the EVENT table, not on prices: it
   answers "when does this company report again?", which is what ends the holding period. The
   exit is taken **at** that announcement, so it is observable in real time. Declared, and the
   smoke test whitelists exactly that line and no other.
6. **The entry-price bracket (rule 7i) is a cost-equivalent, not a re-fill.** The inherited
   simulator fills at the close by construction; the LOW/OPEN/HIGH cells shift `cost_buy` by
   the measured mean offset of those prices from the close on the book's actual fill days.
   Declared approximation.
7. **BAR-A uses the true-cash book, BAR-B the index-parked book.** A matched random draw from
   the same announcers obviously has no index parking, so the BAR-A comparison is
   cash-against-cash; the money comparison against a fully-invested index uses the index-parked
   book (PREREG §6.3). Both books are reported in every money table.

## 3. DEVIATIONS FROM PREREG

**D1 — the frozen matched null is not turnover-matched; a corrected zero-line was added
AFTER the TEST run (downgrade-only), and the verdict is scored on the corrected one.**

PREREG §6.5 froze the null as *"at each rebalance the null holds the same number of names,
drawn at random from the event-active set of that same rebalance"*. Implemented literally
(`harness.py` SECTION 4), that null **redraws its entire book every week**, so it churns
against a real book whose holdings persist for 60 sessions. Measured:

| | turnover |
|---|---|
| real book (S1_sue H60 long) | **17.82×/yr** |
| announcer basket Z1 (EW, same cadence) | 15.10×/yr |
| **frozen null N1 (redrawn every rebalance)** | **85.52×/yr** — 4.8× the book |
| corrected null N2 (entry-matched, 50 seeds) | 18.14×/yr |

Consequence: N1 returns −8.31%/yr (TRAIN) and −11.47%/yr (TEST) where the equal-weight basket
of the *same* announcers returns +3.10% and +2.32%. That is ~13pp/yr of pure churn cost, so
the "excess over the null" it produces is a turnover comparison, not a selection comparison —
and the campaign's dead book scored **BAR-A 4/4** against it, with `harness.py` printing
`TRANSFERS-AS-SIGNAL` in SECTION 9.

`null_fix.py` rebuilds the null the way rule 7g intends and the way the parent campaigns
implemented it — **matched on ENTRIES**: for every ISO week it draws the same number of *new*
entries the real book took that week, at random from the events announced that week, and
holds them with the identical H / next-announcement exit. Same turnover, same names per week,
same frictions, random selection. **Every PREREG §8 threshold is unchanged**; only the
zero-line is repaired. BAR-A is then **0/4**.

This deviation can only make the verdict worse (the corrected null is +7.12% / +0.85% instead
of −8.31% / −11.47%), which is what ARCHITECTURE §E means by a downgrade-only diagnostic.
`out_run.txt` retains the frozen-null scoring verbatim; `verdict.json` carries both
(`verdict_mechanical_frozen_null` = TRANSFERS-AS-SIGNAL, `verdict` = KILL).

**D2 — A4 (the G2(g) price-baseline control) is unscoreable on TEST and was read on TRAIN.**
PREREG §8-A4 compares the pure-price book's long-minus-mirror gap with the signal's on TEST.
The signal's own TEST gap is **negative** (−3.98%/yr), so the ratio has no meaning (the
harness computed −141% and scored it "< 70% ⇒ pass", which is an artifact of dividing by a
negative number). The honest reading, reported in `out_nullfix.txt` and FINDINGS §0: on
**TRAIN**, the only half in which a gap exists, the signal gap is **+20.45%/yr** and the
pure-price `mom20` gap is **+23.66%/yr** — the control reproduces **116%**, so kill-type 4
fires. No threshold was changed; the criterion was applied to the half where it is defined.

**D3 — no other deviation.** Signals, PIT rule, sanity window, universe, split, holds,
cadence, frictions, cost bracket, benchmarks, sensitivity grid, battery and pass-bar
thresholds all executed as frozen.

## 4. RUNS

| # | command | result |
|---|---|---|
| smoke | `qa_smoke.py <scratch>` | **19/19 PASS** (`out_smoke.txt`) — mechanical only, no campaign signal→return number |
| gate | `harness.py <scratch> gate` | **12/12 PASS** 2026-09-04T01:51Z; W0 = 2018-04-19, 3,250 primary events, median top-quintile active names 18.8 |
| **TEST** | `harness.py <scratch> all` | **one execution**, 2026-09-04T01:55:27Z, 76 s → `out_run.txt`, `results.csv`, `verdict.json`, `current_state.csv`. No crash, no partial re-run, no formula changed. |
| correction | `null_fix.py <scratch>` | post-TEST, downgrade-only (deviation D1/D2) → `out_nullfix.txt`, `results_nullfix.csv`, `verdict.json['corrected']`. Ran twice: the first attempt raised `KeyError: 'car3'` in the 16-trial table **after** printing the corrected BAR-A; the missing feature was added and the script re-run in full. Deterministic, identical numbers. |

## 5. REPRODUCIBILITY

Deterministic: the null uses `np.random.default_rng(seed)` with seeds 0..49; there is no other
random input. Re-running on the same store gives bit-identical output.

```
.venv/bin/python research/vn-graveyard-transfer-2026-09/vn_store.py <scratch>
.venv/bin/python research/vn-pead-2026-09/qa_smoke.py <scratch>
.venv/bin/python research/vn-pead-2026-09/harness.py <scratch>
```

## 6. SCOPE

Tier-1 / STAGE-1 DISCOVERY. No engine validation, no forward paper. michu has **no VN venue**.
This campaign authorises no config, no capital and no live change. It touches no
`hlbot/live`, `hlbot/risk`, `configs/`; it makes no network call; it writes nothing to
`data_store/`.
