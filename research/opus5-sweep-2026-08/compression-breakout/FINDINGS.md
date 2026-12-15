# Range-compression → breakout (owner hypothesis) — VERDICT: KILL

*Opus5 subagent 2026-08-26 (PM saved the report — subagent guardrail). Pre-reg:
`PREREG.txt` frozen before backtest #1. Evidence: `log_01..05*.txt`, `grid_A.csv`,
`grid_exits.csv`, `grid_short.csv`, `overlap.csv`, `trades_A_long_annotated.csv`,
`entry_timing_vs_franchise.csv`. BTC/ETH/SOL/BNB/XRP daily 2020→2026-08, TRAIN
2020-23 / TEST 2024+ run once, costs 6.5bps/side, look-ahead probe + buy&hold exact
reconciliation both passed.*

## The owner's physics is RIGHT; the trading inference is WRONG

1. **Compression DOES precede expansion**: |5d return| after a ≥10-day compression
   episode = **1.48×** baseline (122 episodes). The observation is real.
2. **But the expansion is SYMMETRIC — no direction**: signed mean return after
   compression is BELOW baseline at every horizon (h=20: +0.95% vs +5.04%; P(up)
   0.39-0.49 vs 0.51-0.55). "Bigger moves both ways" is not catchable by a
   directional breakout entry after costs — exactly the pre-declared kill scenario.
3. **The compression gate actively selects WORSE breakouts**: gated breakout forward
   returns trail ungated at every horizon (−2.6pp at 5d widening to −36.3pp at 60d).
   Plain breakouts include continuation-breakouts inside running trends — the
   trend-following premium — which the gate filters OUT.

## Ablation (NET, portfolio 2020→2026)

| | total ret | MAR | bps per exposed day |
|---|---|---|---|
| A gated breakout (hypothesis) | +110% | 0.26 | +20.4 |
| B plain Donchian (no gate) | +3,716% | 1.61 | +39.7 |
| C SMA200 franchise (live) | +1,678% | 1.05 | +29.2 |
| D buy & hold | +4,846% | 1.00 | — |

A loses to B in **0/54 grid cells** on FULL and TRAIN (anti-plateau; the 10 TEST
"wins" all have TRAIN d_MAR −1.6..−2.3 = noise). Exposure-normalized, A produces less
than HALF of B per day at risk — the gate is a negative-value filter.

## Redundancy with the live franchise (decisive)

- Position overlap A∩C = **79.8%** (bar was <60%). Layering A on C: MAR −0.4% FULL,
  **−17.6% TEST** (bar was ≥+15%).
- **97.6% of A's lifetime P&L comes from entries where the franchise was ALREADY long.**
  The only informative group (franchise FLAT at entry, closed trades, n=29) totals
  **−30.3pp** with 24% win rate.
- **The owner's own canonical example** (BTC 29-day 62-67k range → 81k, Aug 2026):
  verified in data — and the SMA200 franchise flipped long the SAME bar (2026-08-19),
  filling at the SAME next-open price as the breakout entry. Zero days of lead. The
  most vivid, still-open, most-recent event is exactly the availability-bias case;
  across all 75 events the picture inverts.

## Honest caveats carried with the verdict

- 96% of A's P&L sits in 2 trades (both Oct-2020) → effective n≈2 for any PROFIT
  claim; the KILL rests on the relative A-vs-B comparison (same engine/data) and the
  n=122/146 event studies, not on A's profit estimate.
- One genuine seed in the rubble: the compression gate DOES carry information on the
  SHORT side (gated breakdowns continue lower, t=−2.35; gate beats no-gate by 60-80pp)
  — but gated shorts still net ≈0 and TEST-negative at all 3 N. Smells of bear-2022
  regime. Recorded, not pursued.
- Bespoke sim, not the production engine — acceptable for a KILL (two anti-bug layers
  passed); any resurrection attempt must cross-check on `run_from_config`.
- 95 configurations scored, 1 post-hoc decision (4h read as native horizon,
  secondary-only), 0 primary redefinitions, 0 re-optimizations.

## Conclusion

"Sideways for a long time, then explodes" is true physics and ALREADY MONETIZED by
what runs live: the aggressive leg after a range resolves upward is precisely when
price crosses SMA200, and empirically the franchise catches it the same bar. The
compression gate adds nothing and subtracts much. KILL; no production-engine campaign.
If anyone pursues "breakout" further, the object is plain Donchian (B) — which is
trend-following, i.e. very likely REDUNDANT-WITH-FRANCHISE (untested here).
