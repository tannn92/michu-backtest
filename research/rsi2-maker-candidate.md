# rsi2 mean-reversion + MAKER — first NET-POSITIVE price-action candidate (2026-07-02)

> STATUS: **escalated to QA honesty-gate** (2026-07-02). NOT an edge until QA signs. Mainnet OFF.

## Context
The Al Brooks / Wyckoff / Volman *with-trend & breakout* mechanizations all landed at **zero-info** (win clusters at the
bracket's geometric break-even; gross ≈ breakeven; taker-fee-doomed) — see `al-brooks-backtest-log.md` + memory
`michu-mechanical-pa-no-edge`. Root cause: BTC/ETH intraday is mostly **range-bound**, so with-trend continuation bleeds.
Owner then chose the **maker/limit-native + higher-TF** direction. The family that actually *matches* the range-bound
root cause **and** is naturally limit-native (rest a maker limit at the range/dip) is **mean-reversion / range-fade** —
which had never been tested properly on this axis.

## Setup (a-priori, default params — NOT tuned)
`rsi2_meanrev`, base TF **1h**, MAKER post-only limit entry (`limit_good_bars=1`), fees taker 4.5 / maker 1.5 / slip 2bps.
**With-trend** mean-reversion: LONG a dip (`rsi(2) < 10`) only when `close > SMA200`; SHORT a rip (`rsi(2) > 90`) only
when `close < SMA200`. Bracket rr 2.0, SL = 10-bar swing; exit also on `rsi` reverting past 60. Config:
`configs/rsi2_maker_1h.yaml`.

## Results (BTC & ETH, binance, --no-log-run)
| window | BTC | ETH |
|---|---|---|
| OOS-h1 2023-01..2024-06 | +7.7% PF1.27 win53% n657 | +12.2% PF1.28 win51% n694 |
| **OOS-h2 lockbox 2024-07..2026-06** | **−16.1%** PF1.02 n981 DD32% | **+34.8%** PF1.37 win47% Sh0.79 n940 |
| full-cycle 2021..2024 | +18.0% PF1.21 | +44.6% PF1.27 |
| bear 2021-11..2022-12 | +10.2% PF1.27 | −0.2% PF1.09 (breakeven) |

Portfolio equal-weight ≈ **+10% (h1) / +9% (h2)** → positive **both** lockbox halves.
BTC OOS-h2 bleed is **concentrated in 2025H2-2026** (−12.2%/DD28%); 2024H2 −4.4%/PF1.00, 2025H1 −2.5%/PF1.09 (gross-flat).

## Why this is qualitatively different from the null
- **Win-rate ABOVE the zero-info line:** 47–53% at a 2:1 bracket (geometric BE = 33%) → the entry **carries information**.
  Every Al Brooks setup clustered *at* BE (zero-info). This is the signature of a real (if unstable) edge.
- **Generalizes cross-asset:** ETH positive in BOTH OOS halves (PF 1.28/1.37), not a BTC-only fluke.
- **Default params** (no per-window tuning) → not param-overfit.

## Honest caveats (for QA)
1. **BTC OOS-h2 is net-NEGATIVE** — the portfolio-positive is partly carried by ETH. Must report per-symbol; don't let
   ETH mask BTC. BTC alone fails the lockbox.
2. **Maker-fill realism is the crux:** mean-rev limit entries have adverse selection (filled exactly when price keeps
   going against you). Verify `fill_resting` (#016) isn't optimistic; bound with a taker-forced run.
3. **High variance:** maxDD 13–32%. Sizing/risk must respect this.
4. Is the above-BE win-rate real net of fees, or an artifact of the rsi-revert EXIT (not a clean 2:1)? Realized-R dist.

## Next (only if QA passes)
Pre-register a proper validation: portfolio BTC+ETH PRIMARY, both lockbox halves, maker-vs-taker sensitivity, and a
**regime/vol gate** for the BTC-2025H2 bleed that is **PRE-registered, not fit** (e.g. sit out when realized-vol or
trend-strength exceeds a frozen threshold). Then — and only then — paper. Mainnet OFF throughout.

---

## FINAL OUTCOME (2026-07-02): SHELVED (owner call) — not L2-certified, door open
Forward-paper Phase-1 (penetration/dwell conditioned fill on real 6.5yr binance 1m, ETH+BTC) + attrition sweep resolved the
maker-fill question historically as far as it can go. **Owner chose SHELVE** over building live-L2 to chase a thin edge.

**Attrition sweep — net-exp bps/trade (net-of-fee, full 6.5yr), bracket [dwell, touch]:**
| fill model | fill% | ETH bps | BTC bps |
|---|---|---|---|
| touch (backtest assumption, upper bound) | 100% | +19.1 | +3.8 |
| N1 dwell (Phase-1) | ~91% | +0.8 | −7.6 |
| N2 | ~85% | −7.1 | −11.8 |
| N3–N5 | 82→76% | −10.0 → −14.7 | −13.4 → −16.6 |

**Verdict (honest, NOT certified-dead):**
- **ETH bracket [+0.8, +19.1 bps] straddles breakeven** — realistic edge ≤ ~1bps/trade net (at dwell), lives in the wick-bounce
  trades a post-only maker realistically MISSES. Can't confirm or rule out without live-L2.
- **BTC bracket [−7.6, +3.8] leans clearly negative** → no edge. Drop.
- **Fill-realism cost (touch→dwell): ETH 18bps, BTC 11bps — both ≫ BE 3.5bps.** Execution reality dominates, not signal.
- The historical model is exhausted (2 opposing biases — drops wick-winners = pessimistic; ignores queue attrition =
  optimistic — so it cannot disambiguate where true-net sits in the bracket). Only live-L2 could locate it.
- **Decision = ROI call (owner):** a ~1bps thin/uncertain ETH edge in the hardest-to-fill trades does not justify ~half-day
  L2 infra + weeks of live paper. **SHELVE-pending-L2** (door open if anyone later wants to build L2), BTC dropped.

**Meaning:** rsi2 was the session's only above-zero-info candidate; realistic-fill testing shows its apparent backtest
profit was a **maker-fill artifact** (not a bug — fable audit cleared the harness — an execution illusion, now quantified).
This COMPLETES and strengthens [[michu-mechanical-pa-no-edge]]: even the one signal that carried information could not
survive realistic execution on BTC/ETH.
