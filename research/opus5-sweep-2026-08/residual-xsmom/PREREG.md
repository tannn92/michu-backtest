# PRE-REGISTRATION — Residual XS momentum (frozen before any backtest)

Written 2026-08-26, BEFORE computing any strategy statistic. Author: PM-fork (opus5 sweep).

## Question
Does residualizing crypto XS momentum against the market factor fix the 2026 momentum
crash without destroying the pre-2026 edge?

## Benchmark: the incumbent's HONEST record (cited from repo, pre-frozen)
- Incumbent spec (xsmom_monitor.py / FINDINGS reconciliation): LB=7, SKIP=7, REBAL=7,
  tercile legs (LEG_FRAC=0.33), dollar-neutral, EW within leg, PIT eligibility
  MIN_HIST(90)+LB+SKIP bars.
- Honest verdict (RECONCILIATION 2026-07-04): winner cell (7,7,7) weekly-return SR 1.08
  (t=1.72, p=0.085) on the curated 43; headline SR 1.27 was daily-t + best-of-grid
  inflation; fails deflated-Sharpe over N=144. 2026 = systematic reversal/low-dispersion
  crash (the number cited in project memory: 2026 OOS SR −1.79 on the curated panel).
- The funding-carry campaign proved the curated-43 panel is survivorship/curation-lucky.
  => primary panel here is the survivorship-free PIT-liquid universe, NOT the 43.

## Data
- Panel: ALL Binance USDT perps ever listed, from the funding-carry campaign's
  `_unicache` (851 symbols, px parquet; volume present). Daily close + dollar volume.
- Eligibility at t: ≥ 90+LB+SKIP real bars; price ≥ first real print; PIT.
- Universe at each rebalance: top-N by trailing-30d median dollar-volume, N ∈ {50, 100}.
  BOTH must agree in sign for any claim.

## Signals (all with LB=7, SKIP=7, weekly rebalance — mirror the incumbent exactly)
- RAW: total return over [t-SKIP-LB, t-SKIP].
- RESIDUAL-EW (primary): rolling 90d OLS beta of coin daily returns on the EW return of
  the CURRENT PIT universe; signal = cumulative residual over the same window.
- RESIDUAL-BTC (robustness): same with BTC as the factor.
- Portfolio: tercile legs (primary, = incumbent), quintile (robustness). EW within leg,
  dollar-neutral, gross 1.0 (0.5/0.5), rebalance every 7 calendar days.
- VOL-MANAGED variant (one parameterization, declared): scale gross by
  min(1, 0.40 / realized ann. vol of the EW-universe return over trailing 30d).

## Costs & accounting
- 6.5 bps per side on traded notional. Funding NOT modeled (disclosed cap on the claim:
  both raw and residual books are equally exposed; conclusions are about the DIFFERENCE).
- Honest inference: weekly (non-overlapping) portfolio returns for t-stats.

## Periods
- TRAIN 2021-01-01 → 2023-12-31 (context only; no tuning anywhere — all params fixed above).
- PRE-CRASH TEST: 2024-01-01 → 2025-12-31 (run once).
- CRASH WINDOW: 2026-01-01 → 2026-08-25 (run once; the window that killed raw xsmom).

## Decision rule (frozen)
PASS iff ALL:
1. Residual-EW retains ≥ 60% of RAW's PRE-CRASH net SR (if RAW pre-crash SR ≤ 0.3 on the
   survivorship-free panel, the incumbent edge itself is absent there and the verdict is
   NO-EDGE-TO-FIX, reported as such).
2. Residual-EW 2026 net SR > −0.5 AND improves on RAW 2026 by ≥ 1.0 SR units.
3. Mechanism consistency: decompose the RAW book's 2026 daily P&L into common-factor
   (Σ w_i β_i r_mkt) vs idiosyncratic (Σ w_i e_i) parts; the crash must be majority
   common-factor for the residual fix to be the RIGHT fix (else improvement = luck).
4. Sign consistency: 1-3 hold on BOTH top-50 and top-100.
KILL otherwise. Ensemble eligibility (frozen ensemble-prereg): requires PASS here plus
its corr<0.6 gate vs the franchise.

## Declared grid (all reported, no cherry-pick)
{RAW, RES-EW, RES-BTC} × {tercile, quintile} × {top50, top100} × {unmanaged, vol-managed}
= 24 cells × 3 periods. Primary comparison: RES-EW vs RAW, tercile, top-100, unmanaged.
