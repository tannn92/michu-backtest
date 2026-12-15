# DISCLOSURES — `macro-sweep-2026-09`

Everything that deviates from, or is not fully determined by, the frozen `PREREG.md`
(sha256 in `PREREG.sha256`). Nothing here was decided after seeing a market number unless it
says so explicitly.

## D0. Order of work (audit trail)

1. `hlbot/signals/macro_events.py` — the release calendar — was written **before** the PREREG
   freeze. It contains no market data and no statistic; PREREG §4 cites it as the data source.
   The rest (`events.py`, `fetch_data.py`, `harness.py`, `selftest.py`) was written after.
2. `PREREG.md` frozen → `shasum -a 256 PREREG.md > PREREG.sha256`.
3. `events.py` (calendar → windows), `fetch_data.py` (kline download, prints coverage only).
4. `selftest.py` — harness correctness on **synthetic** bars with hand-computed expected values
   (30 assertions, all passing). No real market number was read during development.
5. `harness.py` run **once** → `out_run.txt`.

## D1. Declared in PREREG, repeated here because they are deviations from the campaign brief

- **Control offsets ±7 … ±28 days, not "±2 weeks"** (PREREG §5-N1). Same-weekday matching with a
  ±14-day window yields at most 4 candidates; K=5 needs ±28. Same-weekday matching was kept
  because crypto liquidity is strongly day-of-week dependent and NFP is always a Friday.
- **Resting orders become eligible at `t`, not at `t−5m`** (PREREG §6b). The frozen TP1 = `P0` =
  close of `bar[-1]` is not known at `t−5m`; activating at `t` removes the look-ahead. This is a
  restriction (pre-release fills are discarded), never a relaxation.
- **PCE and Advance Retail Sales are BLOCKED-DATA** (PREREG §4). `census.gov` returns HTTP 403 to
  both HTTP clients available from this host and the BEA news archive is a JS facet page; lab rule
  6 forbids inventing dates. The declared event set is CPI + NFP + FOMC (primary, official dates)
  and ISM-mfg + ISM-svc (secondary, rule-derived).
- **Consensus surprise is UNAVAILABLE** (PREREG §4, §7-iv). Historical consensus lives only on paid
  aggregators, which the brief forbids scraping. The frozen substitute for criterion (iv) is
  direction symmetry (down-sweeps vs up-sweeps must both beat their control).

## D2. Implementation choices the PREREG did not fully pin down (all frozen before the run)

- **TP on the wrong side of the entry.** TP2 (mid of the pre-release 12 h range) can sit *below* a
  BUY limit (or above a SELL limit). Such a (leg, TP-variant) is **skipped and counted**
  (`skipped_target` in `results_book.csv`), never traded at a negative target. Verified in
  `selftest.py` §H.
- **Fill price = the limit price** even when the bar trades through it (a maker fill at your own
  price). The PESS model only makes the *fill condition* stricter, not the price.
- **Missing 1m bars.** A window is measurable only if `bar[-1]` and `bar[0..15]` are all present
  (Binance gaps/maintenance). `close60` / `close240` may still be absent → that horizon is NaN and
  the truncation is counted (`trunc60`, `trunc240` in `results.csv`) — rule 7b, no bare `nansum`.
  For the book, the time stop uses the last present bar at or before `t+240m`.
- **K=5 controls is enforced PER SYMBOL.** PREREG §5 says an event is dropped when fewer than 5
  controls survive; coverage is symbol-dependent (SOL/XRP list later than BTC/ETH, and Binance has
  occasional gaps), so the drop is applied per symbol inside `harness.run_symbol`. Counts are
  printed in `out_run.txt`.
- **`events.py` drops events whose ±7…±28-day candidates cannot supply 5 clean days** — mostly at
  the sample edges (Jan-2020) and inside dense calendar weeks. 31 of 373 calendar events
  (8.3%) were dropped this way; the drop is calendar-only and cannot depend on prices.
- **`results.csv` does not use `alpha_lib.RESULTS_COLUMNS`.** That schema describes a
  cross-sectional daily alpha family (`train_sharpe`, `turn_yr`, `corr_mom`, …); this campaign is
  an intraday event study with a resting-limit book and has no daily alpha series, so a
  campaign-specific schema is used and documented in FINDINGS §2. `alpha_lib` is not imported;
  the only shared primitives used are `hlbot.signals.levels.fractal_pivots` / `round_step` and
  `hlbot.backtest.deflated_sharpe`.

## D3. Calendar quality (honest coverage statement)

- CPI / NFP / FOMC dates are the **official published dates**, including the 2025 federal-shutdown
  reschedules (Sep-2025 CPI → 2025-10-24, Oct-2025 CPI never published, Sep-2025 jobs →
  2025-11-20, Oct+Nov-2025 jobs → 2025-12-16) and the election-shifted 2024-11-07 FOMC.
- ISM dates are **rule-derived** ("1st / 3rd US business day", federal-holiday calendar, Good
  Friday counted as a business day — calibrated on the 2021-04-05 ISM-Services release). ISM
  occasionally slips a business day in January/holiday weeks. A wrong event date turns that event
  into a control-like day, which **dilutes toward the null**: it can manufacture a false KILL on
  the ISM subset, never a false PASS. The pass-bar is graded on the primary set only.

## D4. The discovery event is excluded

The owner's 2026-09-11 12:30 UTC CPI window is **not** in `events.csv`'s measurable set (data
cutoff = 2026-09-11 12:00 UTC, and `t+240m` had not closed). `anecdote.py` re-measures it with the
same frozen code for FINDINGS §9 only. It enters no table, no bar, no verdict.

## D5. Known contamination of the control pool (direction of the bias: CONSERVATIVE)

A control day is rejected only when it contains an event **from this campaign's calendar**
(CPI / NFP / FOMC / ISM). It is NOT rejected for other US releases that share the 08:30 ET clock
and are not in the calendar: PCE and Advance Retail Sales (BLOCKED-DATA, §D1), PPI, weekly
jobless claims (every Thursday 08:30 ET), GDP, durable goods, Jackson Hole, Treasury refunding.
Some control windows therefore contain a genuine macro print.

Direction of the bias: this makes the **control more event-like**, which **shrinks** every
`event − control` gap. It can manufacture a false KILL; it cannot manufacture a false PASS.
No attempt is made to correct for it (that would need the very calendars that are blocked), and
the N2 random-minute null is reported beside N1 precisely so the reader can see how much of the
event effect survives against an uncontaminated (but unmatched) baseline.

## D6. Run log (single TEST run, and one verbatim repeat for persistence)

`harness.py` was run once (2026-09-11 13:31 UTC) producing `out_run.txt` and all `results*.csv` +
`verdict.json`. It was then run a **second time with identical code, identical data and identical
seeds**, with one line added that persists the per-window measurement table
(`scratch/measures.parquet`) so §6 of FINDINGS (post-sweep drift t-stats) and the level-origin mix
could be computed without re-deriving them. All seven output files are **byte-identical** between
the two runs — verified with `shasum -a 256 -c run1.sha256` (that manifest is committed next to
this file). No statistic changed; no new look was taken.

`anecdote.py` was run once afterwards for FINDINGS §9 (the discovery event). It is excluded from
every table, bar and verdict.

## D7. Numbers that were looked at but are NOT pre-registered criteria

Reported in FINDINGS so the reviewer sees everything, and explicitly **not** promoted:
per-year, per-event-type and per-level-origin breakdowns; leg-fill counts, hold time and stop
share; and the post-sweep drift columns `mr_15_60` / `mr_60_240`. The last of these contains the
only t-stat above 2 in the whole campaign (BTC event, t+60→t+240, mean +25.2 bp, t = 2.08) — it is
logged as noise, not as a lead: its **median is −4.8 bp**, ETH has the opposite sign (−7.7 bp),
it was not pre-registered, and it has now been peeked at. Per lab convention that caps it at
FORWARD-WATCH with a weak prior, and this campaign does **not** open one.
