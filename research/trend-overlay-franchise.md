# Trend-overlay FRANCHISE — does #014 generalize? (PM, 2026-07-06)

**Question:** #014 (SMA200 daily long/flat overlay, validated on 1-coin ETH as a
drawdown-reducer) — does its value generalize across the crypto universe and as a
diversified basket? Built strictly on the PRODUCTION engine (`run_from_config` per-coin;
`trend_overlay_portfolio` + `PortfolioBarEngine` for baskets). Window 2022-01→2026-06
(bear-2022 + recovery/bull-2023-24 + down-2025-26). Fees 4.5bps taker + 2bps slippage in.

## Pass 1 — per-coin overlay vs Buy&Hold (43 coins)
- **DD-reduction GENERALIZES: 42/43 coins (97.7%)** overlay maxDD < B&H maxDD; median DD
  cut **+14.6 points** (overlay median DD 74.8% vs B&H 94.8%). Overlay beat hold return on
  86% of coins (but this window is bear-heavy: B&H median −84%).
- **Honest caveat:** it's LOSS-MITIGATION, not alpha. Median overlay return still −47%
  (turns −84% into −47%); single-coin overlay DD still ~72-75% (too high to trade one coin).
  Only ~11/43 net-positive (the coins with real uptrends: BTC/INJ/SOL/SUI/PEPE/ETH…).
  Survivorship: today's survivors flatter B&H → the overlay's relative protection is even
  bigger in reality (conservative).

## Pass 2 — TRUE EW rebalanced BASKET (production PortfolioBarEngine) vs EW-hold
| basket | overlay ret | overlay maxDD | Sharpe | MAR | EW-hold ret | hold maxDD |
|---|--:|--:|--:|--:|--:|--:|
| majors(5) | +114.5% | **32.9%** | 0.63 | 3.48 | +7.5% | 72.2% |
| top10(10) | +31.3% | 44.5% | 0.33 | 0.70 | −42.0% | 72.4% |
| full-hist(29) | −4.8% | 55.3% | 0.13 | −0.09 | −72.0% | 78.8% |

- **Diversification cuts portfolio DD hard**: single-coin overlay DD 74.8% → majors-basket
  overlay **32.9%**. Both forces real (diversification + trend-exit).
- **But return is regime/selection-driven, NOT breadth-alpha**: broadening majors→top10→29
  collapses return (+114%→+31%→−5%) and raises DD. The positive return concentrates in the
  few majors that actually trended up; the broad alt basket just "loses less."

## Pass 3 — REGIME SPLIT (majors basket, one continuous run, sliced) — the decisive test
| regime | overlay ret | DD | hold ret | DD | edge |
|---|--:|--:|--:|--:|--:|
| bear 2022 | −23.5% | **23.6%** | −72.1% | 72.2% | **+48.6pt** |
| recovery+bull 2023-24 | +194% | 32.9% | **+567%** | 27.2% | **−373pt** |
| bull-leg 23Q4-24Q1 | +162% | 12% | +187% | 14% | −26pt |
| recent 2025-26H1 | −9.7% | **30.0%** | −44.2% | 61.7% | **+34.5pt** |
| FULL | +110% | 32.9% | +7.4% | 72.2% | +103pt |

- **Textbook TSMOM signature**: wins big in bear (cuts DD ~half every down-regime), **lags
  badly in bull** (2023-24: +194% vs hold +567%; lags even a clean bull-leg by 26pt due to
  late entry + whipsaw). The full-window "+110% vs +7%" is a **bear-bookended-window
  artifact**, not alpha.

## VERDICT
- ✅ **CONFIRMED & EXTENDED (the right way):** the majors trend-overlay BASKET is a robust
  **drawdown-reducer / bear-protector** — cuts portfolio DD from ~72% (hold) to ~33% and cuts
  DD in EVERY down-regime. Generalizes #014 from 1-coin ETH to a majors basket.
- ❌ **NOT alpha, NOT return-beating:** it LAGS buy&hold in bull markets. Must be sold as
  "risk-managed long-crypto beta / defensive overlay" (give up bull upside for ~half the
  drawdown), NOT as market-beating. Exactly matches #014's honesty-gated claim.
- **Deployability:** same gate as #014 (research-validated, NOT live; mainnet OFF). This is a
  franchise EXTENSION of the one validated edge, not a new alpha source. Best config = majors
  basket (dilutes into dead alts if broadened).

**Repro:** `scratchpad/{franchise_test,pass2_basket,pass3_regime}.py` (drive prod engine).
Related: `[[michu-trend-overlay-pass]]`, `[[michu-3mo-clock-started]]`, `[[michu-mechanical-pa-no-edge]]`.
