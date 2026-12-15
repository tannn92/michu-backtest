# Live-config study: vol-target threshold + band robustness — RECOMMENDATION

*Fable fork 2026-08-26 (PM saved). Evidence: `config_study.py`, `q1_blocked.csv`,
`q2_band.csv`, `out_run.txt`. BTC+ETH 50/50 daily 2021→2026-08, real Binance funding
(HL ≈2× richer → threshold conservatively safe), costs 6.5bps/side, weight-drift
modeled (mid-run bug caught & fixed: fixed-weights version never touched the band —
three identical Q2 rows exposed it).*

## THE RULE: enable `target_vol: 0.4` when equity ≥ $2,000 — below that keep fixed-f

Q1 — with vol-targeting ON (certified params tv=0.4/lb=30/cap=1.0), fraction of
rebalance orders below HL's $10 min (silently rejected) by starting equity:

| equity | %orders blocked | %DE-RISK orders blocked |
|--:|--:|--:|
| $200 (today) | **96.5%** | **96.9%** |
| $500 | 53.9% | 59.8% |
| $1,000 | 17.1% | 25.2% |
| $1,500 | 3.8% | 5.7% |
| **$2,000** | **1.1% ✓** | 0.0% |

The danger is exactly the feared one: at small equity the blocked orders are mostly
the **DE-RISK sells** (vol spikes → must trim) — the risk control dies silently.
Below the threshold the feature does not do its job → do not enable.

Value when affordable: maxDD **−11.5% → −5.7% (halved)**, Sharpe flat (0.60↔0.60),
CAGR 5.2%→3.3% (return traded for DD — matches the certified majors narrative).

Q2 — rebalance band {10, 20, 30}%: Sharpe 0.61/0.60/0.62, maxDD −10.5/−11.5/−10.3 —
flat plateau, noise-level differences. The live 20% is fine.

## Ops note (for the future config change)

When account equity reaches **$2,000**: add to `configs/trend_overlay_live_mainnet.yaml`
under strategy.params → `target_vol: 0.4`, `vol_lookback: 30`, `vol_cap: 1.0`, then
Risk re-gate + restart. Until then: no change.

Caveat: vectorized daily sim, not the production engine — acceptable for config
robustness on the already-validated vehicle (not new-alpha discovery).
