# Strategy research — EMA-cross + RSI filter (SESSION-001)

Owner: PM/Quant. Status: design (impl waits on Core's `Strategy` ABC + `Context`).
Target: intraday/scalp, BTC+ETH, base **1m**, signal evaluated on bar close.

## Hypothesis / edge
Scalp the **short-term trend** while avoiding chop and exhaustion:
- Trend direction from a **fast/slow EMA cross** (momentum persistence on 1m exists but is
  noisy → needs a filter).
- **RSI** as a two-sided filter: don't long into overbought, don't short into oversold;
  require momentum confirmation, not mean-reversion (we trade *with* the cross).

This is a deliberately simple, well-understood baseline to validate the **whole pipeline**
(data → engine → strategy → sim fills → metrics) honestly before adding alpha.

## Rules v0 (parameters → config, tunable)
Indicators on the `ctx.history(symbol)` DataFrame (pandas-ta):
- `ema_fast = EMA(close, 9)`, `ema_slow = EMA(close, 21)`
- `rsi = RSI(close, 14)`

Signal on each closed bar:
- **LONG** when `ema_fast > ema_slow` (uptrend) AND `rsi` crosses up through 50 (and `< 70`,
  not overbought). `strength = clip((rsi-50)/20, 0, 1)`.
- **SHORT** when `ema_fast < ema_slow` AND `rsi` crosses down through 50 (and `> 30`).
  `strength = clip((50-rsi)/20, 0, 1)`.
- **FLAT/exit** when the EMA relationship flips against the position (cross back), or
  RSI hits the opposite extreme. SL/TP from config (`stop_loss_pct`/`take_profit_pct`)
  are enforced by the broker intrabar (decision #013) — strategy stays pure-decision.
- **Warm-up:** if `len(history) < max(21, 14)+1` → return FLAT (decision #011).

## Why these defaults
- 9/21 EMA = common fast scalp pair; responsive without 1-bar noise of e.g. 5/8.
- RSI-50 cross = momentum confirmation aligned with the trend filter (not counter-trend).
- All thresholds go to `configs` so the backtest can sweep them (walk-forward, watch
  overfit — keep the param count low; 4 knobs max for v0).

## Validation plan (once SimBroker + backtest land)
1. Run on 6–12 months Binance 1m BTC + ETH (warm-up bars prefixed by Data loader).
2. Report Sharpe, max drawdown, win rate, profit factor, expectancy, trade count, avg
   hold. Sanity: trade count not absurd (fees would dominate), no look-ahead.
3. Walk-forward split (train/test windows) before trusting any param set.
4. Cross-check on Hyperliquid recent candles (true venue) before paper.

## Open / later
- Multi-timeframe confirm (e.g. 5m trend gate) — deferred with multi-TF (#011).
- Funding-aware bias once Data ships HL funding series (#013).
- A second baseline (breakout / Donchian) for comparison — TASK-006 follow-up.
