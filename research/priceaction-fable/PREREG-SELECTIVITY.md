# PRE-REGISTRATION — Selectivity / top-decile quality test
Frozen BEFORE running the decile analysis. No factor, sign, or threshold below
was chosen after seeing decile results. Forking-path discipline: this file is
written first and not edited after seeing numbers.

## Hypothesis
If mechanical PA has no edge only because it takes EVERY pattern, then a
top-decile "textbook-perfect" subset should carry GROSS per-trade information
that the full population lacks. Test: does gross bps/trade rise monotonically
bottom-decile -> full -> top-quartile -> top-decile?

## Quality score (computed ONLY from data at/before the signal bar)
Each factor is mapped to its percentile RANK within the setup's IS trade
population; the score = simple mean of the factor percentiles. Direction-aware
throughout (long vs short). Two family formulas:

### Continuation family: h2l2, breakout_pb, volman_pbpb, volman_bb, volman_irb, volman_dd
- Q1 = signal-bar body fraction = |close-open| / (high-low)            [higher better]
- Q2 = close-in-trade-direction = long:(close-low)/rng, short:(high-close)/rng [higher better]
- Q3 = trend-side context = fraction of last 20 closes on the trade's side of EMA20 [higher better]
- Q4 = EMA-slope magnitude = |EMA20 - EMA20[-10]| / ATR14              [higher better]
score = mean(pctile(Q1..Q4))

### Reversal/fade family: range_fade, wedge_rev
- Q1 = signal-bar body fraction                                        [higher better]
- Q2 = close-in-trade-direction (reversal bar closes strongly the new way) [higher better]
- Q3 = exhaustion overshoot = how far the signal bar's extreme pokes past the
       prior 20-bar extreme, in ATRs: long: max(0, ll20 - low)/ATR,
       short: max(0, high - hh20)/ATR                                  [higher better]
- Q4 = EMA-slope magnitude |EMA20 - EMA20[-10]|/ATR (strength of the trend being
       reversed; for a flat range this is ~0 and simply won't discriminate) [higher better]
score = mean(pctile(Q1..Q4))

All per-bar quantities (body, close-loc, EMA20, ATR14, last-20 close-side
fraction, 20-bar extremes) are computed from the SAME own indicators used in
pa_lib/setups, using only bars up to and including the signal bar (no look-ahead;
rolling windows are trailing).

## Universe & controls (frozen)
- Markets: crypto BTC+ETH at 5m and 15m (largest n). Pool BTC+ETH per setup per tf.
- IS = pre-2024-01-01, OOS = 2024-01-01+. Fees 4.5 bps/side (9 bps round trip).
- Factor percentile maps AND decile/quartile score thresholds are estimated on
  IS ONLY, then applied UNCHANGED to OOS trades.
- Buckets reported per setup: bottom-decile, full population, top-quartile,
  top-decile. Columns: n, gross bps/trade, net bps/trade, drift-matched pctile.
- Drift-matched random-entry benchmark (same direction+duration, 500 draws) is
  re-run on the top-decile subset; top-decile must beat it to "count".
- n>=30 required per reported cell; if a setup's top decile < 30, widen to
  top-quartile and say so.

## Pre-committed readout rule
- If gross(top-decile) > gross(top-quartile) > gross(full) > gross(bottom-decile)
  (monotone up) for a setup, quality carries information (even if fees still kill
  net). 
- If top-decile gross ~= bottom-decile gross ~= 0, selectivity is a myth / null
  is airtight.
- "Real restored edge" = top-decile GROSS clearly positive AND top-decile beats
  the drift-matched benchmark (pctile>=90) on n>=30, in BOTH IS and OOS.
