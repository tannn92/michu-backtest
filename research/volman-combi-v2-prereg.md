# PRE-REGISTRATION — Volman combi v2 (FAITHFUL: buildup-gate + selectivity) on BTC

> Committed BEFORE v2 backtest #1. NEW hypothesis (not a re-score of v1's TEST). Fixes the faithfulness gaps
> QA found in v1 (buildup MANDATORY per Book1 p109/p13; strict-inside too tight per p115). Metric per OWNER
> directive 2026-07-02: **judge by NET PROFIT, not vs buy-and-hold.** QA countersign: PENDING.
> Authority: `research/volman-reference.md §0` (corrected). Prod-engine only.

## 1. HYPOTHESIS
v1 (combi + EMA-dominance + hard bracket, NO buildup gate, strict-inside) = no edge. v2 adds Volman's ACTUAL
core — a **mandatory buildup gate** (combi is only a timing tool inside a qualified breakout, p109) + **loose
inside** (p115) + **frantic-skip** + **adverse round-number magnet skip** — and asks: does the faithful,
SELECTIVE version turn NET-profitable on BTC? Params set a-priori from the book; if any threshold is tuned, it
is tuned ONLY on TRAIN and frozen for TEST.

## 2. FROZEN PARAMETERS (v2) — strategy `volman_combi`, new gates ON
Inherited (v1, unchanged): `ema_len=25, slope_k=5, require_dominance=True, atr_len=14, power_atr_k=1.0,
power_body_frac=0.6, rr=2.0, sl_buf_atr=0.1`.
NEW gates:
| param | value | source |
|-------|-------|--------|
| `buildup_required` | True | Book1 p109/p13 — MANDATORY, not optional. |
| `buildup_win` | 6 | consolidation window = last 6 bars ending at the inside bar (the combi's context). |
| `buildup_span_atr` | 2.0 | span (max high−min low over the 6-bar window) < 2.0×ATR = tight coil ("the fatter/tighter the buildup, the better"). |
| `buildup_ema_atr` | 1.0 | window sits near the EMA "safe base": mean |close−25ema| < 1.0×ATR. |

> **Buildup proxy = SPAN-based** (redesigned from the initial per-bar draft, which cut too hard — 36/612 on
> TRAIN — and is a brittle shape). Span-based better captures "recent action compressed into a tight range near
> the EMA, then break" (a real squeeze the combi times). Thresholds were **frequency-calibrated on TRAIN
> (2020-2022) ONLY** to ~22% of base combis (**136/612 signals** — Volman high-selectivity), NOT PnL-tuned and
> NOT calibrated on TEST (TEST returns unseen at calibration time). Frantic-skip is near-inert on 15m crypto
> (removes ~3/612) — kept for faithfulness, harmless.
| `inside_tol_atr` | 0.10 | LOOSE inside: inside high ≤ power high + 0.10×ATR AND inside low ≥ power low − 0.10×ATR (p115). |
| `frantic_skip` | True | Book1 p178 error #5. |
| `frantic_win` | 10 | look back 10 bars. |
| `frantic_frac` | 0.5 | skip if >50% of last 10 bars have range > 1.5×ATR (frantic session). |
| `adverse_skip` | True | Essence Gate #5 / §6 "into resistance". |
| `rn_grid_usd` | 500 | BTC round-number grid ($500; 00/50-analog). Adverse magnet = a grid level between entry and target (obstruction to target). |
| `adverse_atr` | 0.25 | only count a magnet as blocking if it's ≥0.25×ATR inside the entry→target path (ignore one right at entry). |
Risk/exec unchanged: risk 0.5%, taker 4.5bps + slip 2bps, funding off, equity 10000. Research guardian (no $200
in backtest; live still clamped $200). Entry = market next-open after close-based break (conservative, disclosed).

## 3. UNIVERSE / FRAMES / OOS
Same as v1: BTC 15m TRAIN 2020-01→2022-12 / TEST 2023-01→2026-06; BTC 5m TRAIN 2025-05→2025-12 / TEST 2026-01→2026-06.
If any threshold needs tuning, tune on TRAIN only; TEST is the lockbox.

## 4. METRIC SET (OWNER: profit-first, NO buy-and-hold)
Report: **total_return (net, after fees) — the headline**, profit_factor, expectancy/trade, win-rate (vs 33.3%),
payoff, num_trades, max_drawdown, MAR. Also report total_return split into TEST-first-half vs TEST-second-half
(regime robustness). **Buy-and-hold is NOT a pass/fail criterion (owner directive) — not reported as a gate.**

## 5. KILL-CRITERION (pre-committed, decided NOW)
**PASS (v2 has a real, tradable edge):** on BTC 15m TEST — net `total_return > 0` AFTER fees, AND `profit_factor > 1.15`,
AND `num_trades ≥ 30`, AND profitable (positive return) in BOTH halves of TEST (not one-regime fluke), AND
expectancy stays > 0 under ±20% perturbation of {buildup_bar_atr, buildup_span_atr, power_atr_k, rr, inside_tol_atr}
(no sign-flip). Holding on 5m TEST too = bonus robustness.
**FAIL → CLOSE the thread:** if net not profitable, or PF ≤ 1.0, or one-regime-only, or perturbation flips it →
Volman is a **discretionary indicator, not auto-alpha** (Wyckoff-shaped). NO "just one more filter" — one honest
faithful attempt, then close.

## 6. FAITHFULNESS NOTE
v2 fixes v1's buildup + inside gaps. Still-omitted / approximated (disclosed): discretionary manual exits
(news/resistance/reversal) — backtest uses the hard bracket (conservative floor; real exits only help). Round-
number grid is a fixed $500 proxy (not adaptive to price level); adverse-magnet is a coarse obstruction proxy.
Entry lag (next-open) conservative. These are honest approximations, not hidden.

## 7. EXPECTED TRADE COUNT
The buildup + frantic + adverse gates should CUT v1's ~594 (15m TEST) down substantially (Volman: "if we have to
look hard for a trade, it's probably not there"). Expect tens–low-hundreds on 15m TEST; if <30, selectivity is
too strict → note it (n<30 = inconclusive, not pass).
