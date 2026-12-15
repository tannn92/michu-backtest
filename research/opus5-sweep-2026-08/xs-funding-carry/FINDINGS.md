# Cross-sectional funding-carry (delta-neutral) — VERDICT: KILL

*Opus5 subagent 2026-08-26 (PM saved the report — subagent file-write guardrail).
Pre-reg: `PREREG.md` (24-cell grid locked before results). Evidence: `xs_carry.py`,
`diagnostics.py`, `episodes.py`, `liquid_universe_test.py`, fetchers, `results.csv`
(70 rows), `logs/`. Funding validated vs stored BTC series (corr 1.000, max diff 0.0).*

## Scorecard vs locked pre-reg (TEST 2024-01→2026-08, NET, primary spec)

Sharpe 1.05 ✅ · return +20.2%/yr ✅ · **maxDD −35.3% ❌ (bar −20%)** · yearly-SR 2/3 ✅ ·
robustness 22/24 ✅ · **crash-stripped SR 0.23 ❌ (bar 0.50 — top-20 days = 115% of ALL
TEST P&L)**. 2 of 6 criteria fail → KILL as registered.

## The anatomy (why the pretty headline is hollow)

- **The carry is not the P&L**: funding leg = +5.8%/yr net (vol 1.0%, DD −1.9%, t=9.1 —
  statistically rock-solid) welded to a **price leg with 19× its vol and −37% DD**
  (t=1.24, p=0.22 — indistinguishable from random ranking, +1.5σ over a 30-seed null).
  Levering the carry to 15%/yr needs 2.6× gross → price-leg DD ≈ −96%.
- Price component decays within 3 days of execution lag (SR 1.05→0.45→0.34) — a weekly
  "carry" book needing 72h execution is not harvesting carry.
- The hypothesized trap was WRONG-SIGNED: shorting high-funding makes the book LONG
  squeeze/momentum-crash risk (2024-Q1 memecoin melt-up ran over the short leg:
  −44.9% price in 129 days while funding made +4.0%).

## The decisive kill — survivorship-free PIT-liquid universe

Enumerated ALL 858 USDT perps ever listed (778-symbol panel); universe = top-N by
trailing-30d ADV at each rebalance; both risk conventions (const-units & daily-reset).
**All 10 TEST variants ≤ +3.8%/yr** (top-30 −20.6%…−100%, all-names −10.8%), every one
with NEGATIVE crash-stripped Sharpe, each collecting +29…+70%/yr of funding and losing
MORE on price — the textbook carry trap. TRAIN is positive on the same universes → the
effect is TRAIN-only. **The michu-43 result is universe-curation luck**: today's list
excludes exactly the squeeze names (MYX +298%/day, ALPACA, PNUT, HIFI — all real prints)
that dominate the true high-funding quintile.

## What survived scrutiny (fairness)

Not disguised reversal (reversal control SR −0.99; funding⊥return 1.22); neutrality real
(β −0.02); jackknife stable (min 0.86); no size tilt (data refuted the majors-vs-memes
hypothesis). Carry itself is real, regime-dependent, not monotonically dying (2026 YTD
+13.0%) — real but too small and too tail-exposed to underwrite.

## Transferability caveats (HL)

Binance-funding proxy: HL corr only 0.68–0.76, levels 1.3–2.5×, BNB sign flips → the
backtest is an UPPER bound. GRT/PEPE not listed on HL; the most-held long (AXS, 73-80%
of weeks) trades $0.16M/day on HL — extreme-funding ranks are structurally the thin
names; 6.5bps/side is optimistic exactly where the signal lives.

## Forking paths

≈232 executions disclosed; 24 selectable configs, ALL locked pre-result; 0 post-hoc
variants invented to improve returns; the two post-hoc axes (PIT-liquidity universe,
daily-reset) were added to make the test HARDER and both strengthen the kill. 22/24
TEST cells have DD ≥ 20% — criterion 3 fails family-wide, not just the primary.

## Revisit triggers (neither true today)

(a) a mechanism to hold the carry without the price leg (XS ranking cannot provide it);
(b) quintile funding spread sustained >~15 bps/day on the LIQUID PIT universe (now 7.2)
with the price leg not offsetting it.

**No production-engine campaign.**
