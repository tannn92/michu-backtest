# PRE-REGISTRATION — BTC → altcoin lead-lag (cross-predictability)

Written **before** any statistic was computed. Timestamp: 2026-08-26 (session start).
Author: independent skeptical quant (opus5 sweep 2026-08).

## 1. Hypothesis

Alts incorporate BTC's information with a lag. BTC's trailing k-day return predicts
**alt** returns over the next 1-3 days, **beyond each alt's own momentum**.

Trade: when BTC's trailing return signals up → long an equal-weight alt basket;
otherwise flat.

This is claimed to be distinct from:
- own-asset TSMOM (already killed on this project) — the predictor here is *another*
  asset's past return;
- cross-sectional momentum (already tested) — the signal is not a *ranking* of alts.

## 2. Data

- `data_store/binance/<SYM>/1d`, 43 symbols, close-to-close UTC daily. Prices are
  **Binance spot USDT** (ETH starts 2017-08-17 = spot listing). Trading venue would be
  HL perps — basis/funding differences are an unmodeled extra cost, disclosed in §8.
- BTC history starts 2020-01-01, which bounds the sample.
- Alt universe = the 43 symbols **excluding BTC and ETH** (41 names). ETH is excluded
  from the basket because it is arguably a second "market factor", not an alt;
  robustness will re-run with ETH included.
- **PIT eligibility**: symbol i is in the basket on date t only if it has ≥ 120 daily
  bars on or before t (needs the longest lookback + avoids listing artifacts).
- **Known bias, disclosed up front**: the store holds *today's* 43 symbols, so the
  universe is survivorship-selected. Delisted/dead alts are absent. This biases any
  **long** alt result **optimistically**. A PASS must be read against that.

## 3. Sample splits (fixed now)

| block | dates | use |
|---|---|---|
| WARMUP | 2020-01-01 … 2020-12-31 | lookbacks only, never scored |
| TRAIN | 2021-01-01 … 2023-12-31 | all exploration, all grid inspection |
| TEST | 2024-01-01 … 2026-08-25 | **run once**, after TRAIN conclusions are frozen |

Secondary cut, reported but not used for selection: pre-ETF (≤2023-12-31) vs post-ETF
(2024-01-11 spot-ETF launch onward) — this coincides with the TRAIN/TEST split by design.

## 4. Signal (full grid disclosed now)

BTC trailing k-day log return `B_k,t = log(C^BTC_t / C^BTC_{t-k})`, k ∈ {1, 2, 3}.

Two encodings:
- **sign**: `s_t = 1 if B_k,t > 0 else 0` (long/flat), robustness `sign(B)` (long/short)
- **z**: `z_t = B_k,t / rollstd_60(B_k)`, position `1 if z_t > 0 else 0`
  (threshold at 0; no threshold tuning)

Timing: decision uses closes up to and including day t; the position is held over
day t+1 (close_t → close_{t+1}). Robustness: 1-bar-delayed execution at next open
(open_{t+1} → open_{t+2}).

## 5. Portfolio

- Primary: equal-weight over eligible alts, daily rebalanced; portfolio return =
  cross-sectional mean of alt simple returns. Long/flat.
- Robustness: (a) long/short; (b) beta-weighted (weights ∝ trailing 90d OLS beta to
  BTC, normalized to sum 1, betas floored at 0); (c) basket including ETH.
- Horizon h ∈ {1, 2, 3} days. Primary h = 1.

## 6. Costs

- 4.5 bps fee + 2.0 bps slippage = **6.5 bps per side**.
- Turnover charged **fully and honestly**, including *within-basket* daily rebalancing
  drift, not just signal flips:
  `turnover_t = Σ_i | w_{i,t} − w_{i,t−1}·(1+r_{i,t})/(1+r_{p,t}) |`,
  `cost_t = turnover_t × 6.5 bps`.
- Report expected holding period (mean run length of the signal) and the annual
  turnover implied.
- Funding on perps is **not** modeled (data exists for 5 symbols only). It is a drag on
  a long-biased book; disclosed, never netted in our favour.

## 7. Statistical facts to establish FIRST (the centerpiece)

All with Newey–West HAC standard errors (lags = k + h, Bartlett) at basket level, and
with **date-clustered** SEs for the pooled panel (cross-sectional correlation among
alts is ~0.8, so naive panel SEs would be nonsense).

**T1 — cross-correlation function.** `corr(B_1,t−l , R_alt,t)` for l = 0…5, plus the
reverse (alts lead BTC) as a placebo/symmetry check.

**T2 — univariate predictive regression.**
`R_{alt,t+1} = a + b·B_k,t + e`

**T3 — bivariate with OWN-momentum control (the decisive test).**
`R_{alt,t+1} = a + b·B_k,t + c·M_{k,t} + e`
where `M_{k,t}` is the alt's own trailing k-day return (basket level: basket's own
trailing k-day return; panel level: symbol i's own trailing k-day return).
**If b collapses toward 0 / loses significance once c is present, the hypothesis is
redundant with own momentum → KILL.**

**T4 — factor vs idiosyncratic decomposition.** Does BTC's lag predict anything other
than the common crypto factor?
- (a) `R^BTC_{t+1} = a + b·B_k,t` — is BTC merely autocorrelated (= plain BTC TSMOM)?
- (b) `ε_{alt,t+1} = a + b·B_k,t`, where `ε` is the alt basket return orthogonalized to
  the **contemporaneous** BTC return (full-sample and rolling-beta versions).
  If (b) is null while (a) explains everything, the "lead-lag" is beta-timing of BTC's
  own trend → **redundant with the already-killed TSMOM**, not a new edge.

**T5 — stability.** b and t-stat per calendar year; TRAIN vs TEST; pre- vs post-ETF.

## 8. Pass / kill criteria (fixed now)

**KILL** if any of:
- K1. TRAIN bivariate (T3) BTC coefficient has |t| < 2.0, **or**
- K2. the BTC coefficient flips sign between TRAIN and TEST, **or**
- K3. net TEST Sharpe < 0.5 for the primary spec, **or**
- K4. BTC-lag adds nothing over own-momentum head-to-head: a strategy on BTC's lag does
  not beat the identical strategy on the basket's OWN trailing return by a margin that
  is not attributable to noise (paired-difference t < 1.0) — verdict "redundant".

**PASS** requires ALL of:
- P1. TRAIN bivariate b: |t| ≥ 2.5, same sign in ≥ 2 of the 3 TRAIN years;
- P2. TEST bivariate b: same sign, |t| ≥ 1.5;
- P3. net Sharpe ≥ 0.7 (TRAIN) and ≥ 0.5 (TEST), net TEST return > 0;
- P4. max drawdown below the alt basket's own buy-and-hold max drawdown;
- P5. survives T4(b): predicts alt returns beyond the contemporaneous-BTC factor,
  i.e. it is not merely BTC TSMOM with extra beta;
- P6. the majority (≥ 60%) of the disclosed 72-cell grid has the same sign of net edge
  (no single-cell cherry pick).

Anything else = **INCONCLUSIVE** (explicitly allowed; not to be spun into a PASS).

## 9. Forking paths — declared budget

Grid = k{1,2,3} × h{1,2,3} × encoding{sign, z} × book{long-flat, long-short} ×
weighting{EW, beta} = **72** cells. Primary cell declared now:
**k = 1, h = 1, sign encoding, long/flat, equal-weight, close-to-close.**
Additional disclosed variants (not in the 72): ETH-in-basket, next-open execution,
1h/12h-horizon check. Total disclosed paths ≈ 72 + 6 = **78**.
No cell outside this list will be reported as a result; if one is explored it will be
counted and named.

## 10. What would make me wrong

The literature (and this project's own history) says liquid-pair lead-lag collapsed
years ago and any residual is common momentum. I expect KILL. Evidence that would
overturn that: a bivariate b that stays significant with the own-momentum control,
survives the contemporaneous-BTC orthogonalization, and is stable post-ETF.
