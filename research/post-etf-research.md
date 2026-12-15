# Post-ETF regime research (BTC spot ETF launched 2024-01-11) — PM, 2026-07-06

User's thesis: post-ETF is a new regime (institutional flows, calmer vol, more TradFi-like) →
focus backtests there. Window 2024-01→2026-07 = **~2.5yr = SHORT, one regime → suggestive, NOT
validated (caveat n up-front).** Faithful pos*ret-fee. Three probes.

## 1) Franchise re-check post-ETF — HOLDS ✅ (the reassuring result)
Majors EW basket, daily:
| variant | ret | DD | Sharpe |
|---|--:|--:|--:|
| EW hold | +42.9% | 61.7% | 0.54 |
| EW overlay (#014) | +56.0% | 31.6% | 0.66 |
| **EW overlay + voltarget0.4** | **+71.2%** | **29.5%** | **0.85** |
→ The vol-targeted trend-overlay franchise **beats hold on return, Sharpe AND drawdown in the
post-ETF regime** — the one edge is regime-robust into the relevant period. No new model needed
for post-ETF; the franchise already works there.

## 2) NEW MODEL — mean-reversion "buy-dip-in-uptrend", hourly, TAKER — LOSES ❌
Entry RSI(2)<5 while close>SMA200(1h); exit RSI(2)>50 / close>SMA5 / 24h. **Honest TAKER fills**
(no maker illusion = the prior rsi2 trap).
| sym | trades | win rate | strat ret | hold ret |
|---|--:|--:|--:|--:|
| BTC | 1340 | **70.9%** | **−53.7%** | +28.2% |
| ETH | 1246 | 70.0% | −41.2% | −38.9% |
| BNB | 1355 | 70.3% | −37.2% | +85.0% |
→ **70% win rate but loses money.** Classic MR trap: many small wins, few big losses (dips that
keep dipping), AND ~1340 round-trips × 10bps taker = ~134% cumulative fee drag. **Win-rate is a
vanity metric.** Confirms MR is not taker-viable even in the calmer post-ETF regime (the rsi2
maker-artifact lesson, now shown cleanly on honest taker fills). No MR edge.

## 3) TradFi weekend/DOW effect pre vs post ETF — none robust ❌
BTC daily avg return by day-of-week, PRE (2020-2023) vs POST (2024+): some shifts (Tue +0.31%→−0.32%,
Sat +0.09%→−0.01%) but noisy (~130 obs/DOW), no clean "weekend effect emerged" story, and DOW
strategies die on turnover anyway (shown in `calendar-cycle-research.md`). No tradeable effect.

## VERDICT
- **The franchise (vol-targeted majors trend-overlay) HOLDS post-ETF** — regime-robust; that's the
  key takeaway. No new edge appears even when focusing on the relevant regime.
- MR (taker) loses despite 70% win-rate; TradFi calendar effects not robust. Consistent with the
  entire sweep: only risk-managed trend-exposure survives honest scrutiny.
- **Genuinely-orthogonal post-ETF data still untested = ETF net-flows (Farside, free) / Coinbase
  premium / CME basis** — needs a Data fetch (not price-derived). The ONE avenue not yet touched.
  Fits `[[michu-mechanical-pa-no-edge]]`. Repro: `scratchpad/post_etf_research.py`.
