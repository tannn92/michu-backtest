# DISCLOSURES — reversal-confluence-2026-09

Everything the frozen `PREREG.md` did not say, or said differently from what reality allowed.
Written as it happened, not reconstructed. `PREREG.sha256` =
`6863d86ba9ae34e60a981a87cc56a28a1a15a1d103ae6c112f3a00089b8cc2f4`.

## D1 — Vectorised detectors instead of bar-by-bar calls into `hlbot/strategies/`
The PREREG says "reuse the existing detectors". Calling the scalar originals
(`candles.bullish_engulfing`, `structure.find_swings`, …) once per bar over ~600k bars ×
4 symbols × 3 TFs is not tractable, so the geometry detectors are **vectorised** in
`hlbot/signals/confluence.py` (re-exported by the campaign's `detectors.py`).
**Guard:** `tests/test_confluence.py` asserts the vectorised versions are **exactly equal**
to the imported originals, evaluated bar-by-bar on real-shaped data, for
`find_swings(3,3)/(5,5)`, `levels.fractal_pivots(k=3)`, `bullish/bearish_engulfing`,
`bullish/bearish_pinbar`, `morning/evening_star`, `structure.swept_low/high` (A06),
`structure.volume_spike` (B03) and the full `rsi_divergence.py` pivot logic (A07).
Indicators (`ema/rsi/atr/adx`) are imported and used directly, not re-implemented.

## D2 — Z01 (price at S/R zone) is a proxy, not the real `LevelSet`
Building `levels.build_levels` + `LevelSet.nearest_support` on **every** bar costs ~1.7 ms ×
1.2 M bar-sides ≈ 35 min/symbol, so Z01 uses a vectorised stand-in over the same level
sources (signal-TF fractal pivots k=3 ×20, PDH/PDL/PDC, PWH/PWL, 00:00 UTC open, minor round
numbers) measuring the minimum distance instead of materialising zones.
**Measured agreement with the real path** (250 random bars each):
BTC-1h 84.4%/84.0% (bull/bear), ETH-4h 80.8%/80.0%, XRP-1h 85.6%/82.4%.
Z01 carries weight **1 of 90**, so a ~17% bar-level disagreement moves the score by at most
±1. The pre-registered ablation **(b1) "score without Z01"** is the robustness answer and is
reported in FINDINGS.
**Not a proxy:** the SL/TP the money path uses is the real `choose_levels` production call.

## D3 — Windowed frames for `choose_levels`
Structure levels are computed from the signal TF's last **400** bars and each higher TF's
last **200** bars rather than full history. **Verified bit-identical**: on 60 bars × 2 sides
of BTC-1h, windowed vs full frames gave the same accept/reject split (10 accepted / 110
rejected, same reasons). `n_pivots = 20` makes anything beyond ~200 bars unreachable.

## D4 — Higher-TF set passed to the level builder
Production passes whatever intervals the runner holds. Here: 15m → {1h, 4h, 1d},
1h → {4h, 1d}, 4h → {1d}. Declared, not tuned.

## D5 — Null draws come from a fixed random pool, not from every bar
The matched random-entry null needs the same exit machinery as the book. For the structure
variant that means a level table at each drawn bar, so each (symbol, TF, side) precomputes a
pool of **20,000** uniformly drawn eligible bars and the 200 null draws sample from that pool
(with replacement). Uniform sampling from a uniform sample is still uniform; it only limits
the number of DISTINCT outcomes available (reported as `pool` in the null rows). For 4h the
pool covers the whole series.

## D6 — Gap-through skip
`scan` refuses a trade when the next bar's open is already beyond the stop or past the TP
(`stop < entry < tp` for longs). Such a fill is not executable as specified. It is a
conservative skip, counted in the difference between trigger count and trade count.

## D7 — Single-detector reproduction rows use variant A only
The 200 REPRODUCTION rows (50 detectors × 2 sides × 2 TF) run with ATR exits only: the
structure level table only exists at confluence trigger bars. They remain
non-evidence by pre-registration.

## D8 — PDH/PDL for detector B05 come from the signal-TF frame
`levels.calendar_levels` reads the finest frame covering the previous day; B05 computes the
previous UTC day's high/low by grouping the signal frame itself. Identical whenever the
signal TF divides a day (15m/1h/4h all do).

## D9 — `results.csv` schema
`alpha_lib.RESULTS_COLUMNS` describes an XS daily long/short alpha (Sharpe, turnover,
resid-Sharpe). This campaign is a trade-level directional book, so the results schema is
trade-level (n / win% / PF gross / PF net / lift / bps / ann%) plus the pass-bar columns.
Sharpe-based G1 does not apply; the pre-registered bar in §9 is used instead.

## D10 — Period assignment at the boundary
A trade belongs to the period of its **entry** bar (as pre-registered); a trade entered in
December 2023 may exit inside TEST. At a 48-bar cap this touches ≤ 48 bars of overlap.

## D11 — `np.nanmax` on the triple-top/bottom spread
A05 computes the spread of the last three confirmed swings with `np.nanmax/np.nanmin`, which
would ignore a missing third swing. It cannot fire in that case anyway because the neckline
(`_between_extreme` over the same index range) is NaN and is explicitly required finite. No
behavioural difference; noted because it emits a RuntimeWarning.

## D12 — The engine moved into `hlbot/signals/confluence.py` AFTER the run
The campaign ran with a standalone `detectors.py`. To stop the research verdict and the
shipped `ConfluenceModel` from ever drifting, that engine was moved into
`hlbot/signals/confluence.py` and `detectors.py` became a thin re-export.
**Verified**: `scratch/verify_shim.py` compares the byte copy the run used
(`scratch/detectors_asrun.py`) against the shipped module over
**367,299 bars** (BTC-1h, SOL-4h, ETH-15m, XRP-1h) — all 50 detectors × 2 sides, plus the
score and the ordered chain, **bit-identical, 0 mismatches**. The D11 `nanmax → max` cleanup
was applied inside that same verification, so it too is proven behaviour-preserving.

## D13 — `model_status_tag` written after the verdict
`MODEL_STATUS_TAG` in the shipped module was a placeholder while the campaign ran and was set
to the verdict string once `verdict.json` existed. It is the only value in that module that
depends on the result.
