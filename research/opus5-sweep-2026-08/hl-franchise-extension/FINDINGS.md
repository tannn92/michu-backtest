# Franchise extension to HL universe — VERDICT: STAY-ETH (precisely: stay-MAJORS)

*Fable fork 2026-08-26 (PM saved the report — subagent guardrail). Pre-reg `PREREG.md`
frozen first; 18 declared runs, TEST run once. Evidence: `ext_study.py`,
`out/results.csv`. Panel: survivorship-free 684-perp klines (reused from listing-drift),
PIT top-N by ADV, HL-listable filter (174/684 bases), funding coverage 93.4% of
held days, costs 6.5bps/side + 20% rebalance band.*

## Verdict table (TEST 2024→2026-08, NET incl. funding)

| Book | Sharpe | Ann ret | maxDD | 2025 | 2026 YTD |
|---|--:|--:|--:|--:|--:|
| ETH-only (live rule) | 0.49 | +12.6% | −39% | −4.8% | +8.2% |
| BTC+ETH 50/50 | 0.58 | +15.9% | **−30%** | −10.7% | +10.6% |
| **Majors-5 EW** | **0.62** | **+17.8%** | −34% | −11.1% | +8.1% |
| Best of 12 broad-universe cells | 0.39 | +6.8% | −57% | −31% | |
| Alts-only (leave-one-out) | −0.38 | −22.6% | −66% | −43% | |

Primary cell (N20 inverse-vol) TEST: Sharpe −0.31, −18.7%/yr, DD −63% → fails both
frozen bars; "≥ ETH-only" true in **0/6** cells. No production-engine campaign for the
broad extension.

## Structural conclusions

1. **Per-coin long/FLAT trend does NOT sidestep the alt-bear** — it buys every failed
   alt uptrend (2025: broad cells −26…−51% vs majors −5…−11%). This is the long/flat
   form of the same temporal weakness that killed xs-momentum's L/S form.
2. **Classic TRAIN mirage**: all 12 broad cells look fine in TRAIN (alt-bull
   regime-confound, same as lead-lag/carry found), all collapse below ETH-only in TEST.
   Leave-one-out: ALL value lives in the majors; breadth beyond them is toxic.
   Age≥365d doesn't save it (age>120d is moot by construction — SMA200 warmup already
   forces age ≥200d, declared in PREREG).
3. **The one OOS-fresh actionable reconfirmation**: same rule, **majors-5 ≥ ETH-only**
   (Sharpe 0.62 vs 0.49) and **BTC+ETH 50/50 has the best DD (−30%)**. Not a new
   discovery — #014 was validated on majors, ETH-only was a deploy choice — but a fresh
   OOS blessing that IF the live book is ever widened, the sanctioned direction is
   BTC+ETH or majors-5 (config + Risk re-gate only, no new research needed). Broad-alt:
   dead.

Caveats: Binance price/funding as HL proxy (upper bound); HL-listable is a today-filter
(run both on/off, conclusion unchanged); delists force-closed at last print (optimistic).
