# PRE-REGISTRATION — Coinbase-premium flow signal campaign (michu)

**Frozen by PM/Quant 2026-07-06, BEFORE running any TEST-set backtest.** QA must countersign
(git-timestamped) before results are looked at. Any change after the first TEST run = a NEW
hypothesis needing a FRESH OOS split. Follows the project's pre-registration discipline
(the footprint-scoring lesson) and the honesty gates.

## Hypothesis
A **USDT-basis-cleaned** Coinbase premium (US-spot demand pressure) has genuine *forward*
predictive power for major-coin returns, and used as a **long/flat FLOW-FILTER on the
vol-targeted trend-overlay franchise** it reduces drawdown and/or improves risk-adjusted return
vs the franchise alone — persisting in the post-ETF regime. (Standalone return-beating is NOT
the primary claim; the probe showed the standalone edge is short-MA-only and partly momentum.)

## Data (Data role delivers to data_store/premium/)
- `clean_prem_X = Coinbase(X-USD)/Binance(X-USDT) − (USDT_USD − 1)` for X ∈ {BTC, ETH}
  (subtract the stablecoin basis so the signal isolates BTC/ETH demand, not USDT depeg).
- Cross-check venue: Kraken(X-USD) where coverage allows.
- Feature = `clean_prem_X` smoothed by a 7-day MA (PRIMARY). Robustness windows {3, 5, 14} REPORTED.

## Signals (pre-committed, no post-hoc rules)
- **S1 standalone:** long X when `clean_prem_7dMA > 0`, else flat. (fixed zero threshold — NO fitted threshold.)
- **S2 filter (the primary vehicle):** franchise-long (close>SMA200) AND `clean_prem_7dMA > 0`, else flat.
- Fees: taker 4.5bps + 2bps slippage. Both BTC and ETH (cross-asset check).

## OOS protocol
- **TRAIN window:** 2023-01-01 → 2024-06-30 (spans pre-ETF + early post-ETF).
- **TEST window (held out, run ONCE, disclose touch count):** 2024-07-01 → 2026-07-31.
- No parameter is tuned on TEST. The only "parameters" (MA=7, threshold=0) are fixed a priori;
  {3,5,14} are robustness reports, not selection.

## Metrics (by type — S1/S2 are trend/flow-filtered LONG, lumpy → total return / MAR / maxDD / Sharpe)
Report for BTC and ETH, TRAIN and TEST: total_return, maxDD, Sharpe, MAR, days-in-market,
turnover; plus `corr(clean_prem_7dMA, forward-5d return)` per window/asset.

## PASS criteria (ALL must hold — pre-committed)
1. **Forward predictive sign stable:** `corr(clean_prem_7dMA, fwd5d) > 0` in BOTH train AND test,
   for BOTH BTC and ETH → 4/4. (This is the core "is it a real leading signal after cleaning" test.)
2. **Cleaning survives:** the cleaned premium's forward corr is not materially smaller than the raw
   (contaminated) premium's — i.e., the signal was NOT mostly USDT basis. (If cleaning kills it → KILL.)
3. **Filter value:** S2 reduces maxDD vs the plain vol-targeted franchise on TEST, for at least
   BTC (ETH confirming) — WITHOUT destroying return (S2 test return ≥ 0.7 × franchise return).
4. **Robustness:** the forward-corr sign holds for MA ∈ {3,7} (acknowledge ≥14 was weak in the probe;
   a collapse at short MA too = fragile FAIL).

## KILL criteria (any ⇒ shelve, documented)
- Cleaned-premium forward corr ≈ 0 (raw signal was USDT-basis artifact).
- S2 does not reduce DD vs franchise on TEST, OR standalone/filter is just the trend signal
  relabeled (check: does S2 differ materially from the plain franchise? if positions ~identical → redundant).
- Sign flips between BTC and ETH, or between train and test (regime-luck, per the breadth lesson).

## Anti-self-deception notes
- Validate the FILTER vehicle via the PRODUCTION engine where possible (not only a vectorized probe).
- Report S2 vs plain-franchise position overlap (redundancy check) — a filter that never differs from
  the trend signal adds nothing even if metrics look fine.
- One TEST run; if we iterate the rule, it's a new pre-reg + fresh OOS.

## Roles
Quant (PM) designs + runs; **Data** delivers cleaned series; **QA** countersigns this pre-reg,
then independently reproduces the TEST result and adjudicates PASS/KILL; **Risk** checks the
filter doesn't change the franchise's DD/guardian assumptions before any deploy consideration.
Mainnet OFF regardless — this is research toward a possible franchise refinement, same #014 gate.

---

## CAMPAIGN RESULT & VERDICT (2026-07-06) — KILL as registered

Ran the frozen protocol (PM/Quant) + INDEPENDENT QA reproduction (own code path — matched every
number to the decimal; no alignment bug; ETH-fails/BTC-passes split is REAL).

| cell | corr(clean7,fwd5) | raw7 |
|---|--:|--:|
| BTC TRAIN | +0.214 | +0.125 |
| BTC TEST  | +0.169 | +0.156 |
| ETH TRAIN | **−0.040** | +0.092 |
| ETH TEST  | +0.078 | +0.151 |

- **PASS-1 (fwd corr>0 4/4): FAIL** — ETH train −0.040 → 3/4.
- **PASS-2 (cleaning survives): FAIL (ETH)** — cleaning IMPROVES BTC (+0.13→+0.21) but DESTROYS ETH
  (+0.09→−0.04): ETH's raw signal was largely the USDT-basis artifact the pre-reg warned about.
- **PASS-3 (S2 filter cuts DD on TEST): PASS (BTC)** — BTC test S2 +18.6%/DD28.8% vs overlay +2.2%/DD31.5%.
- **PASS-4 (robustness MA{3,7}): FAIL (ETH)** — ETH clean-MA3 negative.
- **KILL triggers FIRED:** sign flip BTC↔ETH and ETH train↔test; ETH cleaned corr≈0. Redundancy:
  overlap(S2, plain overlay) = 0.88–0.98 (edge rides on ~12% of TEST days only).

**QA statistical catch:** overlapping 5-day fwd returns inflate significance ~5× → BTC test corr +0.169
≈ t~2.0, p~0.04 — borderline even before the forking-path penalty (2 signals × 3 MA × raw/clean searched).

### VERDICT: **KILL** the cross-asset hypothesis (per this frozen pre-reg). The pre-reg required BOTH
assets precisely to stop single-asset forking-path luck; ETH breaks 3 criteria + 2 KILL triggers →
cannot cherry-pick BTC to rescue it. **BTC-only is a thin, borderline, redundant lead** — worth at most
a FUTURE dedicated BTC campaign with its OWN fresh pre-reg + fresh OOS + more history, NOT action now.
No bug; numbers honest. Mainnet OFF. → `[[michu-coinbase-premium-lead]]` updated: demoted to KILL-as-registered.
