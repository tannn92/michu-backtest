# PRE-REGISTRATION — Cross-venue funding divergence (HL − Binance)

**Frozen 2026-08-26 by the PM-fork agent BEFORE computing any statistic on the joint
funding panel.** Motivation: the funding-carry campaign measured HL↔Binance daily funding
corr at only 0.68–0.76 with HL levels 1.3–2.5×; the divergence itself is unmined.
Explicitly NOT in scope: directional own-funding fade (killed 2026-07) — the object here
is strictly the CROSS-VENUE SPREAD's incremental content.

## Data (declared)
- Venues: Hyperliquid (`fundingHistory` info API, hourly events) and Binance USD-M
  (`/fapi/v1/fundingRate`, 8h/4h/1h events). Fetched fresh into `scratch/` (data_store
  untouched).
- Candidate coins (fixed a priori, keep those with ≥365 days of JOINT data):
  BTC, ETH, SOL, XRP, DOGE, AVAX, LINK, LTC, ADA, BNB, ARB, OP, SUI, WLD.
- Returns: HL daily close-to-close from `candleSnapshot` 1d (venue-consistent);
  Binance 1d close as fallback if HL candles missing (disclosed per coin).
- Daily aggregation: sum funding events per UTC day per venue → f_HL(d), f_BN(d);
  spread s(d) = f_HL(d) − f_BN(d). Z-scores on rolling 60d (min 30) window.
- Split: per coin TRAIN = first 70% of joint days, TEST = last 30%, TEST run once.

## Hypotheses & gates
**H1 (characterization)**: s(d) mean-reverts. Report per-coin AR(1) φ, half-life
ln0.5/lnφ, pooled φ. No pass/kill — descriptive.

**H2 (predictive)**: high z_s (HL-rich funding) → negative forward HL returns.
`r(d+1..d+h) = a + b·z_s(d) + c·z_fHL(d) + e`, h ∈ {1, 3} (only these two horizons),
Newey-West lags h+1, per coin + pooled (day-demeaned, NW on the daily cross-sec mean).
PASS requires ALL: pooled b with |t|≥2 and same sign in TRAIN AND TEST; sign agreement in
≥70% of coins (TRAIN); b survives the own-funding control (dropping c must not be what
makes it significant). Only if H2 passes: secondary trading construct — daily long/flat
bottom-tercile z_s and short top-tercile, 1-day hold, 6.5bps/side, report GROSS/NET.

**H3 (ops tool for the live franchise)**: does z_s improve prediction of REALIZED HL
funding paid over the next {1,3} days vs the naive predictor (trailing L-day mean HL
funding, L ∈ {3,7})? OLS fit on TRAIN, evaluate TEST MAE/R². PASS: spread-augmented
model cuts TEST MAE ≥10% vs the best naive for ≥60% of coins. This is a rebalance-timing
/ cost-forecast tool, not alpha.

## Declared risks
- HL funding = clamp(premium-vs-oracle + interest term) → the spread may be structurally
  persistent (venue clientele), making H1 half-life long and H2 power low.
- Short joint history (HL mostly 2023-05+): ~1.2-3.3y per coin; TEST windows are thin.
- All forking paths counted; grid is fixed as written (2 horizons × 2 naive-L only).
