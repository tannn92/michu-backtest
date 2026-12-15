# PRE-REGISTRATION — HL franchise extension (cross-sectional SMA200 long/flat)

**Frozen 2026-08-26 by the PM-fork BEFORE any backtest of this design.** Portfolio
engineering on the validated vehicle, NOT new alpha: does running the EXACT live rule
(long when daily close > SMA200, else flat; no new parameters) per-coin across the
liquid, HL-listable perp universe improve OOS risk-adjusted returns / drawdown vs the
ETH-only live book and small majors baskets?

## Data
- Daily closes + quote volume rebuilt from `../listing-drift/scratch/klines_1d/*.json`
  (684 Binance USDT perps, survivorship-free, from each listing to 2026-08-25; last
  possibly-partial bar dropped).
- Funding: `bf.parquet` daily-summed funding panel (session scratchpad, built by the
  xs-funding-carry campaign from real published events). Coverage begins 2021-01-01
  (77 symbols) growing to 627; missing funding ⇒ 0 with coverage reported. TRAIN starts
  2021 so no funding is missing structurally, only per-symbol gaps.
- HL listable set: `hlmeta.json` (fetched today) — names NOT flagged `isDelisted`.
  Base-symbol mapping handles the k-prefix family (1000BONK→kBONK etc.) and RNDR→RENDER;
  unmapped names reported. This is a TODAY-filter (HL's historical listing dates are not
  public) — biased in both directions; therefore every cell is ALSO run without it.

## Rule (identical to live, per coin)
sig_{i,t} = 1 if close_{i,t} > SMA200(close_i)_t (min 200 obs) else 0. Position for
return day t uses sig_{i,t-1} (next-day execution, no lookahead).

## Portfolio construction
- Weekly (Monday-close) universe & weight refresh, effective next day:
  eligible = has SMA200, close not-NaN, 30d ADV not-NaN [, HL-listable] [, age filter];
  universe = top-N by trailing-30d ADV, N ∈ {10, 20, 30} (declared grid).
- Weights over universe members: EW = 1/N, or INVERSE-VOL ∝ 1/σ30d (normalized). Book
  target_i = w_i × sig_i ⇒ gross ≤ 1.0, remainder cash at 0%.
- Rebalance band mirroring live `rebalance_tol_pct=20`: trade to target only when
  |target − held| > 0.20×target, or when target = 0 and held ≠ 0 (always flatten).
- Delisted mid-sample: position force-closed at last valid close (optimistic on the
  delist gap; disclosed).
- **PRIMARY CELL (declared): inverse-vol, N=20, HL-filter ON.**

## Age filter disclosure (declared BEFORE results)
The brief's coin-age>120d filter is VACUOUS here by construction: SMA200 requires 200
daily bars, so every tradeable coin is already ≥200d old. Declared handling: the on/off
contrast is reported as identical-by-construction; ONE stricter robustness cell
age ≥365d is run on the primary. No other age values will be tried.

## Costs & funding
6.5 bps per side (4.5 taker + 2 slip) on all traded notional. Funding P&L =
−position × daily funding sum (long pays positive funding).

## Split & benchmarks
TRAIN 2021-01-01→2023-12-31 (SMA warmup uses 2019-20 history), TEST 2024-01-01→
2026-08-25 run ONCE. Benchmarks (same engine): ETH-only SMA200; BTC+ETH 50/50 SMA200;
majors-5 EW SMA200 (BTC,ETH,SOL,BNB,XRP); BTC buy&hold. Leave-one-out attribution:
primary re-run EXCLUDING BTC/ETH/SOL (alts-only) — is any improvement just more
majors exposure, or genuine breadth?

## Metrics
Net Sharpe (√365), ann. return, maxDD, MAR, worst week, funding drag (ann.), turnover
(×/yr), mean gross exposure (uptrend breadth), per-year net returns (2026 alt-bear
stress explicitly).

## Decision rule (locked)
- **EXTEND**: primary-cell TEST net Sharpe ≥ ETH-only + 0.15 AND maxDD no worse than
  ETH-only + 5pp, AND the direction (Sharpe ≥ ETH-only) holds in ≥4 of the 6
  {N × weight} cells with HL-filter ON.
- **STAY-ETH**: primary fails either bar.
- **INCONCLUSIVE**: primary passes but direction holds in <4/6 cells (fragile-cut).
- Forking paths: 12 grid cells + 1 age-365 + 1 alts-only + 4 benchmarks; all reported.
