# DISCLOSURES — campaign `prism-claims-2026-09`

Everything that differs from, or was decided after, the frozen `PREREG.md`
(sha256 `cf0249ca3fc72e6ec38789e6a27cb550bc4a762a78ddceac16bc504d69e35c2f`). None of the items
below changed a detector, a level, an exit or a null after the freeze; the single full run
(`out_run.txt`, 228 s) is the only run whose numbers appear anywhere.

| # | what | when | material? |
|---|---|---|---|
| D1 | Detector code lives in `hlbot/signals/prism_claims.py`; `claims.py` is the campaign wrapper importing it (PREREG §2/§9 were worded so before the freeze). | pre-freeze | no |
| D2 | After the freeze and before the full run, `scratch/smoke.py` ran `sym_job` on **BTC only** (1d, 4h, and the `fast` alternative) to check array shapes, NaN shares and that nulls were finite. BTC-only hit rates were printed; no parameter, threshold or null was changed afterwards. | post-freeze | no |
| D3 | C4 "some bar in (t, t+H] has low ≤ mid ≤ high" is implemented as the range-envelope reading `min(low) ≤ mid ≤ max(high)` over the horizon — identical up to an intra-horizon gap that jumps over the level (negligible on 24/7 perps) and applied identically to event and null. | implementation | no |
| D4 | V2 ("failed extension": `high > vah_ref + 0.25·ATR` and `close ≤ vah_ref`) fires on the first such wick, which in a noisy balance is often a bar INSIDE the third area rather than after it (seen in the unit tests). The definition is the frozen one; V2 should be read as "first upthrust wick of the third area". | observation | no |
| D5 | The C2 split was computed for every book row, including the price-only STAIR control and the continuation comparator, although PREREG declared it only "conditional on C1". The STAIR × C2b rows are reported in FINDINGS §2 as a **quarantined, post-hoc lead**, not scored against any bar. | post-freeze (reporting) | no — nothing is promoted on it |
| D6 | STAIR θ by FULL count match: θ = 3.0 (the largest in the grid) gives 484 trades on 1d vs 238 for V0 (2.0×) and 1,646 vs 1,138 on 4h (1.4×). The match is loose (same class as va-retest D5); the control's lift is read as is. | post-freeze | minor — B3 is decided by ratio, not by n |
| D7 | Verdict precedence: the frozen mapping lists "B3 fails → KILL 4" before the dead-band / sign-flip branches. 4h V0 (FULL lift +0.12, TEST +0.00, CI covering 0 in both halves) is therefore labelled KILL 4 (STAIR reproduces 87 %) although KILL 1 (dead band) also applies. Both readings are stated in FINDINGS. | post-freeze (labels) | no |
| D8 | DSR nested `n_trials` printed at 97 as frozen (the actual cell count in `results.csv` is larger because of per-year, per-major and fee rows, which are not independent trials); the independent count 12 is the one that matters and is printed. | post-freeze | no |
| D9 | SP-gap has 1 event on 1d and 16 on 4h (as the pre-freeze count predicted): reported as PARKED (n-blocked). | as expected | no |

Not deviations, but stated so nobody has to guess: the C1 book null pairs every real trade with
200 random bars of the same symbol, period and SMA200 state and applies the real trade's own
stop / target distances in ATR (geometry-matched, so R, payoff geometry and hold are comparable);
funding is booked from Binance rates through 2026-08-31 and is identical for book and null; the
universe is survivorship-biased (73 perps alive in 09/2026) and hits claim and null alike; ZEC
data through 2026-09-22 was fetched only for §3 of FINDINGS and enters no statistic.
