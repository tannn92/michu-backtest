# DISCLOSURES — `vn-earnings-timeliness-2026-09`

Protocol log. Every deviation from PREREG, every re-run, every known limitation is here.
PREREG frozen `sha256 3122373cfd2722905c13117754a17f59ce4a4f4b5b9b31f77e5cd914437e94d3`
at `2026-09-04T04:16:19Z` (`PREREG.sha256`), **before any signal→return number existed**.

---

## 1. WHAT EXISTED BEFORE THE FREEZE

- `tim_data.py` (the timeliness features + the ROA/GP-A control) and `prefreeze.py` were written
  **before** the freeze and produced every number quoted in PREREG §0d, §3, §4e. They compute
  dates, day counts, medians of day counts, rank coverage, active-name counts and candidate-set
  sizes — **no return, no rank against a return, no portfolio.** `out_prefreeze.txt` is the
  verbatim output and is retained.
- The price panel was built pre-freeze (`vn_store.py`) — identical numbers to the four
  incumbent VN campaigns (1,608 symbols · 5,636 sessions · FILLED 20.3% · lock UP 1.51% /
  DOWN 1.26% · VNINDEX last 1,832.12 on 2026-08-28).
- **One design decision was made pre-freeze on those counts and is recorded in PREREG §4e:**
  the brief that commissioned this campaign proposed `H = 20` as the primary hold (it is the
  hold at which the parent's lead posted its headline). The pre-freeze exposure measurement
  shows the `H = 20` top-quintile book holds a **median of one name** and is out of the market
  45% of sessions. The primary was therefore set to `H = 60` (median 17 names, 96% of
  rebalances with a target) and `H = 20` kept as a fully-reported secondary. **This decision
  was taken and frozen before any return of this campaign was computed.**
- `harness.py` was written after the freeze.

## 2. KNOWN LIMITATIONS THAT CANNOT BE PATCHED (declared in PREREG, repeated for FINDINGS)

1. **The restatement-DATE problem** (PREREG §0d-2). The store keeps one version of each report:
   the latest. If a firm restated a quarter, VCI's `publicDate` may be the restatement's date,
   which makes that firm look **late** — and restaters are on average worse firms, so the bias
   points **toward** "early is good". Unbounded, undismissable, and the reason `PROMISING` is
   not available to this campaign.
2. **Q2 (and to a lesser extent Q4) publication dates are a different document.** Measured on
   this campaign's pool: **70.9% of Q2** pool events are published after the statutory 45-day
   deadline, versus 3.0% (Q1), 2.6% (Q3), 3.3% (Q4 against its 90-day deadline). For Q2 the
   stored date is usually the *reviewed* semi-annual report. Handled by the declared exclude-Q2
   and exclude-Q4 cells and the per-quarter breakdown; it cannot be repaired.
3. **No intraday timestamp.** A report published after the close and one published at 09:30
   share a date.
4. **No sector table and no state-ownership data.** `model_type` (non-financial / broker / bank
   / insurer) is the only industry proxy this store carries; the state-ownership control named
   in the brief is **not run** and is declared absent in PREREG §3.
5. **The event sanity window `[15, 120]` days truncates the left tail of the lag distribution**,
   so extreme earliness is capped by construction.
6. **The entry-price bracket (rule 7i) is a cost-equivalent, not a re-fill** — the inherited
   simulator fills at the close; the LOW/OPEN/HIGH cells shift `cost_buy` by the measured mean
   offset of those prices from the close on the book's actual fill days. Declared approximation,
   identical to the parent's.
7. **BAR-A is scored cash-against-cash, BAR-B index-parked.** A matched random draw from the
   same announcers has no index parking, so the information comparison is cash vs cash; the
   money comparison against a fully-invested index uses the index-parked book. Both books are
   reported in every table.
8. **`shift(-1)` appears exactly once in the new code path** — inside the parent's
   `pead_lib.next_event_index`, on the EVENT table, answering "when does this firm report
   again?" (which is what ends the holding period, and is taken *at* that announcement, so it
   is observable in real time). No `shift(-n)` touches a price anywhere in `tim_data.py` or
   `harness.py`. The one forward-looking function used is `gy_factors.oracle_signal`, a
   simulator QA probe (§B8), never a candidate.

## 3. DEVIATIONS FROM PREREG

**D1 — the frozen `T2` cell is degenerate; a repair (`T2b`) was added at the GATE stage, before
any return of this campaign existed.**
PREREG §5 froze `T2` as "`−lag_days` ranked WITHIN THE SAME FISCAL PERIOD's pool announcers to
date (`pead_lib.rank_in_quarter_cohort`, min 20)". The `gate` section — which computes counts
only and no signal→return number — reported **0 long-leg events** for it. The cause is
arithmetic and was verified before proceeding: inside a fiscal period the publish lag increases
monotonically with arrival order, so every new announcer is the *minimum* of the cohort it is
ranked against, and `rank_pct = (less + (eq+1)/2)/m` has a hard ceiling of `(m+1)/2m ≈ 0.5`
(measured maximum on this data: **0.531**). A `rank ≥ 0.80` long leg cannot exist. The frozen
cell is run and reported anyway (its empty long leg and its 1,893-event mirror are the
evidence, FINDINGS §6), and **`T2b` = the same `−lag_days` ranked in the trailing 365-day
cohort** was added as the scored cross-sectional variant so that the "firm-relative vs
cross-sectional" comparison the campaign exists to make is actually made. Consequences,
all disclosed: 4 extra cells, so this campaign's independent looks go from 28 to **32** and the
honest DSR budget from 44 to **48**. B4 is scored on the **frozen** n = 44 and n = 48 is
reported beside it; both give 0.002, so nothing turns on the choice.

**D2 — the TEST run crashed once, on a diagnostic line, and was re-executed in full.**
The first execution (2026-09-04T04:24:55Z) completed Sections 0-5 and died in SECTION 6 at
`pandas.Series.corr(method="spearman")` — that path imports `scipy`, which is not installed in
this venv. Verbatim:

```
  File ".../vn-earnings-timeliness-2026-09/harness.py", line 740, in main
    rho = float(pd.Series(aa[:, 0]).corr(pd.Series(aa[:, 1]), method="spearman"))
  File ".../pandas/core/nanops.py", line 1629, in get_corr_func
    from scipy.stats import spearmanr
ModuleNotFoundError: No module named 'scipy'
```
 One line was changed to `Series.rank().corr(Series.rank())` (**Pearson on ranks is
Spearman**; mathematically identical), and the harness was re-run from the start
(04:27:16Z, 100 s). **No formula, threshold, universe, split, selection or scoring changed.**
The partial first output is retained as `out_run_attempt1_partial.txt`, and Sections 0-5 of the
two executions are **byte-identical** (verified by `diff`), which is the reproducibility claim
of §5 demonstrated rather than asserted.

**D3 — a post-TEST addendum applies the same calendar controls to the registry LEAD
(`lead_null.py`, `out_lead_null.txt`).**
The campaign's verdict is the primary look (`T1 · H=60 · long`) and is untouched by this file.
But `harness.py` scores every non-primary cell against ONE zero-line — the same-day null matched
to the **primary** book's entries — and that null is not matched to the lead's entries (the lead
buys at the front of each season; the primary book does not). Since the campaign was
commissioned to adjudicate a registry lead, the lead was given its own turnover-matched
same-day null, same-week null, calendar book and basket, its own rule-7i fill bracket and its
own cost ladder, scored on the **unchanged** PREREG §8 thresholds. It answers a question about
a cell that is not the verdict; it changes no frozen quantity. Its DSR line is explicitly
labelled *not a valid DSR* — the cross-trial variance passed to it is a placeholder — and no
number from it is quoted as one.

**D4 — A5's cash policy, an interpretation of the frozen text, both sides reported.**
PREREG §8-A5 says the calendar book must reproduce "< 70% of the signal book's TEST excess over
`BM1`". It does not say which cash policy. BAR-B scores the **index-parked** book against BM1,
so A5 is scored on the index-parked pair (`L1c` vs `N3c`) and the true-cash pair is printed
beside it. On the primary look both are negative and A5 is `UNSCOREABLE` either way, so nothing
turns on it; on the lead (D3) the index-parked pair gives 100% and the cash pair 100% as well.

**D5 — no other deviation.** Signals, PIT rule, sanity window, universe, pool, window, split,
holds, cadence, frictions, cost bracket, benchmarks, nulls, sensitivity grid, battery and every
pass-bar threshold executed as frozen. The primary hold of 60 (rather than the brief's proposed
20) was fixed **in** the PREREG on pre-freeze counts and is therefore not a deviation — see §1.

## 4. RUNS

| # | command | result |
|---|---|---|
| pre-freeze | `prefreeze.py <scratch>` | counts/dates only → `out_prefreeze.txt`; quoted in PREREG §0d, §3, §4e |
| gate | `harness.py <scratch> gate` | **15/15 PASS** 2026-09-04T04:22Z; W0 = 2019-04-18, 2,936 finite-T1 events, median 17 long-leg names at H=60, median 8 same-day candidates. Surfaced D1. |
| TEST (1) | `harness.py <scratch> all` | 04:24:55Z — Sections 0-5 complete, **crashed** in SECTION 6 (`scipy` absent). Retained as `out_run_attempt1_partial.txt`. |
| **TEST (2)** | `harness.py <scratch> all` | 04:27:16Z, **100 s**, complete → `out_run.txt`, `results.csv`, `verdict.json`. Sections 0-5 byte-identical to TEST (1). BAR-A 2/5, BAR-B 0/4, **KILL kill-type 4**. `current_state.csv` deliberately NOT written (BAR-A failed). |
| addendum | `lead_null.py <scratch>` | post-TEST, D3 → `out_lead_null.txt`, `lead_null.json`. |

## 5. REPRODUCIBILITY

Deterministic: the nulls use `np.random.default_rng(1000 + seed)` with seeds 0..49; there is no
other random input. Re-running on the same store gives bit-identical output.

```
.venv/bin/python research/vn-graveyard-transfer-2026-09/vn_store.py <scratch>
.venv/bin/python research/vn-earnings-timeliness-2026-09/prefreeze.py <scratch>
.venv/bin/python research/vn-earnings-timeliness-2026-09/harness.py  <scratch>
.venv/bin/python research/vn-earnings-timeliness-2026-09/lead_null.py <scratch>
```

Demonstrated, not asserted: the two TEST executions of D2 produce byte-identical Sections 0-5.

## 6. SCOPE

Tier-1 / STAGE-1 DISCOVERY. No engine validation, no forward paper. michu has **no VN venue**.
This campaign authorises no config, no capital and no live change. It touches no `hlbot/live`,
`hlbot/risk`, `configs/`; it makes no network call; it writes nothing to `data_store/`.
