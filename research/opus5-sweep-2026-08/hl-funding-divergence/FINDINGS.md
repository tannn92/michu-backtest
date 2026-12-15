# HL−Binance funding divergence — H1 characterized (real) · H2 KILL · H3 KILL

*Fable fork 2026-08-26 (PM saved — subagent guardrail). Pre-reg `PREREG.md` frozen first.
Evidence: `fetch_data.py` (14 coins × HL hourly funding / HL 1d candles / BN funding →
scratch), `analyze.py`, `out_analysis.txt`, `out_controls.txt`. One self-caught fetch bug
(HL fundingHistory short-page truncation on SOL/XRP) fixed BEFORE analysis.*

## H1 — the spread is real, structured, fast-reverting (characterization)

- **HL funding is persistently RICHER than Binance in 13/14 coins** (mean spread
  +1.4…+8.9%/yr; BTC +6.8, ETH +6.9, DOGE +8.9; only OP ≈ 0) — an HL-long clientele
  effect. Daily HL↔BN corr only 0.63–0.81 (independently confirms the carry campaign's
  transferability worry).
- AR(1) φ=0.61–0.82 → **half-life 1.4–3.4 days**: divergences wash out in days; no slow
  drift to harvest.

## H2 — predictive content: KILL

- Per-coin gate failed decisively: sign-agreement 6–8/14 (bar ≥10/14); the single
  |t|>2 coin (BNB) matches the 28-cell false-positive expectation.
- Pooled Fama-MacBeth IS significant but **OPPOSITE-SIGNED to the hypothesis**:
  +29.5bp/z (t=+2.36) TRAIN / +15.6bp/z (t=+2.17) TEST — HL-funding-rich coins
  OUTPERFORM next day (crowding continuation, not fade); survives momentum +
  own-funding controls (TEST t=+2.44)…
- …but the tradeable form **dies on costs**: XS tercile daily book GROSS +38.7%/yr
  (SR 0.83) TRAIN / +43.7%/yr (SR 1.28) TEST → **NET −4.4% / −7.2%/yr** at 6.5bps/side;
  the 1.4-3.4d half-life forbids slower holding. Only exit = maker fills, which the
  project's measured 11–18bps fill-cost already closed. Same fate as the h21 session
  bump: real shape, not eatable. Recorded as a wrong-signed observation, NOT a
  candidate (this TEST window is spent; any revival needs a fresh pre-reg on data that
  does not yet exist).

## H3 — spread as funding-cost forecaster for the live book: KILL (0/14)

Adding the cross-venue spread makes TEST MAE WORSE in 12/14 coins (worst −40.6%).
**Ops takeaway for the franchise: trailing 3–7d mean of HL's OWN funding is the best
cost forecast (BTC/ETH MAE ~1.0–1.1bp/day); the cross-venue spread adds nothing.**

Discipline: declared grid = 14 AR(1) + 112 per-coin regressions + 8 pooled cells + 112
H3 fits; 2 post-hoc controls both ran in the KILL direction after gates already failed.
