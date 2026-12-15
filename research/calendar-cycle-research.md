# Calendar / cycle strategies — halving, presidential, seasonality (PM autonomous, 2026-07-06)

User asked to self-research a few cycle strategies (BTC halving, US presidential, seasonality).
Data: BTC daily **2017-08 → 2026-07** (fetched from Binance for more cycles; local starts 2020).
Faithful vectorized backtest (`pos_{t-1} × ret_t − fee|Δpos|`, 5bps/side) — low sim-artifact
class (same as trend-overlay research). **HONESTY HEADLINE: 4-year cycles have n≈2-3 in ALL of
BTC history → untestable; seasonality has more obs but must survive OOS.**

## 1) Halving cycle — striking narrative, but n=2-3 = UNTESTABLE
Post-halving phase profile (pooled over the ~2.5 cycles in data: 2016-tail, 2020, 2024):
| phase post-halving | cum ret | mean daily | %pos |
|---|--:|--:|--:|
| 0-6mo | +88.8% | +0.21% | .53 |
| **6-12mo** | **+360%** | +0.49% | .53 |
| **12-18mo** | **+314%** | +0.37% | .53 |
| **18-24mo (top/crash)** | **−81.7%** | −0.24% | .48 |
| 24-48mo | +123% | +0.11% | .50 |

Rule "long 6-18mo post-halving, else flat" (pre-registered from crypto lore, not fit):
- **strategy +2128% / maxDD 53% / Sharpe 1.10** vs **hold +1374% / DD 83% / Sharpe 0.79**.
- Looks great — beats hold AND lower DD. **BUT: only 2 completed post-halving windows (2020, 2024)
  + the 2017 tail = n≈2-3. You CANNOT distinguish a real 4yr cycle from "BTC happened to moon in
  2017 & 2021 ~1yr after halvings."** Pure overfit risk; one regime break kills it. The 2024 cycle
  (2025-26 has been WEAK, not parabolic) may already be breaking the pattern.
- **Key insight: this is just TREND-FOLLOWING on a calendar.** "Long the up-leg, flat the crash" is
  exactly what #014 trend-overlay does REACTIVELY from price — without the n=3 fragility of betting
  the cycle repeats on schedule. The halving edge (to the extent real) is subsumed by #014.

## 2) US presidential cycle — CONFOUNDED with halving, not separable
Elections 2016/2020/2024 ~coincide with halvings (2016-07, 2020-05, 2024-04). In crypto the 4yr
presidential cycle and the halving cycle are the **same 4yr signal** with n=2-3 → cannot be
separated or tested. No independent analysis possible with crypto data.

## 3) Monthly seasonality — FAILS OUT-OF-SAMPLE (the honest kill)
Avg daily return by month (BTC 2017-26): Oct best (+0.54%, "Uptober"), Jul +0.36%, Apr +0.33%;
worst Jun −0.18%, Aug −0.08%, Sep −0.05%.
- Learned "good months" on **2017-2022** → applied **OOS 2023-2026**:
  **seasonal strat OOS +121% / Sharpe 0.79 vs just-HOLD +282% / Sharpe 1.05.**
- **Seasonality UNDERPERFORMED buy&hold out-of-sample.** In-sample-good months did not persist →
  classic overfit. **No robust monthly edge.** (12-month multiple-testing also inflates any "best month".)

## 4) Day-of-week — killed by turnover/fees
DOW means: Mon +0.42%, Wed +0.41%, Fri +0.25%, Thu −0.25%. "Long good DOWs" = **−51% vs hold +1374%**
(1853 flips → fee bleed + misses the trend). No edge.

## VERDICT
- **Halving/presidential (4yr cycles): untestable (n=2-3), overfit-prone; the tradeable part is just
  trend-following, which #014 already does more robustly (price-reactive, no calendar bet).** Do NOT
  deploy a fixed-calendar cycle bet on 3 observations.
- **Seasonality (monthly): fails OOS. Day-of-week: no edge.**
- Consistent with the project verdict: no free calendar alpha. The ONE robust thing remains
  risk-managed trend-exposure (#014 / the franchise). Fits `[[michu-mechanical-pa-no-edge]]`.

Repro: `scratchpad/calendar_research.py` + `btc_daily_2017.parquet` (Binance fetch).
To test halving with n=3 properly would need clean 2013+ BTC daily (Data fetch) — and even n=3
is statistically far too few. Not recommended as a research priority.
