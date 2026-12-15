# AGENTS — research/reversal-confluence-2026-09

**Status: CLOSED 2026-09-08. Verdict KILL (kill-type 1, secondary 4).** Do not re-run to get
a different answer; a new question needs a new campaign directory and a new PREREG.

## What this is
Tier-1 / STAGE-1 test of ONE claim: does a **confluence score** over a 50-signal reversal
checklist create information that the individual signals (all already in the graveyard) do
not? Answer: no. See `FINDINGS.md`, `verdict.json`.

## Rules that still bind anyone touching this directory
- `PREREG.md` is **frozen**; `PREREG.sha256` must keep matching
  (`shasum -a 256 PREREG.md`). Any change to method goes in `DISCLOSURES.md`, never in PREREG.
- TEST was run **once**. Numbers in `results*.csv` / `out_run.txt` are that run.
- `detectors.py` is a **re-export** of `hlbot/signals/confluence.py` — edit the shipped module,
  never fork the engine. `scratch/verify_shim.py` proves the byte-copy in
  `scratch/detectors_asrun.py` (what the run used) is identical to it.
- `scratch/` is git-ignored: klines cache, per-symbol worker output, logs.

## How to reproduce
```
.venv/bin/python research/reversal-confluence-2026-09/fetch_data.py    # Binance USDⓈ-M klines → scratch/
.venv/bin/python research/reversal-confluence-2026-09/harness.py       # 10 workers, ~7 min → scratch/cells/
.venv/bin/python research/reversal-confluence-2026-09/aggregate.py     # results.csv, results_bar.csv, …
.venv/bin/python research/reversal-confluence-2026-09/singles.py       # 200 REPRODUCTION rows
.venv/bin/python research/reversal-confluence-2026-09/regimes.py       # G2c per-year / halving / btc_state
.venv/bin/python research/reversal-confluence-2026-09/extras.py        # score frequency + vol coupling
```
Tests for the engine: `.venv/bin/python -m pytest tests/test_confluence.py`.

## What is NOT covered by this KILL
1. Confluence over **non-price** detectors (order-flow / L2 / trade tape). The HL
   microstructure store only starts 2026-08-26 — untestable today, untouched by this result.
2. The score used as a **sizing prior** on an already-validated entry, rather than as an entry.
Both need their own PREREG.
