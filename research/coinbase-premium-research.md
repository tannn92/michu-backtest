# Coinbase premium — orthogonal flow signal (PM, 2026-07-06)

The one genuinely orthogonal (non-price-transform) avenue reachable free. premium = Coinbase(BTC-USD)
/ Binance(BTC-USDT) − 1 = US-spot demand pressure proxy. (Farside ETF-flow scrape BLOCKED 403 →
needs Data to set up a real fetch; deferred.) Data 2023-01→2026-07 (Coinbase API). Faithful pos*ret-fee.

## The real signal test — does premium PREDICT forward returns?
corr(premium_7dMA, forward-5d BTC return): ALL +0.161, **PRE-ETF +0.162, POST-ETF +0.132**.
→ Weak but POSITIVE and CONSISTENT across pre AND post ETF — a genuine *leading* signal (unlike F&G,
which was contemporaneous/endogenous). First orthogonal thing in the sweep with forward predictive power.

## Backtests (long/flat, vs hold)
| | PRE-ETF 2023 (hold Sh 2.48) | POST-ETF 24+ (hold Sh 0.49) |
|---|---|---|
| long prem_ma>0 (fixed, no fit) | +101% / Sh 1.89 | **+93% / DD 20% / Sh 1.03** |
| long prem_ma>median | +163% / Sh 2.72 | **+164% / DD 21% / Sh 1.49** |
| trend-overlay SMA200 | +43% / Sh 1.53 | +39% / Sh 0.55 |
| overlay AND prem_ma>0 | +53% / **DD 8.7%** / Sh 1.93 | +61% / DD 20% / Sh 0.84 |

Post-ETF, premium timing beats hold AND the trend-overlay; the overlay∧premium combo has the LOWEST
drawdowns (a natural flow-filter on the franchise).

## HONESTY CHECKS (temper the excitement — this is a LEAD, not a validated edge)
- **Partly momentum in disguise:** corr(premium, TRAILING-5d ret)=+0.32 > corr(FORWARD-5d)=+0.13.
  Premium rises AFTER price rises; only a modest genuine forward component beyond momentum.
- **Fragile / no plateau:** the edge lives at SHORT MA only — prem_MA3>0 Sh 1.18, MA7 1.17, but
  **MA14 0.39 and MA21 0.40 (WORSE than hold)**. A robust signal shows a plateau; this spikes at
  3-7d then collapses → short-horizon, possibly overfit.
- **USDT/USD basis contamination:** Binance quote is USDT, Coinbase USD → the spread carries USDT/USD
  basis (stablecoin risk-off), not pure BTC demand. Signal mechanism is muddier than "US demand."
- Single asset (BTC), ~2.5yr, multiple thresholds/windows tried (forking paths).

## VERDICT
**The most promising orthogonal lead of the entire sweep** — genuine (weak) forward-predictive power
that persists post-ETF, strong post-ETF timing (Sh ~1.0-1.5 vs hold 0.49), and a natural low-DD combo
with the franchise. **BUT NOT validated:** partly momentum, fragile short-MA-only, USDT-contaminated,
thin. **Recommended next = a PROPER pre-registered campaign** (clean the USDT basis via a same-quote
premium; cross-check ETH; walk-forward OOS; engine-validate; test as a flow-FILTER on the vol-targeted
franchise, not standalone). Do NOT oversell on this probe. Everything else in the sweep is dead;
this is the one worth a real campaign. Repro: `scratchpad/premium_research.py` + `coinbase_btc.parquet`.
