# PRE-REGISTRATION — On-chain / alt-data incremental edge for BTC/ETH perps

**Author:** fable (independent quant, onchain frontier)
**Date frozen:** 2026-07-05 (written BEFORE any backtest was run)
**Dir:** research/onchain-fable/ (isolated; reuses research/strategy-fable/lib.py loader only)

## Question
Does on-chain / alt-data (stablecoin supply, DEX volume, TVL, BTC network activity,
hash rate, HL funding) add **incremental** predictive edge for BTC/ETH daily
positioning **beyond what price alone provides**? Prior team research: all
price-only signals = no deployable alpha. Expected null here: on-chain proxies
price trend (redundant). A clean null is a valid finding.

## Data & PIT rules (frozen)
- Price: binance 1d candles via strategy-fable/lib.py `load_candles` (BTC 2020-01+, ETH 2017-08+).
- On-chain: `data_store/onchain/<metric>/<YYYYMM>.parquet`, `[ts,value]` daily UTC.
- Funding: `data_store/funding/hyperliquid/<SYM>/*.parquet`, summed to daily.
- **Lag rule:** every on-chain/funding value dated UTC-day D is usable no earlier
  than the close of day D+1 (lag = 1 day). Implemented as: build daily frame on
  price index; on-chain columns joined by date then `.shift(1)` **in addition to**
  the standard signal-at-close-t → return-over-(t→t+1) alignment. DefiLlama series
  are revisable → lag-sensitivity check at lag 2 and 3 is pre-registered as
  robustness (a real signal must not die going 1→2 days of lag).
- **Look-ahead probe (harness check):** run every signal in "cheat" mode where the
  signal for day t is applied to the return of day t itself (position_t × ret_t
  instead of position_t × ret_{t+1}). Cheat mode must be dramatically better for
  at least the fast signals; if cheat ≈ honest everywhere AND results are strong,
  suspect a leak in the harness rather than celebrate.

## Backtest form (frozen)
Daily position series w_t ∈ {0,1} (long/flat; some overlays are 1-by-default with
flat on trigger). Strategy daily return: `w_t × r_{t+1}` where r = close-to-close
log→simple daily return. Costs: |Δw| × cost_per_switch, main case **taker**
(4.5 bps fee + 1 bp slip = 5.5 bps per side), sensitivity **maker** (1.5 bps).
Funding P&L: where HL funding exists (2023-05+), subtract `w_t × funding_day_t`
(longs pay positive funding); before 2023-05 funding = 0 (noted as limitation).

## IS/OOS split (frozen)
- H1–H5: **IS = series start → 2023-12-31; OOS = 2024-01-01 → 2026-07-03.**
- H6 (funding, data starts 2023-05): **IS = 2023-05 → 2024-12-31; OOS = 2025-01-01 → 2026-07-03.**
- Primary metric: **OOS annualized Sharpe of net daily returns** (√365 scaling),
  with OOS total return and maxDD reported.

## Price-only baselines (frozen)
- B0: buy & hold.
- B1: SMA200 long/flat (the team's certified trend-overlay #014 form): w=1 if close>SMA200 else 0.
- B2: TSMOM 90d: w=1 if close > close[t-90] else 0.

## The decisive gate — INCREMENTAL-OVER-PRICE (frozen decision rule)
A hypothesis is a **candidate** only if ALL of:
1. OOS net Sharpe > 0 and OOS beats the **95th percentile** of the drift-matched
   random benchmark (1000 bootstrap position-series matched on time-in-market and
   holding-spell length distribution, same asset/period, gross).
2. **Incremental:** regress strategy daily net returns on B1 daily net returns
   (OOS): annualized alpha > 0 with **t ≥ 2.0**, AND a 50/50 return blend
   (signal+B1) has OOS net Sharpe ≥ B1 OOS net Sharpe + 0.10.
3. Survives multiple-testing: OOS Sharpe > expected-best-under-null for the
   pre-registered test count (see below).
4. Survives taker costs and lag=2.
Anything correlated with B1 that fails (2) → verdict "**redundant-with-price**".
Fails (1) → "**null**". Insufficient data (n<30 position-switches or <300 OOS
days) → "**inconclusive**".

## Frozen hypothesis & test list (multiple-testing count fixed HERE)
All params below are frozen a-priori. No grids, no post-hoc variants. Smoothing:
raw on-chain series are 7d-median-smoothed before signal computation (fixed),
except stablecoin supply (already smooth) and funding (daily sum).

| # | Hypothesis | Signal (frozen) | Variants | Syms | Tests |
|---|---|---|---|---|---|
| H1 | Stablecoin-flow: supply expansion = dry powder → risk-on | w=1 if Δlog(supply, W) > 0 else 0 | W ∈ {30, 90} | BTC, ETH | 4 |
| H2 | NVT-style valuation mean-reversion | z = zscore(log(close/metric_7dmed), 365); (a) long-value: w=1 if z<−0.5 else 0; (b) de-risk overlay: w=1 except 0 if z>+1.5 | (a),(b) × metric ∈ {active_addr, tx_count} | BTC only | 4 |
| H3 | Metcalfe/network-growth momentum | w=1 if Δlog(metric_7dmed, 30) > 0 else 0 | metric ∈ {active_addr, tx_count} | BTC only | 2 |
| H4 | TVL regime filter (vs SMA200-price gate) | w=1 if TVL_7dmed > SMA_W(TVL_7dmed) else 0 | W ∈ {90, 200} | BTC, ETH | 4 |
| H5 | DEX-volume froth de-risk | z = zscore(log(dexvol_7dmed), 365); w=1 except 0 if z > Z | Z ∈ {1.5, 2.0} | BTC, ETH | 4 |
| H6 | Funding-regime de-risk (crowding) | z = zscore(daily-sum funding, 90); (a) w=1 except 0 if z>+2; (b) contrarian: w=1 if z<−1 else 0 | (a),(b) | BTC, ETH | 4 |

**Total pre-registered test count: N = 22.**

## Multiple-testing correction (frozen)
Under the null, an OOS Sharpe estimate over T years has SD ≈ 1/√T
(H1–H5: T≈2.5 → SD≈0.63; H6: T≈1.5 → SD≈0.82). Expected best of N=22
independent trials ≈ SD × √(2 ln N) ≈ **1.57** (H1–H5) / **2.03** (H6).
Tests are correlated (long/flat, same 2 assets) → also report with effective
N_eff = 10 (≈ SD × 2.15 = 1.35 / 1.76). A headline below expected-best-under-null
(N=22) is **not** a finding; between N_eff and N bounds = "weak, needs forward".

## Reporting commitment
REPORT.md will report EVERY one of the 22 tests (no cherry-picking), the
look-ahead probe, lag sensitivity, cost sensitivity, incremental regressions,
and an overall frontier verdict. A full null is publishable and expected.
No live/paper deployment from this work; mainnet OFF.
