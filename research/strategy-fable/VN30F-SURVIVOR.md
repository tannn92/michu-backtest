# VN30F1M Overnight-Long-After-Up-Day — Deploy-Readiness Characterization
Campaign 3, 2026-07-03. Engine: research/strategy-fable/ (independent). Data: VN30F1M daily
2017-08→2026-07 (2205 usable overnight obs). IS=<2022, OOS=>=2022. Cost 2bps RT net (VN30F cheap).
Honest verdict up front: **REAL but MOSTLY BETA. The conditioning is a genuine RISK improvement,
not a large standalone alpha. Not a deploy candidate (no VN-index-futures execution infra; unpatched
bear vulnerability).**

## The strategy
At daily close t (ATC 14:30): if prior session closed up (cc[t]=close[t]/close[t-1]-1 > 0) → LONG
overnight, buy ATC close[t], sell next ATO open[t+1]; else flat. Both legs = auction crossings
(scheduled, honest fills — no adverse-selection artifact). Standalone (per-exposure-day) it looks
strong: net +5.72bps IS (t=2.05) / +4.41bps OOS (t=2.09), Sharpe 1.32/1.36.

## 1. BETA vs ALPHA decomposition  (the key question)
Compared on a PER-CALENDAR-DAY basis (correct for a strategy flat ~46% of days), net of 2bps:
| Book | IS mean | IS Sharpe | OOS mean | OOS Sharpe |
|---|---|---|---|---|
| UNCOND always-long-overnight (pure beta) | +2.67bps | 0.60 | +1.70bps | 0.43 |
| COND up-day overnight (the strategy)     | +3.14bps | 0.98 | +2.38bps | 1.00 |
| **Incremental from conditioning**        | **+0.47bps** | — | **+0.68bps** | — |

- **Most of the raw daily P&L is the pure VN30 overnight risk-premium (beta).** The up-day
  conditioning adds only ~0.5–0.7bps/calendar-day of RETURN.
- **The conditioning's real value is RISK, not return:** it ~doubles Sharpe (0.60→0.98 IS,
  0.43→1.00 OOS) and roughly halves drawdown, by sidestepping down-day overnights.
- Predictive-signal regression `r_on = a + b·1[up]`: down-day baseline a≈0 (t≈0.2–0.3),
  up-day increment b=+6.75bps IS (t=1.58) / +5.90bps OOS (t=1.55) — economically large but
  **NOT individually significant in either half**; pooled ALL b=+6.33bps t=2.21 (significant).
- Factor regression `cond_pnl = α + β·mkt_overnight`: α=+1.82bps/d (t=1.70) IS, +2.12bps/d
  (t=2.32) OOS, β=0.5/0.4. Caveat: strategy return is a MASKED function of the same overnight
  series, so this "alpha" partly reflects selection mechanics, not an independent factor alpha —
  the per-calendar-day comparison above is the honest read.
- **Bottom line: ~60–70% of the return is beta you could only get by holding VN30 overnight
  (needs futures/ETF); the conditioning is a modest, statistically-borderline return edge whose
  main contribution is risk reduction.**

## 2. Bear-regime guard — PRE-REGISTERED (VN30F-GATE-PREREG.md, frozen before testing)
Primary rule (chosen a priori): trade only if up-day AND close≥SMA50. Success criterion (preset):
remove the 2022 loss WITHOUT cutting OOS Sharpe below ungated (1.00).
| Config | OOS Sharpe | 2022 cum | verdict |
|---|---|---|---|
| Ungated | 1.00 | −5.2% | — |
| **SMA50 (PRE-REG PRIMARY)** | **0.89** | −2.1% | **FAILS** (halves 2022 but cuts OOS Sharpe 1.00→0.89) |
| SMA30 (band) | 1.49 | +0.6% | looks great BUT not pre-reg; 50/100 don't replicate → parameter-lucky |
| SMA100 (band) | 1.01 | −2.0% | ~neutral, 2022 not removed |
| ALT trailing-20d-ret>0 | 1.08 | −4.0% | barely helps 2022 |

- **The pre-registered gate FAILS its own criterion.** The only config that cleanly removes 2022
  AND lifts Sharpe (SMA30) is not pre-registered and its band is UNSTABLE (SMA50/100 don't do it) —
  i.e. it curve-fits 2022, does not generalize. Added DoF: 1 gate + threshold.
- **Honest conclusion: no simple trend gate robustly fixes the 2022-bear vulnerability.** The
  strategy's exposure to sustained bear regimes is a real, unpatched weakness.

## 3. Robustness (all net 2bps)
- **Entry threshold band** (enter if cc>thr): positive and Sharpe~1+ across thr ∈ {−0.2%,0,+0.2%,+0.5%}
  (OOS Sharpe 1.35/1.36/1.30/1.98). Not a knife-edge on the "up" definition. ✓
- **Roll (3rd-Thu) not driving it:** excluding roll-day EXITS IMPROVES it (OOS Sharpe 1.36→1.60);
  the 62 roll-exit trades average −3.14bps (a drag). Continuous-series stitch is NOT flattering the
  edge — per-contract data not required to trust the result (though excluding 3rd-Thu-exits advised). ✓
- **Overnight-specific:** holding through the next day (ATC→next ATC) collapses Sharpe to 0.06/0.30.
  The entire edge is the overnight gap; the day session is dead. ✓
- Positive every calendar year EXCEPT 2022 (−5.2%). t≥1.9 in 2017/21/23/24.

## FINAL VERDICT
- The effect is **real, robust, and honestly measured**: a threshold-stable, non-roll-driven,
  overnight-specific pattern with net-of-cost Sharpe ≈1.0 (per calendar day), IS and OOS.
- BUT **it is mostly the VN30 overnight risk-premium (beta)**; the up-day CONDITIONING adds only
  ~0.5–0.7bps/day of return (borderline significance, t~1.55/half, t=2.2 pooled) and mainly earns
  its keep by cutting risk (Sharpe ~0.5→1.0). It is NOT a large standalone alpha.
- **Not deployable:** (1) we have NO execution infrastructure for VN30 index futures — even the beta
  needs a venue we lack; (2) the 2022-bear vulnerability has no clean, generalizable guard (pre-reg
  gate failed); (3) the incremental alpha is small and borderline.
- **If a venue ever exists:** treat it as a risk-efficient overnight-beta harvester with a
  discretionary bear-regime flat-switch (accept the added DoF), forward-paper first. The honest
  research contribution is the DECOMPOSITION: "VN overnight drift is real; conditioning on prior-day
  sign mainly de-risks it; most of the money is beta."
