# Fear & Greed Index strategy — BTC 2018-2026 (PM autonomous, 2026-07-06)

Crypto Fear & Greed Index (alternative.me, daily 2018-02→2026-07, ~8yr — testable, unlike halving).
Faithful `pos_{t-1}×ret_t − fee|Δpos|` backtest (5bps/side) on BTC daily.

## Endogeneity check (READ FIRST)
**corr(F&G, trailing-14d BTC return) = 0.56** → F&G strongly TRACKS recent price (its documented
components are ~50% price/volatility/momentum). So "F&G signal" is **partly a repackaged price/trend
signal, not orthogonal sentiment.** Keep this in mind for every result below.

## Full period (2018-2026) vs BUY&HOLD (+585%, DD 76.6%, Sharpe 0.68)
| strategy | ret | DD | Sharpe | verdict |
|---|--:|--:|--:|---|
| contrarian long fng<25 | +62% | 55% | 0.35 | ❌ loses to hold |
| contrarian long fng<45 | −58% | 80% | 0.04 | ❌ terrible |
| **momentum long fng>55** | **+1396%** | **37%** | **1.07** | looks great (but see OOS) |
| momentum long fng>65 | +1137% | 24% | 1.10 | looks great (but see OOS) |
| hysteresis buy≤25/sell≥75 | −33% | 78% | 0.19 | ❌ loses |

- **Contrarian ("buy fear, sell greed") FAILS** — every variant loses badly to hold. Fear persists
  through crashes; buying it and sitting out greed misses the bull runs. The folk wisdom does NOT
  work mechanically for BTC.
- **Momentum ("ride greed") looks strong full-period** — but that's suspicious (endogenous + in-sample).

## OOS split (the honesty test) — "momentum long fng>50"
| period | strat ret | strat Sharpe | HOLD ret | HOLD Sharpe |
|---|--:|--:|--:|--:|
| IS 2018-22H1 | +507% | 1.14 | +245% | 0.76 |
| **OOS 2022H2-26** | **+75%** | **0.60** | **+99%** | **0.59** |

- **The momentum-F&G "edge" is largely IN-SAMPLE (the 2018-2021 bull).** OOS 2022H2-26 it **LAGGED
  hold on return (+75% vs +99%)** and merely TIED on Sharpe (0.60 vs 0.59). It retained SOME
  drawdown-reduction OOS (40.8% vs 53%) — but that's the same benefit any trend filter gives.

## VERDICT
- **Contrarian F&G: no edge (loses to hold).** Momentum F&G: **no demonstrated ORTHOGONAL edge** —
  full-period outperformance is in-sample + F&G is endogenous to price (corr 0.56), so "ride greed"
  is **trend-following in disguise**, and a NOISIER one (OOS it lagged hold; #014's SMA200 overlay is
  cleaner). The only OOS-surviving benefit = modest drawdown-reduction, which #014 already delivers.
- **F&G adds nothing over price-based trend-exposure.** Consistent with the project verdict: the one
  robust edge is risk-managed trend-exposure (#014/franchise); sentiment/calendar/PA add no free alpha.
- Fits `[[michu-mechanical-pa-no-edge]]`. Repro: `scratchpad/fng_research.py` + `fng.parquet`.
