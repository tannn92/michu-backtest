# Volatility-targeting on the #014 trend-overlay franchise (PM, 2026-07-06)

The FIRST addition in today's research sweep that genuinely IMPROVES the one edge. Vol-targeting
is not new alpha — it's better risk-sizing — but it's a known-robust technique for trend-following
and it holds here. Scale long-weight = `target_vol / realized_vol_30d` (causal, trailing), capped.
**cap=1.0 = de-risk-ONLY (michu 1x mandate → deployable, never levers up); cap>1 = needs leverage.**
Faithful `pos_{t-1}×ret_t − fee|Δw|` (5bps/side). NOT a fitted return-predictor → low overfit risk.

## Single-asset (2021-2026)
| variant | BTC ret/DD/Sharpe | ETH ret/DD/Sharpe |
|---|---|---|
| buy&hold | +115% / 77% / 0.53 | +144% / 79% / 0.60 |
| plain overlay #014 | +134% / 64% / 0.58 | +675% / 58% / 0.93 |
| **voltarget tv=0.4 cap=1x** | +118% / **44%** / 0.62 | +334% / **23%** / **1.00** |

Mechanism confirmed: realized vol drops toward target (BTC 42%→30%, ETH 58%→32%). DD cut hard,
Sharpe up, return traded off (tunable via target_vol).

## Majors EW basket (BTC/ETH/SOL/BNB/XRP), 2021-2026 — the flagship
| variant | ret | DD | Sharpe | realVol |
|---|--:|--:|--:|--:|
| EW hold | +1382% | 79% | 1.05 | 71% |
| EW overlay (plain) | +840% | 51.5% | 1.08 | 49% |
| **EW voltarget tv=0.3 cap=1x** | +430% | **32.7%** | **1.25** | 27% |
| EW voltarget tv=0.5 cap=1x | +666% | 43.2% | 1.18 | 37% |

Monotone across the target_vol grid (0.3/0.4/0.5/0.6) = robust, not a cherry-picked spike.

## OOS split (basket, voltarget tv=0.4 cap=1x) — robust in BOTH sub-periods
| period | HOLD Sh/DD | OVERLAY Sh/DD | VOLTARGET Sh/DD |
|---|---|---|---|
| 2021-2023 (IS) | 1.36 / 79% | 1.33 / 51% | **1.49 / 39%** |
| OOS 2024-2026 | 0.56 / 62% | 0.65 / 32% | **0.91 / 29.5%** (ret +81% vs hold +49%) |

Vol-targeting lifts Sharpe and cuts DD in BOTH IS and OOS; OOS it even beat hold on RETURN
(de-risking in the recent high-vol chop paid off). Not an in-sample artifact.

## VERDICT
- ✅ **Vol-targeting is a REAL, robust refinement of the #014 franchise** — consistently lifts Sharpe
  (basket 1.08→1.25; IS 1.33→1.49; OOS 0.65→0.91) and cuts DD (basket 51%→33-43%; ETH 58%→23%), across
  a monotone target_vol grid and across IS/OOS. **cap=1x = on-mandate (no leverage, de-risk-only) =
  deployable.** cap=1.5x adds little → leverage NOT needed.
- **Recommended franchise vehicle evolves: a VOL-TARGETED majors trend-overlay basket** (cap 1x,
  target_vol ≈ 0.3-0.4) → Sharpe ~1.2-1.5, DD ~30-40% vs hold Sharpe ~1.05 / DD ~79%. Still
  risk-managed-beta (not alpha; lags in raging bull), but a materially better risk profile than
  plain #014 or hold.
- **To deploy:** implement vol-scaled weights in `TrendOverlayPortfolio.decide()` (weight =
  target_weight × clip(target_vol/realized_vol, 0, 1)) + QA re-gate + funding on perp. Same gate as
  #014 (mainnet OFF, ≥3mo forward-paper, user online).

## ⚠️ PRODUCTION-ENGINE VALIDATION (2026-07-06, Core-implemented + PM-reproduced) — the FAITHFUL numbers
The tables above are the idealized **pandas probe** (rebalances every bar, no band). Implemented in the
production engine (`TrendOverlayPortfolio` vol-scaled weights + `PortfolioBarEngine`, rebalance-band 20%,
taker 4.5 + slippage 2 = 6.5bps/side, next-bar fills) on the majors basket 2021-01→2026-06:

| variant | total_return | maxDD | Sharpe |
|---|--:|--:|--:|
| plain overlay (target_vol None) | +412% | 50.4% | 0.840 |
| **voltarget-0.4 (cap 1x)** | +191% | **27.0%** | **0.892** |

**Honest correction:** in the production engine the win is a **~halved drawdown (50.4%→27.0%)** for a
**MODEST Sharpe uplift (+0.05, 0.840→0.892)** — NOT the Sharpe 1.08→1.25 the pandas probe suggested
(the probe overstated it; sim-vs-production gap, cf. `[[michu-xsmomentum-sim-artifact]]`). Still a
worthwhile refinement for a no-blow-up mandate (DD halved, on-mandate 1x), but do NOT sell the Sharpe.
Code: `hlbot/strategies/trend_overlay.py` (`target_vol/vol_lookback/vol_cap`, default OFF = byte-identical),
`configs/trend_overlay_voltarget.yaml`, `tests/test_trend_overlay_voltarget.py` (8 green). Full QA re-gate
still required before any deploy (same #014 gate; mainnet OFF).

Extends `[[michu-trend-overlay-pass]]`. Repro: `scratchpad/voltarget_research.py` (probe) + the config above (engine).
