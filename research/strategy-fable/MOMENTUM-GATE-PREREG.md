# PRE-REGISTRATION — MN momentum crash-guard gate
Frozen 2026-07-04 BEFORE running any gated backtest. No tuning to 2026 after this point.

## Base strategy (fixed)
MN cross-sectional momentum, lb7 skip7 rebal7, long top / short bottom tercile, maker 1.5bps.

## PRE-REGISTERED PRIMARY gate (literature-standard: vol-scaling; Barroso & Santa-Clara / Daniel-Moskowitz)
Scale daily exposure w_t = clip( TARGET / sigma_hat_t , 0 , 1.5 ), where sigma_hat_t = annualized
stdev of the strategy's OWN daily P&L over the trailing 30 days (lagged 1 day, past-only).
TARGET = 0.50 (50% annualized vol target) — round number chosen a priori (~half historical strat vol),
NOT tuned. Rationale: momentum crashes are high-vol episodes; scaling down in high-vol sidesteps them.

## PRE-REGISTERED SECONDARY gate (mechanism-targeted: dispersion)
Trade full size only when lagged 30d cross-sectional dispersion >= its own trailing 252d MEDIAN;
else HALF size. Rationale: momentum profit scales with dispersion (established in f18).

## Pre-registered EVALUATION
- Report ungated vs each gate: by YEAR (Sharpe + annNet), and IS(<2024)/OOS(>=2024).
- SUCCESS = gate lifts the crash years (2022, 2026) toward >=0 WITHOUT cutting good-year (2024-25)
  Sharpe by more than ~15%. 
- Report added DoF honestly (vol-scaling adds 1 param TARGET; dispersion adds median-window + size).
- Sensitivity band: TARGET in {0.40,0.50,0.60}; dispersion median-window {180,252,365}. Report all.
- Do NOT pick the best after the fact; the PRIMARY is TARGET=0.50 vol-scaling, decided now.
