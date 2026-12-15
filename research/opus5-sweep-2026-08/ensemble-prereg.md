# PRE-REGISTRATION — Ensemble/confluence campaign (FROZEN before agent results)

**Frozen by PM 2026-08-26, BEFORE any of the 5 opus5-sweep agents (xs-funding-carry,
session-structure, btc-alt-leadlag, vn-factors, listing-drift) has returned results.**
Purpose: pre-commit HOW surviving signals will be combined so the ensemble can't be
cherry-picked post-hoc. User hypothesis: "chỉ vào lệnh khi ≥2 model cùng cho tín hiệu."

## Combination rules (a priori)
1. **Eligibility**: a signal enters the ensemble ONLY if its own campaign verdict is
   PASS or MARGINAL-with-stable-sign (KILLed signals are NOT resurrected by ensembling
   — zero-info components add nothing to a vote).
2. **Correlation gate**: pairwise signal-state correlation (daily positions) must be
   < 0.6 with every other included component; above that the pair is redundant → keep
   the one with the better TEST net Sharpe, drop the other.
3. **Combiner**: equal-weight voting only. Variants evaluated (fixed set, all reported):
   - K-of-N gate on the FRANCHISE: hold the SMA200 overlay position only when ≥K of N
     auxiliary signals agree with the trend direction (K ∈ {1, 2}).
   - Equal-weight portfolio: each surviving signal runs standalone at weight 1/N.
   No fitted weights, no threshold optimization.
4. **Benchmark to beat**: the vol-targeted SMA200 franchise alone (OOS Sharpe ~0.71
   with correct funding). An ensemble PASSES only if TEST net Sharpe improves ≥0.15
   OR maxDD improves ≥25% relative WITHOUT Sharpe degradation, on BOTH the 2024+ split
   and the full-period walk-forward.
5. **OOS**: components already spent their TEST windows in their own campaigns; the
   ensemble is evaluated on the SAME 2024-01→2026-08 window (disclosed double-use:
   this is a combination of already-tested signals, not fresh alpha discovery) AND
   must then run ≥1 month forward-paper before any deploy consideration.
6. Costs: 4.5bps taker + 2bps slip per side + real funding. Report GROSS and NET.

## Kill criteria
- No component passes eligibility → campaign is moot (report and stop).
- Ensemble fails the benchmark test → KILL (franchise stays as-is).
- Improvement exists but only from ONE component doing all the work (leave-one-out
  attribution) → deploy consideration goes to that component alone, not the ensemble.

## Demo note (run same day, disclosed)
A quick trend-confluence demo (SMA200 / 100d momentum / EMA50>EMA200, 2-of-3, BTC+ETH)
is run as an illustration of the confluence mechanics on EXISTING signals. It is NOT
this campaign (components are highly correlated trend filters by construction) and no
deploy decision will be made from it.
