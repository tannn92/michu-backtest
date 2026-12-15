# PRE-REGISTRATION — VN30F1M overnight bear-regime gate
Frozen 2026-07-03 BEFORE running any gated backtest. No tuning after this point.

## Base strategy (fixed, from Campaign 2)
At daily close t (ATC 14:30): if cc[t]=close[t]/close[t-1]-1 > 0 (prior session up) -> LONG
overnight (buy ATC close[t], sell next ATO open[t+1]); else flat. Cost 2bps RT net on traded days.

## PRE-REGISTERED GATE (single rule, chosen a priori, NOT tuned)
PRIMARY: add condition "close[t] >= SMA50(close)[t]" (50-day simple MA of daily close, computed
through close t, no lookahead). Trade the overnight ONLY when BOTH (up-day) AND (close>=SMA50).
Otherwise flat. Rationale: standard trend filter; 50d is the conventional medium-trend window;
picked before seeing results.

## Pre-registered EVALUATION
- Report gated vs ungated side-by-side: bps/day (per calendar day, flat=0), Sharpe, maxDD,
  and the 2022 bear-year P&L specifically, on IS and OOS.
- SUCCESS = gate removes/greatly reduces the 2022 loss WITHOUT cutting OOS Sharpe below ungated.
- Pre-registered SENSITIVITY band (report all, do not pick best): SMA in {30,50,100}.
- Pre-registered ALTERNATIVE gate (robustness, report alongside): "trailing 20d return > 0".
- Honesty: state added DoF (1 gate + threshold), and whether it generalizes or curve-fits 2022
  (judge by: does it help in NON-2022 down periods too, and is the SMA band stable?).
