# PRE-REGISTRATION — Volman R3 batch: Pullback-Reversal (#4) + Trade-for-Failure (#5), 2 variants each

> Committed BEFORE R3 backtest #1. Owner directive: build MORE Volman setups, **2 variants per direction to guard
> against implementation bias** (goal = find PASSIVE-INCOME models). NEW hypotheses (not a re-score of combi R1/R2).
> Metric = owner's deploy bar (net profit + survival) + anti-bias gate + taker-robustness (passive quality).
> QA countersign: PENDING. Authority: `research/volman-reference.md §0`. Prod-engine only. No param tuning on TEST.

## 1. WHY (rationale)
Combi (setup #3) auto-trade = no edge (R1/R2). But that is ONE of Volman's 5 setups; playbook D says don't judge a
method on one setup — test its CHỦ-LỰC setups. Pullback-reversal (#4) is arguably Volman's most-emphasized turn
setup; Trade-for-failure (#5) is his contrarian fade. Both are mechanically DISTINCT from combi (continuation) →
genuine coverage. Two variants each (a stricter and a looser encoding of the SAME essence): if BOTH are profitable
the edge is implementation-robust; if only one, it is implementation-luck (bias) — a red flag, not a discovery.

## 2. THE FOUR MODELS (a-priori from the book; long-side described, code handles both sides)
Shared: 25ema dominance gate (slope over slope_k=5 + price side), atr14, hard bracket **target = 2× stop (R:R 1:2)**,
entry = market at next-bar open on a close-based trigger (TAKER — faithful to buy-stop; tests passive-robustness),
risk_per_trade 0.2%, fees taker 4.5bps / maker 1.5bps, slippage 2bps, no-op ResearchGuardian (research), $200 LIVE
untouched.

**Setup #4 Pullback-Reversal (dip-to-EMA turn in a trend):**
- **PBR-A (2-bar turn, stricter):** EMA up; within last `pb_win`=6 bars price dipped to touch/perforate the EMA
  (min low ≤ ema·(1+`touch_tol`=0.001)); the turn needs 2-bar confirmation — prior bar made a local low, current
  bar closes bullish AND close > EMA AND current high > prior high (takes out the down-bar). Enter long. Stop =
  pullback low − 0.1·ATR; target 2×.
- **PBR-B (1-bar turn, looser):** EMA up; current bar's low ≤ ema·(1+touch_tol) (touched EMA) AND bar bullish
  (close>open) AND close > EMA. Enter long. Stop = current low − 0.1·ATR; target 2×.

**Setup #5 Trade-for-Failure (fade a failed break, in trend direction):**
- **TFF-A (barrier-close, faithful):** EMA up; SL = lowest low over `tff_lookback`=20 bars (excluding last 2); a bar
  within last `tff_recent`=3 broke below SL (low < SL); current bar closes back ABOVE SL AND is bullish (failure
  confirmed). Enter long. Stop = min low during the break − 0.1·ATR; target 2×.
- **TFF-B (regime-agnostic mean-reversion):** SAME false-break-reclaim geometry as A (broke prior 20-bar low in
  the last 3, closed back above, bullish) but **NO EMA/dominance filter** — fade any false break either side. Stop =
  break extreme − 0.1·ATR; target 2×. Attribution: A vs B isolates whether the fade edge NEEDS the trend context
  (Volman-faithful "fade a counter-trend break") or is just generic false-break mean-reversion.

## 3. UNIVERSE / FRAMES / OOS (same lockbox discipline)
BTC 15m TRAIN 2020-01→2022-12 / TEST 2023-01→2026-06 (+ TEST split into halves). BTC 5m TEST 2026-H1 as a
faithfulness cross-check. ETH 15m TEST as an out-of-symbol robustness check. Any threshold tuned → TRAIN only.
(All params above are a-priori; intent = NO tuning. If a detector fires <30 on multi-year TEST, note inconclusive.)

## 4. METRIC (owner's bar + passive quality)
Headline = **net total_return (after fees)** + **max_drawdown (survival)**. Also PF, expectancy, win-rate (vs 33.3%),
n, both-TEST-halves, MAR. NO buy-and-hold gate. Additionally report **TAKER vs MAKER** return (passive-robustness:
an edge that only survives on maker fills, like candlestick, is fragile — flag it).

## 5. KILL-CRITERION (pre-committed) — the ANTI-BIAS gate is central
Per setup, PASS requires **BOTH variants** to clear on BTC 15m TEST: net `total_return > 0` after TAKER fees AND
`profit_factor > 1.1` AND `n ≥ 30` AND max_drawdown < 60% (survival) AND net-positive in BOTH TEST halves. 
- If BOTH variants pass → real, implementation-robust edge → forward-paper candidate.
- If only ONE variant passes → implementation-luck / bias → NOT a discovery; report honestly, do not deploy.
- If NEITHER → setup has no mechanical auto-edge; combined with combi, strengthens "mechanical Volman = no auto-alpha."
Maker-only survival (positive maker / negative taker) = fragile → flag, not a pass for "passive income".
NO "just one more filter" after seeing results (fresh pre-reg if any redesign).

## 6. FAITHFULNESS NOTES (disclosed)
Entry lag (next-open) conservative. Discretionary exits omitted (hard bracket = conservative floor). "Second-break
M/W", "harmony", "technical test at last S/R" are approximated by the crisp rules above — these are honest proxies,
not the full discretionary read (flagged). PBR/TFF long-described; code is symmetric for shorts.
