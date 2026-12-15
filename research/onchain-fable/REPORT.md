# REPORT — On-chain / alt-data incremental edge for BTC/ETH (frozen per PREREG.md)

**Date:** 2026-07-05 · **N tests pre-registered = 22** (all reported below, no cherry-picking)
**Files:** PREREG.md · oc_lib.py · run_all.py · results.csv

## Headline verdict
**No on-chain or funding signal survives the pre-registered gates. The frontier
is NULL for incremental daily-timeframe alpha on BTC/ETH.** The single best cell
(H2b NVT de-risk on BTC active-addresses, OOS SR 1.10) is orthogonal to price
(pos-corr with SMA200 gate = 0.11) but fails the incremental alpha-t gate
(1.91 < 2.0), fails deflated-Sharpe (1.10 < 1.35 even at generous N_eff=10),
is a single-regime artifact (all of its edge is 2024; IS 2016–2023 SR 0.28,
held FULL exposure through the entire 2022 bear at SR −1.33), and flips sign
under a one-day timing shift. This matches the team's meta-finding: overlays
that look good OOS here are risk-managed-exposure lookalikes or regime luck.

## Setup (as frozen)
- Daily long/flat w_t at close t → r_{t+1}; on-chain lag ≥1d (PIT rule);
  taker 5.5 bps/side main case; HL funding subtracted on held days (2023-05+).
- IS → 2023-12-31, OOS 2024-01-01 → 2026-07-03 (H6: IS 2023-05→2024-12, OOS 2025+).
- OOS context: B&H BTC SR 0.23 (−1%, maxDD −55%); ETH SR −0.01 (−46%).
  Price baselines OOS: B1 SMA200 BTC 0.26 / ETH 0.31; B2 TSMOM90 BTC 0.54 / ETH 0.42.

## Full results (OOS net, taker+funding; drift = pctile vs 1000 circular-shift
position bootstraps, gross; alpha/blend vs B1 OOS)

| test | SR_is | SR_oos | drift% | α_t | blend | SR_maker | SR_lag2 | verdict |
|---|---|---|---|---|---|---|---|---|
| H1_stbl30_BTC | 0.94 | 0.60 | 95.2 | 1.24 | 0.47 | 0.61 | 0.45 | weak, fails α-t & deflSR |
| H1_stbl90_BTC | 1.05 | 0.45 | 98.8* | 0.69 | 0.39 | 0.45 | 0.30 | null (drift% degenerate*) |
| H1_stbl30_ETH | 0.74 | 0.30 | 94.2 | 0.18 | 0.33 | 0.30 | 0.17 | null |
| H1_stbl90_ETH | 0.85 | 0.14 | 93.0* | −0.15 | 0.23 | 0.14 | −0.02 | null |
| H2a_val_aa_BTC | −0.18 | — | — | — | — | — | — | inconclusive (0 long days OOS) |
| H2a_val_tx_BTC | 0.09 | 0.80 | 89.0 | 1.01 | 0.41 | 0.83 | 0.23 | inconclusive (tim 3%, n<30) |
| H2b_derisk_aa_BTC | 0.28 | **1.10** | 95.3 | 1.91 | 0.75 | 1.12 | 1.02 | **fails gates — see below** |
| H2b_derisk_tx_BTC | −0.01 | 0.61 | 85.7 | 0.99 | 0.48 | 0.62 | 0.54 | null |
| H3_mom_aa_BTC | 0.49 | 0.22 | 62.9 | 0.16 | 0.27 | 0.26 | 0.31 | null |
| H3_mom_tx_BTC | 0.56 | −0.30 | 17.6 | −0.84 | 0.00 | −0.25 | 0.07 | null |
| H4_tvl90_BTC | 1.07 | 0.19 | 65.3 | −0.12 | 0.23 | 0.20 | 0.37 | redundant-with-price |
| H4_tvl200_BTC | 0.88 | 0.20 | 63.6 | −0.09 | 0.24 | 0.20 | 0.23 | redundant-with-price |
| H4_tvl90_ETH | 0.62 | 0.21 | 77.7 | −0.07 | 0.28 | 0.22 | 0.25 | redundant-with-price |
| H4_tvl200_ETH | 0.74 | 0.03 | 67.7 | −0.80 | 0.17 | 0.03 | 0.06 | redundant-with-price |
| H5_dex1.5_BTC | 0.48 | 0.14 | 29.7 | 0.02 | 0.23 | 0.15 | 0.25 | null |
| H5_dex2.0_BTC | 0.33 | 0.17 | 31.4 | 0.01 | 0.23 | 0.17 | 0.15 | null |
| H5_dex1.5_ETH | 0.78 | 0.07 | 50.6 | −0.12 | 0.20 | 0.07 | 0.13 | null |
| H5_dex2.0_ETH | 0.67 | −0.08 | 30.2 | −0.46 | 0.10 | −0.07 | −0.15 | null |
| H6a_fund_derisk_BTC | 1.35 | −0.65 | 24.4 | −0.54 | −0.67 | −0.64 | −0.61 | null (IS→OOS sign flip) |
| H6b_fund_contra_BTC | 0.07 | −0.66 | 23.9 | −0.72 | −0.78 | −0.56 | −0.47 | null |
| H6a_fund_derisk_ETH | 0.32 | −0.47 | 16.1 | −0.77 | −0.32 | −0.46 | −0.47 | null |
| H6b_fund_contra_ETH | 0.16 | −0.41 | 36.1 | −0.61 | −0.23 | −0.35 | −0.38 | null |

\* Drift-benchmark caveat: for overlays with time-in-market >0.9 the circular-shift
distribution is very tight, so extreme percentiles (H1_stbl90 98.8 at SR 0.45)
overstate significance — the SR itself is unremarkable. Noted as a benchmark
limitation for near-always-long overlays.

## Per-hypothesis verdicts
- **H1 stablecoin-flow (4):** BTC-30d is the only mildly positive line (OOS 0.60,
  drift 95.2, α_t 1.24). Fails incremental gate and deflated-Sharpe; degrades
  lag1→lag2 (0.60→0.45), a bad sign for a "flow" story that should be slow.
  ETH null. **Verdict: weak/null — not a finding.**
- **H2 NVT valuation (4):** Long-undervalued variants are inconclusive (nearly
  never triggered OOS — BTC never got "cheap" on NVT in 2024–26). The de-risk
  variant on active-addresses is the study's best cell and the honest story is
  instructive: OOS SR 1.10 driven ENTIRELY by 2024 (SR 2.04); 2025 SR 0.41; 2026
  flat-the-whole-time (dodged the −53% crash with zero exposure, adding no
  positive P&L). IS shows the fatal flaw: NVT called the 2022 bear "cheap" and
  stayed 100% long through it (2022 SR −1.33). α_t vs B1 = 1.91 < 2.0; vs the
  stronger B2 baseline α_t = 1.65. One-day-shift probe flips OOS SR from +1.10
  to −0.21 → day-timing fragility. **Verdict: fails pre-registered gates —
  regime-lucky overlay, not deployable. Genuinely orthogonal to price (corr
  0.11), so if anything on this frontier deserved a forward-paper eye it is this
  shape, but it earns no candidacy under the frozen rules.**
- **H3 Metcalfe momentum (2):** null both metrics; tx-count variant negative.
  Network growth does not lead price at 30d horizon.
- **H4 TVL regime (4):** positive but α_t ≈ 0 vs SMA200 — TVL trend ≈ price
  trend measured worse. **Verdict: redundant-with-price** (the expected null,
  confirmed cleanly).
- **H5 DEX froth (4):** de-risking on dex-volume z-spikes removes good days as
  often as bad; below drift median on BTC. **Null.**
- **H6 funding regime (4):** the only hypothesis with IS promise (BTC de-risk IS
  1.35) and it inverted OOS (−0.65). Crowding z-scores on HL funding are not a
  timing signal at daily horizon. **Null (and a textbook IS mirage).**

## Gate summaries
- **Drift benchmark:** only H1_stbl30_BTC (95.2) and H2b_aa_BTC (95.3) clear 95th
  pct, both marginally.
- **Incremental-over-price:** NOTHING clears α_t ≥ 2.0 vs B1. H4 (the direct
  regime-gate contender) is flat-to-negative alpha = redundant. Best blend
  improvement is H2b (0.75 vs B1 0.26), but it rides on the non-robust 2024 cell.
- **Deflated Sharpe:** expected-best-under-null = 1.57 (N=22) / 1.35 (N_eff=10);
  H6 thresholds 2.03/1.76. Best observed 1.10. **Nothing survives, not even at
  the generous effective-N bound.**
- **Costs:** immaterial everywhere (low turnover; maker≈taker columns).
- **Lag sensitivity:** no candidate strengthens at lag2; H1/H2a decay notably.
- **Look-ahead probe:** cheat mode did NOT dramatically outperform honest mode
  anywhere → no leak inflating the table; for H2b cheat is much WORSE, which is
  fragility evidence, not leak evidence.

## Frontier verdict
**On-chain/alt-data at daily horizon adds NO incremental, multiple-testing-robust
edge over price for BTC/ETH in this dataset.** TVL/network metrics are price in
another costume (redundant); stablecoin flow and NVT produce only sub-threshold,
regime-dependent overlays; funding z-scores actively failed OOS. This closes the
"orthogonal data" frontier at the daily/aggregate-metric resolution tested here.
What this does NOT rule out (out of scope, would need new data): entity-level
flows (exchange inflows, whale cohorts), intraday funding/OI microstructure,
and event-conditioned usage of these series. No deployment; mainnet OFF.
