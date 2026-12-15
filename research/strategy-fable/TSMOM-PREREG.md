# PRE-REGISTRATION — Campaign 6: Diversified crypto TSMOM basket (2026-07-04)

Written BEFORE running any backtest. Everything below is committed; deviations will be flagged in
the findings as post-hoc.

## Universe & data
- 43 binance daily perp/spot series in data_store/binance/<SYM>/1d. Filter volume>0 bars.
- PIT: asset eligible only after its first real bar + signal warmup. CAVEAT (discovered in data
  survey, pre-analysis): for several majors the first bar is a BACKFILL TRUNCATION, not listing
  (ETH 2024-06-30, SOL/XRP/NEAR/AAVE/JTO/WLD/ZEC 2025-01-06, POL 2024-09). Conservative (no
  look-ahead) but the early panel is old-alts-heavy and MISSING ETH/SOL majors. Survivorship: the
  43 are today's survivors; long/flat is more robust to this than long/short (dead coins mostly
  hurt shorts' absence less than longs' presence — flagged, not fixed).
- Evaluation window: 2020-01-01 → 2026-07-03 (pre-2020 data used only for warmup).
- IS/OOS split: 2024-07-01 (engine convention).

## Signals — the FULL committed set (7, no additions after seeing results)
Long/flat s∈{0,1} primary; long/short s∈{-1,+1} (Donchian ±1/0) secondary. Per asset, own
history only (time-series, not cross-sectional). Signal from close t → position for day t+1
(strict 1-day lag).
1. MA50: close > SMA50
2. MA100: close > SMA100
3. MA200: close > SMA200
4. TSMOM90: 90d trailing return > 0
5. TSMOM180: 180d trailing return > 0
6. DON55/20: long on close > prior 55d high, flat on close < prior 20d low (L/S: symmetric short)
7. DON100/50: same with 100/50

## Portfolio construction (committed)
- sigma_i = 30d realized vol of daily log returns, annualized sqrt(365), lagged.
- w_i(t) = (s_i/sigma_i) / SUM_over_eligible(1/sigma_j); per-asset cap 20% (excess to cash, no
  renorm). All-signals-on ⇒ inverse-vol book, gross=1. Trends off ⇒ cash. No leverage.
- Rebalance grids: weekly (every 7th trading day) and daily. Between rebalances hold UNITS
  (drifting weights); turnover counted at rebalances.
- Grid = 7 signals × 2 rebalance = 14 long/flat cells (+14 long/short secondary). That is the
  whole search space. N=28 for multiple-testing corrections.

## HEADLINE CANDIDATE (committed a priori — NOT the best grid cell)
ENSEMBLE: s̄_i = mean of the 7 long/flat signals (fractional 0..1), inverse-vol, weekly
rebalance. Chosen by design to avoid cell-picking. Grid reported as robustness around it, with
grid mean/median/worst and deflated-Sharpe context, never best-cell-as-headline.

## Costs & funding (committed)
- Taker 4.5bps + 1bp slip = 5.5bps per unit turnover (|Δ$|/V), applied to strategy AND
  rebalanced benchmarks.
- Funding: BTC/ETH real binance funding series (long pays; both covered 2019→2026, mean ~12-14%/yr
  paid by longs — material). Alts have NO funding data: headline reported both WITHOUT alt funding
  and with committed sensitivity drags of 5%/yr and 10%/yr on alt gross exposure. The
  with-10%-drag number is the conservative deployable estimate. Long/short: short legs get 0
  funding credit (conservative; shorts usually receive).

## Benchmarks (committed)
1. Inverse-vol always-long (s≡1, same construction/costs) — THE key "is it just repackaged beta
   with vol-weighting" control.
2. Equal-weight buy-and-hold of eligible universe (weekly rebal, costed).
3. BTC buy-and-hold (no cost).
4. Single-asset BTC SMA200 long/flat overlay (the #014 candidate), same cost model.
Also: regression of ensemble daily returns on invvol-hold returns → alpha t (timing value test).

## Claims & metrics (committed)
- Claim class: RISK-ADJUSTED (Sharpe, maxDD reduction) vs holding. NOT beats-hold-return.
- Metrics: ann. Sharpe from daily mark-to-market returns (sqrt(365)), CAGR, ann. vol, maxDD,
  per-year returns, regime table (2020 covid crash window, 2021 bull, 2022 bear, 2023-24
  recovery, 2025-26), turnover. IS/OOS Sharpe separately. OOS is only 2y → SE(SR)≈0.5, will be
  stated.
- Multiple testing: grid mean/median/fraction>0; expected-max-SR under null for N=28 with T=6.5y;
  ensemble is exempt from best-cell inflation by construction but shares the family — deflated
  context still reported.
- Note on t-stats: daily mark-to-market Sharpe of a continuously-held book is honest (this is not
  the overlapping-trade daily-t problem from campaign 5); weekly-rebalance cells additionally get
  Sharpe recomputed on weekly returns as a cross-check.

## Verdict rule (committed)
Candidate is QA-gate-worthy ONLY if, with conservative funding (10%/yr alt drag), the ensemble
long/flat book shows BOTH (a) maxDD materially better than invvol-hold AND BTC-hold (≥ one-third
reduction), and (b) full-period Sharpe ≥ invvol-hold's, with OOS Sharpe > 0. If it fails vs the
invvol-hold control it is repackaged beta and will be called that.
