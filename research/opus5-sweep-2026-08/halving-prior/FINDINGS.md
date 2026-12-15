# R2 — Halving-phase sizing prior on the franchise — VERDICT: PASS-AS-PRIOR (sleeper)

*Fable fork 2026-08-26 (PM saved — subagent guardrail). Owner-approved campaign from the
graveyard regime-review. Pre-reg `PREREG.txt` frozen (2-cell grid, boundaries from lore,
DD-reduction scoring). Evidence: `halving_prior.py` (drop-in re-runnable), `out_run.txt`.*

## The first PASS of the 2026-08 sweep — all frozen criteria met

Primary (BTC+ETH 50/50, 0.5×f in months 18-24 post-halving), net incl. funding+costs:

| cycle | base Sharpe | prior Sharpe | base DD | prior DD | base ret | prior ret |
|---|--:|--:|--:|--:|--:|--:|
| C2016 | 1.09 | **1.35** | −76.7% | **−64.7%** | +583% | +1079% |
| C2020 | 1.31 | **1.43** | −51.6% | −49.5% | +801% | +1019% |
| C2024p | 0.29 | **0.41** | −30.2% | −30.2% | +10.4% | +20.5% |

- DD improves 2/3 cycles ✅ · Sharpe IMPROVES in 3/3 (bar allowed −0.10) ✅ · current
  cycle not harmed ✅ · robustness 24/24 cells (4 books × 2 cells) non-degrading.
- **Load-bearing stat**: franchise P&L INSIDE the 18-24mo band = **−64% / −34% / −16%**
  across the 3 cycles — negative 3/3 with decaying magnitude, now confirmed at the
  FRANCHISE level (long/flat whipsaw losses), not just buy-hold decline.
- The 0.0× cell dominates 0.5× everywhere — noted, NOT adopted (deeper de-risking is
  exactly what n=3 overfitting would reward; 0.5× stays primary per pre-reg).

## Why nothing changes today (the sleeper arithmetic)

Today = month 28.2 of the 2024 cycle → multiplier 1.0. The 2024 band already passed
(2025-10-18 → 2026-04-19; franchise −16% through it — the prior would have helped).
**Next binding: ~2029-10-14 → 2030-04-15.** Wiring it into the live config now = dead
code for ~3.1 years = pure risk. Policy documented instead.

## Forward-promotion protocol (the actual deliverable)

1. **Now**: policy-on-paper only; NO config change. Calendar artifact: re-validation
   due **2029-09**.
2. **2029-09 gate**: re-run `halving_prior.py` with data through then (drop-in).
   Require band-negativity intact at n=4 cycles AND the live vehicle still
   SMA200-family.
3. **Forward A/B inside the 2029 band**: apply 0.75×f (half-strength) on the live
   book with an unmodified paper twin; promote to full 0.5×f only if realized
   DD/Sharpe favors the prior. Rollback = config revert.

## Caveats (disclosed)

In-sample-by-construction (band from the same 3 cycles' lore — hence prior-not-bet,
n=3 hard cap unchanged). ETH coverage starts 2018-03 (partial C2016 band); majors-5
valid from C2020; BTC-only aux improves in all 3. BNB/XRP funding unmodeled
(delta-neutral); pre-2019 funding = 0 (didn't exist). BTC yahoo-vs-binance return
corr 0.9962 on overlap.
