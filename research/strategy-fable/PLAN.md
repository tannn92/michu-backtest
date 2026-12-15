# Strategy-Fable Autonomous Research Campaign — Plan

Date: 2026-07-03. Maker assumption: 1.5 bps/side crypto (variant: -0.5 bps rebate), VN 0.15%/side + 0.1% sell tax.
Priority: crypto (BTC/ETH) → VN stocks. US skipped.

## Ruled out by prior work (do NOT re-derive)
- Mechanical price-action (Brooks/Volman/Wyckoff) — zero-info entries.
- RSI(2) maker mean-reversion — maker-fill artifact (adverse selection).
- SMA200 overlay — known, index-level DD reducer only.

## Idea queue (priority order)
### Crypto
1. **Funding-extreme carry/contrarian** — funding rate as signal: extreme funding → positioning crowded.
   Test both carry (hold against funding to collect) and contrarian direction. 8h/daily horizon, maker entries.
2. **ETH/BTC relative-value** — z-score mean-reversion AND momentum of the ratio; dollar-neutral two-leg.
3. **Seasonality** — time-of-day, day-of-week, weekend, pre/post-funding-timestamp drift (00/08/16 UTC).
4. **Vol-compression breakout-RETEST** (maker-native: limit at broken level after breakout, not chase).
5. **Low-vol regime range-fade / grid with inventory cap** — honest fill bracket [touch, penetration].
6. **Funding + price-stall interaction** — crowded longs that stop making highs → short.
### VN
7. **Cross-sectional momentum & short-term reversal** — 26 syms daily since 2009, long-only, 0.4% roundtrip.
8. **VN session effects** — overnight vs intraday, day-of-week, month-turn (daily since 2009; intraday 2.8y).
9. **VN low-vol / 52wk-high cross-sectional variants** if #7 shows life.

## Honesty controls (all mandatory)
- Decisions on closed bars only; fills from next bar onward.
- Maker fill: OPTIMISTIC = touch; CONSERVATIVE = penetration ≥ pen (bps or ATR-frac) beyond limit. Report BOTH.
  Edge existing only under touch = MAKER-FILL ARTIFACT → labeled, not counted.
- Market-style exits (time stop, stop-loss) charged TAKER 4.5 bps + 1 bps slippage, not maker.
- Drift-matched random-entry benchmark (same sym/period/direction/duration), ≥1000 draws, strategy must beat p95.
- IS = 2020-01→2024-06, OOS = 2024-07→2026-06 (crypto). VN daily: IS 2009→2021, OOS 2022→2026.
- n≥30 per cell; gross AND net; funding P&L included for perp holds.
