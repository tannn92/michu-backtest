# Pre-registration — RSI divergence reversal (`rsi_divergence`)

**Author:** PM/Quant · **Date:** 2026-07-15 · **Status:** FROZEN before backtest #1

Honest prior (stated up front so a null result is not a surprise and a positive one is not
oversold): mechanical price-action reversal signals have returned NULL repeatedly on this
engine ([[michu-mechanical-pa-no-edge]]); RSI-based mean-reversion (`rsi2_meanrev`) was
shelved as a maker-fill artifact ([[michu-rsi2-maker-candidate]]). RSI divergence is a
*discretionary* indicator; the a-priori expectation is that mechanized auto-entry carries
little-to-no info net of fees. This pre-reg exists to test that honestly, not to hunt.

## Hypothesis
Regular RSI(14) divergence at confirmed price pivots predicts a short-horizon reversal large
enough to clear an R:R=2 bracket net of taker fees, on BTC/ETH perps.

## Signal (frozen)
- Pivots: `structure.find_swings(left=5, right=5)` — causal; a divergence fires ONLY on the
  bar its newest pivot is freshly confirmed (`idx == len(df)-1-right`) → exactly one entry
  per pivot, real 5-bar confirmation lag.
- Regular bullish LONG: last two confirmed lows have `price↓` while `RSI↑`. Bearish mirror.
- Pairing window: `5 ≤ pivot_gap ≤ 60` bars. RSI zone gate OFF in the base run.
- Exit (reversal semantics, NOT mean-reversion): structural SL = pivot ∓ `0.5·ATR14`;
  TP = R:R·(entry−SL) carried on the Signal. No oscillator exit.

## Frozen parameters (base)
`rsi_len=14, swing_left=5, swing_right=5, min_pivot_gap=5, max_pivot_gap=60, rr=2.0,`
`atr_len=14, sl_buffer_atr=0.5, mode="regular", rsi_zone=0 (off), long_only=false.`

## Runs (declared before seeing any result)
1. **NET taker** — fees taker 4.5bps, slip 2bps, funding off. Primary realism.
2. **GROSS zero-fee** — fees 0, slip 0. Measures whether the ENTRY carries directional info
   at all (separates "no edge" from "fees ate it").
3. Universe BTC & ETH; timeframes 15m and 1h. Full available binance history.

## Decision rule (honesty gate, frozen)
- **KILL** if GROSS profit_factor ≈ 1.0 (≤~1.05) → entry is zero-info; fees are irrelevant,
  the signal itself is noise. (This is the expected outcome.)
- **INTERESTING (not deploy)** only if GROSS PF ≥ ~1.15 AND holds on BOTH BTC and ETH AND on
  ≥1 timeframe with num_trades ≥ 30. Then, and only then, proceed to: maker-fill realism
  check, TRAIN/TEST split with param plateau (not spike), and OOS-once.
- Any positive NET result with GROSS ≈ 1.0 = fee/fill artifact → KILL regardless.
- Report always: gross PF, net PF, total_return, max_drawdown, num_trades, win_rate, per
  symbol × timeframe. No cherry-picking the best cell.

---

## VERDICT — KILL (2026-07-15, same day; gate applied as frozen)

Full 2020-01→2026-06, BTC/ETH perp, params as frozen above (one bug-fix during the run:
guard `tp > 0` — a SHORT whose pivot-high sat >50% above entry produced a negative TP and
crashed ETH-1d; that setup is not a real trade, guarded + reran. Does not touch any tunable).

| TF/sym | trades | win% | GROSS PF | net PF | net ret |
|---|---|---|---|---|---|
| 15m BTC | 1664 | 32.2% | 0.94 | 0.82 | −46% |
| 15m ETH | 1784 | 32.6% | 0.96 | 0.88 | −38% |
| 1h BTC | 506 | 32.2% | 0.95 | 0.90 | −10% |
| 1h ETH | 506 | 30.8% | 0.89 | 0.85 | −12% |
| 4h BTC | 132 | 28.8% | 0.81 | 0.79 | −4.3% |
| 4h ETH | 128 | 32.8% | 0.97 | 0.95 | −1.0% |
| 1d BTC | 25 | 24.0% | 0.63 | 0.62 | −1.5% |
| 1d ETH | 20 | 45.0% | 1.64 | 1.62 | +1.4% |

**7 of 8 cells have GROSS PF < 1.0** — the entry is worse than a coin-flip on an R:R=2
bracket even with ZERO fees. Win-rate clusters at ~30-33% vs the 33.3% breakeven for R:R=2:
the mechanized divergence entry carries **no directional information**. Net just digs the hole
deeper (fees/slip on hundreds–thousands of trades).

The one positive cell (**1d ETH, PF 1.64**) FAILS the pre-registered gate on two counts: (i)
n=20 < the 30-trade floor (≈3 trades/yr — a 1-2 winner small-sample fluke; +1.4% total over
6.5yr is economically nil), and (ii) it does NOT hold on the sibling (1d BTC = 0.63). Cherry-
picking it would be exactly the self-deception the pre-reg exists to prevent.

**Conclusion:** mechanical RSI divergence = no auto-edge on BTC/ETH, at any timeframe 15m→1d.
Consistent with the project-wide finding that mechanized discretionary PA is zero-info on
entry ([[michu-mechanical-pa-no-edge]]). → GRAVEYARD. Not a deploy candidate; not worth a
maker-fill or OOS follow-up. Strategy code kept (registered, guarded) for reproducibility.
