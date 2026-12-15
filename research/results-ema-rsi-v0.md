# First end-to-end backtest — EMA-RSI v0 (SESSION-002)

**Milestone:** the full pipeline ran end-to-end on **real** market data —
data_store (Binance 1m) → DataFeed → EmaRsiStrategy → RiskManager → SimBroker →
Guardian → metrics → HTML/CSV report. Backtest path == live path (decision #001).

## Setup
- Data: Binance 1m, **3 days** (~4319 bars/symbol), BTC + ETH, ingested read-only.
- Strategy: EMA 9/21 + RSI-14 (defaults), target-exposure semantics.
- Risk: 1.5%/trade, 5x cap, SL 1.0% / TP 2.0%; SimBroker taker 4.5bps + 2bps slippage.
- Start equity $10,000/symbol; Guardian budget $200.

## Results (per symbol, separate runs)
| Symbol | Bars | Trades | Final eq | Return | Win rate | Profit factor | Sharpe | Halted |
|--------|------|--------|----------|--------|----------|---------------|--------|--------|
| BTC    | 4319 | 14     | 9,796.97 | -2.03% | 14.3%    | 0.13          | -26.5  | **yes** |
| ETH    | 4319 | 20     | 9,795.79 | -2.04% | 15.0%    | 0.32          | -20.9  | **yes** |

## Read
- ✅ **Pipeline + safety validated on real data.** Both runs hit the Guardian
  SAFE-HALT: session loss reached ~$200 (final eq ≈ $9,797 ≈ -$203) and the engine
  cancelled + closed + latched halt — the $200 guardrail demonstrably works on real data.
- ❌ **Strategy v0 is unprofitable** on this sample — exactly what a naive baseline is
  expected to show, and why we backtest before risking capital. Low win rate + profit
  factor < 1 ⇒ it whipsaws on 1m and fees/slippage erode it.

## Why it loses (hypotheses → next experiments)
1. **Over-trading on 1m noise.** EMA 9/21 flips often; each flip pays fees+slippage.
   → Try higher base TF (5m/15m) or a higher-TF trend gate (multi-TF, deferred #011).
2. **No cost-awareness / min-edge filter.** Enter only when expected move > round-trip cost.
3. **RSI band may be too permissive.** Tighten entry (e.g. require RSI momentum + pullback).
4. **No regime filter.** Trend-following dies in chop → add an ADX/volatility gate.
5. **Param robustness.** Run a small walk-forward sweep (keep ≤4 knobs; watch overfit).

## Next (Quant)
- Add a 2nd baseline (breakout/Donchian) for comparison.
- Longer history (weeks) + walk-forward before trusting any param set.
- Then a cost-filtered, higher-TF variant. Goal: profit factor > 1 net of fees on
  out-of-sample before paper.

---
## v1 iteration — timeframe sweep + hold/hysteresis (10 days, research budget)

Research backtest (Guardian budget raised so the $200 *live* cap doesn't truncate edge
evaluation — the $200 invariant still governs live trading).

**Timeframe sweep (v0 target-exposure):**
| TF  | Return | PF   | Win rate | Trades |
|-----|--------|------|----------|--------|
| 1m  | -91.7% | 0.24 | 20%      | 3197   |
| 5m  | -40.4% | 0.53 | 24%      | 636    |
| 15m | -20.3% | 0.56 | 28%      | 204    |

→ Higher TF = far fewer trades = less fee bleed. 1m is unusable (whipsaw + fees).

**hold=True (v1 hysteresis: ride through RSI noise, exit only on EMA trend flip):**
| TF  | mode | Return | PF   | Trades |
|-----|------|--------|------|--------|
| 5m  | v0   | -40.4% | 0.53 | 636    |
| 5m  | hold | -20.6% | **0.71** | 303 |
| 15m | v0   | -20.3% | 0.56 | 204    |
| 15m | hold | -19.8% | 0.50 | 112    |

**Conclusion:** the diagnosis (over-trading/fee bleed) was right — PF climbed 0.24 → **0.71**
(best: 5m + hold). Still **< 1 (unprofitable)**: over this 10-day sample the market looks
choppy/ranging, which kills a pure trend-follower. **Next:** add a regime filter (only trade
when trending — ADX / realized-vol gate) and a cost/min-edge gate; test over a longer + more
varied window; add a breakout baseline for comparison. Target: PF > 1 net of fees out-of-sample
before paper.

---
## v2 — ADX regime filter (5m, hold=True, 10d)
Only enter when ADX >= adx_min (a real trend exists); exits/holds never blocked.

| adx_min | Return | PF   | Win rate | Trades |
|---------|--------|------|----------|--------|
| 0 (off) | -20.6% | 0.71 | 22%      | 303    |
| 15      | -18.8% | 0.74 | 25%      | 248    |
| 20      | -18.2% | 0.73 | 26%      | 190    |
| **25**  | **-15.3%** | **0.74** | **31%** | 138 |
| 30      | -20.5% | 0.50 | 27%      | 100 (too few) |

**Cumulative progress:** PF 0.24 (1m v0) → 0.71 (5m hold) → **0.74 (5m hold adx25, wr 31%)**.
Every filter behaves as designed (fewer, higher-quality trades). **Still < 1** on this window.

## Key insight → next experiment
A well-filtered trend-follower *still* loses here ⇒ the 10-day BTC/ETH regime is likely
**choppy / mean-reverting**, where trend-following structurally bleeds. Strong hypothesis:
a **mean-reversion** strategy (fade RSI extremes / band touches) may be *profitable on the
same data*. Next tick: implement a mean-reversion baseline and A/B it on this window — if MR
wins where TF loses, it confirms the regime and gives us a real candidate. Also: fetch a
longer, more varied window (incl. trending stretches) to evaluate TF fairly.

---
## v3 — Mean-reversion baseline + robustness (HONEST: avoided an overfit trap)

New strategy `mean_reversion` (fade RSI extremes: long <30, short >70, exit at 50).

**10-day window, by timeframe (research budget):**
| Strategy            | TF  | Return | PF   | Win rate | Trades |
|---------------------|-----|--------|------|----------|--------|
| ema_rsi hold adx25  | 5m  | -15.3% | 0.74 | 31%      | 138    |
| mean_reversion      | 5m  | -3.9%  | 0.81 | 54%      | 112    |
| **mean_reversion**  | 15m | **+3.0%** | **1.59** | 57% | 40 |
| mean_reversion      | 1m  | -10.4% | 0.59 | 49%      | 440    |

The 15m MR looked profitable — but 40 trades is a tiny sample. **Robustness check (30 days):**
| Strategy            | TF  | Return | PF   | Win rate | Trades | maxDD |
|---------------------|-----|--------|------|----------|--------|-------|
| mean_reversion      | 15m | -4.5%  | 0.87 | 44%      | 132    | 10%   |
| ema_rsi hold adx25  | 15m | -35.7% | 0.71 | 26%      | 193    | 48%   |

**Conclusion (honest):**
- The +3% / PF 1.59 on 10 days did **NOT hold up** over 30 days (PF 0.87, -4.5%). It was
  sample-specific — a classic short-window overfit. Checking saved us from chasing noise.
- BUT mean-reversion is **structurally far better** than trend-following on BTC/ETH intraday
  here: PF 0.87 vs 0.71, drawdown **10% vs 48%**, double the win rate. The regime really is
  mean-reverting — TF is the wrong tool.
- **No strategy is profitable net of fees over 30 days yet.** Do NOT go to paper/live.

**Next (the promising path): regime-SWITCHING.** Use ADX (already built) to pick the tool:
trade mean-reversion when ADX is low (ranging), trend-following when ADX is high (trending).
Plus: tune MR thresholds, add a band/z-score entry, walk-forward across several windows.
Target: PF > 1 net of fees out-of-sample on ≥30 days before even discussing paper.

---
## v4 — ADX regime-switching (HONEST: it did NOT help) + strategic synthesis

`regime_switch`: ADX >= switch → trend-follower; else → mean-reversion. 30 days, 15m:
| Strategy              | Return | PF   | Win rate | maxDD |
|-----------------------|--------|------|----------|-------|
| **mean_reversion**    | **-4.5%** | **0.87** | 44% | **10%** |
| ema_rsi hold adx25    | -35.7% | 0.71 | 26%      | 48%   |
| regime_switch sw15    | -36.8% | 0.77 | 29%      | 49%   |
| regime_switch sw20    | -42.4% | 0.70 | 30%      | 54%   |
| regime_switch sw25    | -35.1% | 0.71 | 29%      | 48%   |

Switching made it **worse** — high ADX reintroduces the losing trend leg (high ADX ≠
profitable trend on BTC/ETH 15m; strong moves here still mean-revert). Pure mean-reversion
remains the least-bad.

## Strategic synthesis (the honest state after a full strategy sweep)
Across 1m–15m, trend/hold/ADX/mean-reversion/regime-switch, **no simple-TA config is
profitable net of fees over 30 days.** Best is mean-reversion (PF 0.87, DD 10%) — close, but
< 1. The recurring killer is the **~13 bps round-trip cost** (4.5 bps taker + 2 bps slippage,
×2) on intraday trades that each capture only a small move.

**Biggest levers next (in order):**
1. **Cut fees: maker/limit fills.** HL maker is **1.5 bps vs 4.5 taker** — passive entries
   could roughly halve cost drag. Needs SimBroker maker-fill modeling (resting limit at the
   band) — coordinate with Core. This alone might push mean-reversion's PF over 1.
2. **Fewer, higher-conviction trades** (stronger entry filter; require a minimum expected
   move > cost) — raise expectancy per trade.
3. **Reconsider scope** if 1–3 don't clear fees: this is the honest signal that *simple TA on
   BTC/ETH intraday may not have net edge* — we'd revisit timeframe/assets or the whole thesis.

**Bottom line for the user:** the machine works and is honest; the *alpha* isn't there yet.
We are correctly NOT going to paper/live. Recommend trying maker-fill modeling next.

---
## v5 — Fee what-if: the signal, not the fees (decisive)

Mean-reversion, 15m, 30 days, varying cost:
| Cost                    | Return | PF   |
|-------------------------|--------|------|
| taker 4.5 + slip 2 (now)| -4.5%  | 0.87 |
| maker 1.5 + slip 0      | -1.2%  | 0.97 |
| **zero cost (ceiling)** | **-0.07%** | **1.00** |

**Even at ZERO cost the strategy is only breakeven (PF 1.00).** So cutting fees (maker fills)
helps but cannot make it profitable — the **gross signal has ~no edge** on BTC/ETH 15m in this
window. The bottleneck is alpha, not execution cost. Building maker mechanics is therefore NOT
the priority.

## Revised plan (honest, evidence-led)
1. **Walk-forward across several disjoint windows** before concluding anything global — this is
   one recent (possibly low-vol) 30-day window; a trending window might favor TF. Confirm whether
   *any* simple-TA config has *consistent* edge or it's purely regime-luck.
2. **If still edgeless: change the signal class, not the knobs.** Candidates that aren't pure
   price-TA: funding-rate extremes (perp-specific, Data already ships funding), order-book
   imbalance / order-flow, cross-exchange basis, volatility-breakout with asymmetric exits.
3. This is a genuine **decision point for the user**: the *machine* is complete, validated, and
   safe; the *alpha* from simple TA isn't there. Worth choosing direction (more signal research
   vs different markets/timeframe vs accept) together.

---
## v6 — WALK-FORWARD across 4 disjoint 21-day windows (15m) — DEFINITIVE

| Window (days ago) | MR PF | MR ret | MR maxDD | TF PF | TF ret | TF maxDD |
|-------------------|-------|--------|----------|-------|--------|----------|
| 28–7   | 0.62 | -7.0%  | 10%  | 0.81 | -20.6% | 37% |
| 49–28  | **1.12** | -0.2% | 3%  | 0.81 | -9.4%  | 15% |
| 70–49  | 0.87 | -1.6%  | 3%   | 0.66 | -16.9% | 17% |
| 91–70  | 0.66 | -6.7%  | 9%   | 0.81 | -14.6% | 21% |

**Mean-reversion PF:** 0.62 / 1.12 / 0.87 / 0.66 — only **1 of 4 windows > 1**; the rest lose.
Inconsistent, regime-dependent, **no reliable edge**. **Trend-following:** 0.66–0.81 — *consistently*
loses, and with 2–4× the drawdown of MR.

### Definitive conclusion (after a full, walk-forward sweep)
Simple price-TA (EMA/RSI/ADX/mean-reversion/regime-switch, 1m–15m) has **no consistent positive
edge net of fees** on BTC/ETH intraday across these regimes. Mean-reversion is reliably the
**least-bad** (low drawdown, occasional profitable window) but not a money-maker. This is robust,
not a one-window fluke.

### Recommendation
Stop tuning simple price-TA — the evidence is now strong. Two honest paths:
1. **Different signal class** (the real lever): funding-rate extremes (perp-specific; Data has the
   series), order-book imbalance / order-flow, cross-exchange basis, or a volatility-breakout with
   asymmetric exits. These are *structurally* different sources of edge, not knobs on the same idea.
2. **Or accept** that liquid-major intraday is efficiently priced for simple TA and revisit scope
   (slower horizon, alt markets, or market-making/maker-rebate capture instead of directional).
This is a **decision for the user**. The system is complete & safe; the next move is a *strategy
thesis* choice, best made together. I'll prototype option (1)'s funding signal as a probe meanwhile.

---
## v7 — Funding-rate signal: FIRST REAL EDGE (probe, 45d, BTC+ETH, hourly)

Tested *before* building infra: does a funding extreme predict forward return? (fade thesis:
high funding = crowded longs → expect price down; low/negative funding → expect up.)

| Asset | H=1h corr | H=4h | H=8h | H=24h | fade-spread @8h |
|-------|-----------|------|------|-------|-----------------|
| BTC   | -0.08 | -0.18 | **-0.19** | -0.15 | **+0.52%** |
| ETH   | -0.05 | -0.11 | **-0.17** | -0.07 | +0.52% |

`corr(funding, forward_return)` is **consistently negative** across both assets and all
horizons — i.e. the fade edge is **real and directional**, strongest at ~8h hold. The
quintile fade-spread (low-funding fwd − high-funding fwd) is positive everywhere, ~0.5% at 8h.
Unlike price-TA (corr ~0), this is a genuine signal. **And it's perp-specific**: fading high
funding while SHORT also *collects* the funding payment — a second edge on top of the price move.

**Caveats (stay honest):** 45 days, in-sample, one period; corr ~0.17 is weak (real but
modest); ~8h hold (not a 1m scalp). Must walk-forward + backtest net of fees + funding before
trusting.

**Next:** build a `funding_fade` strategy (rolling-zscore funding extreme → fade, ~8h hold,
funding accrual ON so the short collects funding), backtest net of costs, walk-forward. This is
the first evidence-backed candidate — pursue it.

---
## v8 — Funding-fade strategy: looked great in-sample, FAILED walk-forward (overfit)

Built `funding_fade` (rolling-z funding extreme → fade, ~8h holds, funding accrual ON, 1h bars).

**In-sample (the SAME 45d window the probe used):** ret **+4.45%**, **PF 1.37**, 48 trades —
looked like a real edge. (Funding collected only ~$17; the price-fade is the driver.)

**Walk-forward (4 disjoint 21d windows):**
| Window (days ago) | Return | PF   | maxDD |
|-------------------|--------|------|-------|
| 28–7   | -35.5% | 0.45 | 36% |
| 49–28  | -0.3%  | 1.10 | 10% |
| 70–49  | -10.5% | 0.68 | 14% |
| 91–70 (OOS) | -13.4% | 0.67 | 14% |

Only **1 of 4** windows > 1; average losing; one window -35%. The in-sample +4.45%/PF 1.37 was
**data-snooped** — the probe found the signal *on the 45d window* and a backtest on that same
window confirmed it circularly. Out-of-sample it does **not** generalise.

### Hard-won conclusion (after price-TA AND funding)
Two independent signal classes — simple price-TA and funding-fade — both **fail honest
walk-forward**. The probe-level funding correlation (-0.17) was real but too weak / too
regime-dependent to survive net of fees out-of-sample. **No robust, deployable edge found.**

The process is working exactly as intended: it keeps rejecting false positives that a naive
"good backtest → go live" approach would have deployed (and lost money on).

### Honest options for the user (this is now clearly a thesis/scope decision)
1. **Accept that simple/medium signals on BTC/ETH are efficiently priced** for retail-grade
   data, and pivot the *game*: market-making / maker-rebate capture, or a much slower horizon.
2. **Get a better data edge**: L2 order-book / order-flow, liquidations, cross-venue basis,
   on-chain flows — signals not in OHLCV+funding.
3. **Stop here on alpha** and treat michu as a complete, safe execution+backtest platform that's
   ready the moment a genuine edge is identified.
Recommend pausing the autonomous signal-grind and choosing direction together — the platform is
done; the alpha question now needs a human thesis, not more knob-turning.

---
## v9 — Higher timeframes (1h/4h/1d) + Awesome Oscillator (user-requested)

**Existing strategies on 1h/1d (walk-forward):** no consistent PF>1. 1h ema_rsi had one lucky
window (PF 1.27) but failed others (0.71); 1d was worse (trend-follow -80%, all windows <1).
Higher timeframe does NOT create edge on BTC/ETH.

**Awesome Oscillator (Bill Williams, zero-line crossover)** — per a user article. AO =
SMA(median,5) - SMA(median,34); LONG while AO>0, SHORT while AO<0:
| TF | Full | walk-forward PF | trades | maxDD |
|----|------|-----------------|--------|-------|
| 1h | -86% | 1.00/0.71/1.02 | 1375 | 93% |
| 4h | -98% | 0.94/0.95/0.69 | 1690 | 99% |
| 1d | -99.6% | 0.62/0.65/0.67 | 1216 | 100% |

**Catastrophic** — AO oscillates around 0 → the zero-cross flips long/short almost every bar
(~1690 trades / 2190 bars at 4h), so fees + SL whipsaw wipe the account (~99% drawdown). The
crudest trend-flip oscillator; worse than EMA-cross. Saucer/Twin-Peaks (divergence) are
discretionary and deferred — not pursued given every trend signal fails here.

**Cumulative verdict:** every classic price-TA signal tested (EMA/RSI/ADX/MR/regime-switch/AO),
across 1m–1d, fails honest walk-forward on BTC/ETH. The conclusion is now very robust.

---
## v10 — SMC strategy 3 (Asian-session fakeout), first-pass config SL/TP

5m BTC+ETH. 45-day window looked great (PF 1.57; walk-forward 2.00/0.93/2.12) but the **120-day
deep validation tempered it**:
| Test | Result |
|------|--------|
| Full 120d | +1.4%, PF 1.08 (~breakeven) |
| Walk-forward 6×20d | PF 1.90/0.99/0.47/0.84/1.62/0.67 — **2/6 windows >1, median 0.99** |
| BTC only (120d) | +28.5%, **PF 1.45** (81 trades, DD 13%) |
| ETH only (120d) | **-20%, PF 0.83** |

**Honest read:** the 45-day excitement was a favourable recent slice; over 120d it's ~breakeven,
and the edge is **concentrated in BTC** (ETH loses). Not a confirmed robust edge. BUT: (a) BTC-only
is genuinely positive on a decent sample; (b) this is first-pass with fixed %% SL/TP — the strategy's
real edge depends on **structure-based stops (below the sweep) + R:R**, which needs the seam (#016).
So: finish the seam → build faithful SL/TP version → re-test; also test the other two SMC strategies
(impulse+OB, liquidity sweep+CHoCH) before any verdict. Best price-based candidate so far, but
unconfirmed.

## v11 — SMC strategy 2 (impulse + order block), first-pass config SL/TP
15m/1h BTC+ETH: full -28%/-30%, PF 0.39/0.22, very few trades (some windows 0-1). **Poor — but an
unfair proxy:** the OB strategy's edge is structure SL (beyond the OB) + TP at liquidity (R:R 1:3-5);
fixed %% SL/TP misrepresents it. Verdict deferred to the faithful version (seam #016 mapping). Strategy
now emits structure SL/TP on entry (activates once RiskManager maps Signal levels).

---
## v12 — FAITHFUL SMC (structure SL/TP via #016) — decisive, all 3 fail

With RiskManager mapping the strategies' structure-based SL/TP (#016):
| Strategy | TF | Result |
|----------|----|----|
| asian_session | 5m 120d | **-89%, PF 0.58, win 11%, 0/6 windows >1** (BTC -63%, ETH -70%) |
| impulse_ob | 15m 90d | -39%, PF 0.42/0.59/1.02 |
| liquidity_sweep_choch | 5m 45d | -65%, PF 0.63 |

**Paradox:** faithful (structure stops) is WORSE than first-pass (config 1% stop) — asian win
rate collapsed 38%→11%. **Diagnosis:** entry at the close-back bar sits right on the swept level,
so the structure stop is microscopic → noise stops it out. The config-%% version gave the trade
room (→ breakeven, BTC-concentrated). So the realistic range for these SMC implementations is
**breakeven (loose stop) → catastrophic (tight stop)** — no robust edge.

**One untested refinement:** true SMC enters on a LIMIT *retest* (pullback to FVG/50%), giving a
better entry far from the stop — needs the resting-limit (Core building). But given (a) the best
variant is only breakeven, (b) win rate ~38% even with room, and (c) ~10 strategy/variant tests
across price-TA + price-action now all fail walk-forward, the evidence that BTC/ETH intraday is
efficiently priced for retail-grade signals is now very strong.

## OVERALL VERDICT (price-TA + price-action SMC)
No robust, deployable edge found on BTC/ETH across: EMA/RSI/ADX/mean-reversion/regime-switch/AO
(indicators) and liquidity-sweep/CHoCH, impulse/order-block, Asian-session (price-action), over
1m–1d, walk-forward + per-symbol. The platform + the honest test methodology are the deliverable;
the alpha needs a different game/market/data — a user thesis decision.

---
## v13 — Candlestick reversal + context filters (user spec) — BEST & most balanced yet

Engulfing/Pinbar/Star ONLY at key levels, filtered by HTF trend (EMA200 1h) + volume. 15m, 120d.
| Config | Return | PF | win | trades |
|--------|--------|----|-----|--------|
| **full filters** | -7.9% | **1.06** | **48%** | 84 |
| BTC only | -5.0% | 1.04 | 48% | 42 |
| ETH only | -2.9% | 1.07 | 48% | 42 |
| walk-forward 4x30d | — | 1.77/0.93/1.03/0.80 (2/4 >1) | | |

**Ablation — the filters do enormous work (validates the user's survival rule):**
| Remove | Return | trades |
|--------|--------|--------|
| trend | -43% | 213 |
| volume | -82% | 438 |
| ALL filters | -98% | 1075 |

The context filters turn a -98% over-trading disaster into ~breakeven. **Best result of the whole
search:** win rate 48% (vs 11-38% before), **balanced across BTC & ETH** (not one-symbol), PF ~1.06.
Genuinely close — but **still breakeven, not profitable net of fees**. Gap looks fee-driven (PF
gross >1, net ~0). Fee/R:R what-if + maker-entry (resting-limit #016) are the principled next tests.
This is the first candidate worth careful, non-overfit follow-up.

## v14 — Candlestick R:R + fees (BREAKTHROUGH, in-sample) — needs walk-forward
Full-filter candlestick reversal, 15m 120d. **Fees were the gap; R:R was too low.**
- Fee (rr1.5): taker -7.9%/PF1.06 → maker +13.7%/PF1.24 → zero-cost +23%/PF1.30.
- R:R sweep (TAKER fees): rr1.0 PF0.98 → rr1.5 PF1.06 → **rr2.0 +11%/PF1.28** → **rr3.0 +28%/PF1.42** (win 57%→38%).
At R:R 2-3 it's profitable even at taker fees. Both user insights (context filters + higher R:R for
reversals) validated. **CAVEAT: in-sample on one 120d window — selecting rr3.0 here is overfit risk.**
Walk-forward (out-of-sample) + per-symbol validation REQUIRED before belief.

## v15 — Candlestick reversal: WALK-FORWARD VALIDATED (first real candidate) ✅
Full-filter candlestick reversal, 15m, R:R 3.0, TAKER fees, 6×20d OUT-OF-SAMPLE windows:
PF 0.67/2.11/1.06/1.16/2.66/2.44 → **5/6 windows PF>1, median 2.11**. rr2.0: 4/6, median 1.63.
Maker fees: rr2.0 **4/4 windows**. Per-symbol BTC rr3.0 +24%/PF1.66 (balanced w/ ETH).
**First strategy to survive honest out-of-sample walk-forward, profitable at taker fees, balanced
across symbols.** Driven by the user's two insights: context filters (HTF trend + level + volume;
ablation: -98%→-8%) + high R:R for reversals.
CAVEATS (still): small samples (6-16 trades/window, ~80/120d); only 120 days (one regime band);
backtest not live. NEXT: validate on 6-12 months (multiple regimes); then paper-trade (user online +
gates). Modest but real edge (median PF ~1.6-2.1).

## v16 — Candlestick 12-MONTH walk-forward (multi-regime) — real but MODEST edge
15m+1h, rr3.0, taker, 11 monthly OOS windows: PF 1.02/1.26/1.32/2.68/2.01/0.71/0.48/0.99/1.16/0.92/1.21.
**~8/11 months PF>1.** Full 380d: **+9.13%, PF 1.16, win 32%, maxDD 37%.**
HONEST: a genuine positive edge across a full year + both symbols (first strategy to do this), BUT
**modest** (full-year PF 1.16, not the recent-120d PF 2.11 — that was a favourable slice) with a clear
bad 2-month regime (-11%, -17%) and a 37% yearly drawdown. TF matrix: 15m+1h = 4/4 windows; 5m+1h and
15m+4h gave 0 trades = warmup/pre-roll DATA ARTIFACT (inconclusive, not a real fail — needs more
pre-roll history to test).
VERDICT: real, modest, regime-dependent edge. Candidate for PAPER-TRADING (user online + gates, small
size, expect drawdowns) — NOT a confident large deploy. Next: QA coverage for candles/strategy; maker
entries; longer history; honest expectations.
## v17 — TF matrix blocked by Context window (technical)
5m+1h and 15m+4h give 0 trades because Context history_window=1500 < bars needed for HTF EMA200 on those
TFs (5m needs 2400, 15m+4h needs 3200). Untested, not failed. 15m+1h (needs 900) is the validated config.
To test faster TFs: raise history_window (Core).

## v18 — R-ratchet trailing stop vs fixed-3R (user idea) — a WASH
Sim on candlestick entries (15m, anti-lookahead, net~fees): at +1R move SL to entry, +2R lock +1R, ...
+10R take profit, vs fixed +3R/-1R.
- BTC 120d: fixed +19.9R vs ratchet +17.7R. ETH: +7.3R vs +7.7R. Walk-forward BTC: ratchet wins 3/4 but
  loses one badly. **Roughly equivalent — within noise; ratchet does NOT raise expectancy.**
- Tradeoff: ratchet captures big winners (uncapped to 10R) but gets stopped at BE/+1R on pullbacks that
  would've reached +3R, and re-trades more (extra fees). Net wash.
VERDICT: not worth the engine complexity (trailing stop in SimBroker) for no expectancy gain. Fixed-3R
is simpler and equal. (Ratchet may lower per-trade variance/drawdown at equal expectancy — a
risk-smoothing, not money, benefit.)

## v19 — Maker-entry mechanics (candlestick) — viable, ~99% fill
Limit-at-close entry (maker_entry=True) vs market, same TAKER fee, rr3.0 15m 120d:
market +38.2%/PF1.48/82tr vs maker +39.4%/PF1.51/81tr. **Fill rate ~99% (81/82)** — reversal bars
almost always pull back to the close next bar, so the post-only limit fills; missed fills negligible.
At equal fee they're equal; once SimBroker charges MAKER on limit fills (Core TASK-014), the entry leg
pays ~1.5bps vs 4.5+2 slippage (~5.5bps saved/trade) → a clean cost reduction on the already-profitable
candidate. Maker entry is a free improvement (same trades, cheaper entry). Faithful uplift pending Core fee-by-type.

## v20 — Maker entry (Core fee-by-type) — PRELIMINARY (lifecycle caveat)
Faithful fee (limit→maker1.5, stop→taker4.5): MAKER vs MARKET, candlestick rr3.0 15m.
120d: market +38%/PF1.48/DD20% vs maker +50%/PF1.50/DD17%. 380d: market +20%/PF1.20/DD37% vs
**maker +67.5%/PF1.26/DD30%.** Maker looks like a big uplift + lower DD.
**BUT NOT TRUSTWORTHY YET:** engine does NOT cancel a resting limit when the strategy returns FLAT, so
unfilled 1-bar limits LINGER and fill late at stale prices (inflated fill rate / wrong-bar entries).
The +67% is optimistic. Fix in progress: limit-entry valid exactly 1 bar, else cancel (Core/Risk).
Re-run after fix for the TRUE maker number. (Honest backtest > pretty number.)

## v21 — HONEST MAKER (1-bar limit, fees correct) — FINAL CANDIDATE
candlestick reversal 15m + 1h trend, R:R3, filters (trend+level+volume), maker entry (limit_good_bars=1):
| Window | market(taker) | maker(honest) |
|--------|---------------|---------------|
| 120d   | +38%/PF1.48/DD20% | +44%/PF1.46/DD17% |
| 380d (12mo) | +20%/PF1.20/DD37% | **+63%/PF1.25/DD30%** |
| walk-forward 12mo | 7/12 PF>1 (med 1.16) | ~8/12 (med 1.22) |
Inflation from the lifecycle bug was small (~4-6%); the maker uplift is REAL — mostly fee-saving
compounded over a continuous year + lower drawdown (per-trade PF gain is modest 1.20→1.25).
**VERDICT: a genuine, honestly-validated, MODEST edge** — the first of the whole search. Built from the
user's insights: context filters + high R:R + maker entries. Caveats: PF 1.25 modest; 30% yearly DD;
small monthly samples; backtest≠live. NEXT GATE: paper-trade (user online + $200 Guardian).

## v23 — Generalization test (candlestick on top-liquidity HL alts) — does NOT generalize
candlestick rr3 15m 120d taker, per-alt: SOL -16%/PF0.82, ZEC -14%/0.74, AAVE -30%/0.59, WLD -10%/0.87,
JTO -8%/0.96, NEAR +3%/1.09, XRP -16%/0.82. **1/7 alts PF>1 (NEAR, marginal). 6/7 lose; alt win rates
20-29% (< BTC/ETH 32-39%).**
**The candlestick edge is BTC/ETH-SPECIFIC — it does not generalize to liquid alts.** Two readings:
(a) plausible majors-specific edge (BTC/ETH = deepest, most institutional, distinct microstructure);
(b) raises overfit concern (an edge working on only 2 of 9 markets is a yellow flag). The 12-month BTC/ETH
walk-forward (9/12 months) is the evidence FOR; the alt failure is the caution. **Do NOT add alts to the
universe.** Keep BTC/ETH only; treat the edge as modest + majors-specific; lower confidence than pre-test.

## v24 — Low base-timeframe check (1m/3m/5m) — 15m is the sweet spot
candlestick rr3 maker, BTC+ETH 60d, trend TF adjusted to fit the 1500-bar Context:
| base+trend | ret | PF | trades | maxDD |
|------------|-----|-----|--------|-------|
| 1m+5m   | -94% | 0.62 | 1060 | 95% |
| 3m+15m  | -48% | 0.76 | 276  | 56% |
| 5m+15m  | -8%  | 1.02 | 161  | 25% |
| 5m+30m  | -5%  | 1.04 | 172  | 24% |
| **15m+1h** | **+7%** | **1.20** | 39 | **17%** |
**Monotonic: lower TF = worse** (PF falls, DD rises, trades explode — fees + noise). No lower TF is viable;
5m is ~breakeven (not worth 2x DD). The candlestick edge lives on 15m *structure*, not minute noise.
**15m + 1h remains the best and only profitable base timeframe.** (10m is not a native Binance interval.)

## v25 — 10m base (resampled from 5m) — SURPRISE: 10m+1h may beat 15m (needs validation)
candlestick rr3 maker, BTC+ETH 60d: **10m+trend1h +14.1%/PF1.24/77tr/DD15%** vs 15m+1h ref +6.7%/PF1.20/39tr.
10m+trend30m breakeven (PF1.00). So 10m+1h BEATS the 15m candidate on this 60d window (more trades = better
stats, higher return+PF, lower DD) — contradicts the monotonic low-TF degradation. The 1h trend filter is
the key (30m breakeven). CAVEAT: 60d in-sample only; 15m was validated over 12 months. Running a 10m+1h
12-month walk-forward to confirm before changing the candidate. (10m is resampled from 5m — not native
Binance, but legitimate.) If it holds OOS, 10m+1h becomes the new best config.

## v26 — 10m+1h 12-month walk-forward — the 60d surprise was OVERFIT (15m stays best)
10m+1h 380d: **-20.5%, PF 0.99, 5/12 months PF>1 (median 0.89), maxDD 64%.** The 60d +14%/PF1.24 was a
favorable recent slice — over a full year 10m+1h LOSES with a 64% drawdown, far worse than 15m+1h
(+63%/PF1.25/9-of-12/DD30%). Walk-forward caught the overfit. **15m + 1h remains the validated best config.**
Lesson reinforced: never switch on a single-window number; the multi-regime walk-forward is the arbiter.

## v27 — PM-generated MR strategies (RSI2 Connors, VWAP reversion) — FAILED
Proactively self-generated (not user-supplied). v1 taker: -100%, 2400-7500 trades (fee-bleed from
overtrading). v2 maker+stricter: best rsi2 os5 rr3 maker PF1.03 but -44%/180d/926tr; vwap PF0.88. Maker
cut trades ~60% + lifted PF 0.38→1.03 but NONE clears costs. **Both fail — no robust edge.**
**Lesson:** selectivity/confluence IS the edge — candlestick wins via multi-filter (~39 trades/yr); thin
single-signal MR (900+ trades) dies to costs even at maker. Next: BTC-ETH pairs stat-arb (market-neutral).

## v28 — BTC-ETH pairs stat-arb — real market-neutral signal, tiny magnitude (diversifier, not standalone)
Fixed PnL (dollar-neutral, frozen entry beta, risk f=0.5). 4h + z-stop + maker: -0.8 to -2.6%/380d but
win 56-57%, DD only 9-11%, and 4/4 recent walk-forward windows POSITIVE (+0.3 to +2.4%, win 58-78%). The
BTC-ETH spread genuinely mean-reverts (real statistical edge, unlike directional MR) but magnitude too
small to stand alone. **Value = a market-neutral, low-DD, low-correlation DIVERSIFIER inside the multi-model
portfolio** (pairs with the directional candlestick model). Worth a registered pair-aware strategy later.
(First prototype gave +144,000,000% = compounding bug; caught + fixed — never trust an absurd backtest.)

## v30 — Cross-sectional alt momentum (long-short, market-neutral) — STRONGEST lead, needs longer history
9 liquid names (BTC/ETH/SOL/ZEC/AAVE/WLD/JTO/NEAR/XRP), daily rebalance, long top-k / short bottom-k.
lb3 negative (short-term reversal); **lb7 L/S2 +83% / lb14 L/S2 +114%, DD 9-12%, up-days 53-56%.**
ROBUSTNESS: walk-forward halves lb7 = +10.4% / +65.8% (BOTH positive); lb14 = -1.3% / +116.9% (2nd-half
concentrated). Leave-one-out (drop any single name) stays +62% to +127% → NOT a single-name artifact.
**Most promising lead of the session: market-neutral, documented factor, survives initial robustness.**
CAVEATS (not yet a candidate): only ~131 days (one alt-momentum regime); fees optimistic (alt slippage
worse than 4.5bps); daily turnover. NEEDS: 1y+ alt history + realistic alt costs + the cross-sectional
strategy seam to become a real Model. This is where to invest next.

## v31 — Cross-sectional momentum COST-ROBUSTNESS — survives to 50bps (strong lead, only history pending)
lb14 L/S2: daily rebalance ret vs fee = 4.5bps +114% / 10 +109% / 20 +99% / 30 +90%. WEEKLY rebalance
(low turnover): +92% @4.5bps down to +76.5% @50bps round-trip — barely degrades. Momentum positions
persist → low turnover → cost-insensitive (the opposite of the thin-MR strategies that died to fees).
**Robustness scorecard: WF-halves ✅ (lb7 both +) · leave-one-out ✅ · cost-stress-to-50bps ✅ · longer
history ⏳ (only 131d — awaiting Data's 1-2y alt ingest).** Unlike the 10m mirage (died on more data), this
has passed every test run so far. Documented factor (good prior). #1 lead — validate on long history, then
register as a cross-sectional Model and consider for the portfolio (market-neutral diversifier).

## v32 — Cross-sectional momentum DECISIVE 1.5y test — VALIDATED (2nd real edge), but high DD
Self-ingested 1h ~540d for 9 names. lb14 weekly 20bps: full +374%/DD37%; lb7 +204%/DD42%; lb21 +103%/DD40%.
**Walk-forward THIRDS (lb14): +12.8% / +211% / +37.8% — ALL THREE POSITIVE across ~1.5y of regimes.**
PASSED ALL FOUR robustness axes (WF-thirds, leave-one-out, cost-to-50bps, longer-history) — the first
proactively-found signal to do so, and unlike the 10m mirage it did NOT die on more data.
**Verdict: a VALIDATED market-neutral edge — the 2nd real edge after candlestick.** HONEST CAVEAT: long-window
max drawdown 37-42% (momentum crashes — long-short book hit on both sides when the market sharply reverses).
Returns concentrated in the middle third. → Real but VOLATILE: size small. Register as a cross-sectional
Model (needs Core's PortfolioStrategy seam) + add to the multi-model portfolio as a market-neutral diversifier
to the directional candlestick (low correlation). Risk caps it via per-model allocation + $200 portfolio Guardian.

## v33 — xs-momentum DD reduction — BTC-vol crash filter helps (37%→29% DD)
On 540d: baseline lb14 wk 20bps +369%/DD37%. Vol-targeting (scale by strat realized vol) did NOT help
(+184-298%, DD 32-43%, worse ret/DD). **BTC-vol CRASH FILTER (cut exposure to 30% when BTC 20d-vol > its
80th pct) = best: +382%/DD29%/ret-DD 13.2** (vs 9.9) — keeps return, cuts the momentum-crash drawdown.
Principled (documented momentum-crash protection). Caveat: 2 params tuned in-sample → confirm OOS; 29% DD
still high → size small. Adopt the crash filter when registering CrossSectionalMomentum as a Model (#018).

## v34 — CrossSectionalMomentum PRODUCTIONIZED (xs_momentum Model via PortfolioBarEngine)
Registered as a PortfolioStrategy (#018); runs through the production engine (Core auto-detect → PortfolioBarEngine
+ PortfolioRiskManager). E2E 9-name universe, 540d, 20bps: **+195%/PF1.30/263 trades/DD56% (crash filter on)**
vs +105%/DD69% (off). The edge survives the realistic engine path (not just the standalone sim). HONESTY: the
production DD (56%) is HIGHER than the idealized standalone sim (37%) — real sizing/execution is harsher → the
"size small" caveat matters even more. 2nd edge is now a runnable Model (`hlbot portfolio` / `hlbot backtest -s xs_momentum`).

## v35 — Two-edge diversification (candlestick directional + xs_momentum market-neutral)
Daily-aligned over 400 common days: candlestick +62%/DD28%, xs_momentum +290%/DD56%. **Correlation of daily
returns = +0.07 (near-zero)** — the two edges are genuinely uncorrelated. Naive 50/50: +170%/DD41% (DD ≈ avg
of the two; modest DD benefit since xs_momentum dominates vol). Real value = the ~0 correlation: a risk-weighted
mix (small xs_momentum sleeve) improves portfolio Sharpe materially. Validates the multi-model + 2-edge thesis.
ARCHITECTURAL NOTE: a PortfolioStrategy (xs_momentum) can't nest inside the per-symbol multi-model runner
(#018: per-candle vs portfolio-bar loops) — they run as SEPARATE SLEEVES. Future enhancement: a "meta-portfolio"
that allocates across both per-symbol multi-model AND PortfolioStrategy sleeves under one capital/Guardian.

## v36 — xs_momentum crash-filter param robustness — NOT overfit
540d production engine, crash_pct {0.7,0.8,0.9} × crash_scale {0.2,0.3,0.5}: ALL 9 combos beat no-filter
(+105%/DD69%) on BOTH return (+170 to +220%) AND drawdown (53-61%). The DD/return benefit is robust across
the whole param grid → the filter is NOT knife-edge/overfit to the chosen (0.8,0.3). scale=0.2 marginally
best (DD 53%, +200-220%) but default 0.3 kept (QA-approved, conservative). DD still 53%+ → size small stands.
Closes the last open caveat on xs_momentum. Both edges (candlestick + xs_momentum) are validated, productionized,
QA-approved, robustness-checked.

## v37 — User pattern #1 Double-Tap-Fakeout — FAILS (overtrades; tight stops hunted)
sweep+reclaim with the user's SL filter (BTC1%/ETH1.5%). Loose version: -99%/1055tr. Proper double-bottom
(two swing lows, 2nd sweeps 1st 0.2-0.5%, spring): still -72 to -96%, PF 0.93-0.96, ~1000 trades, win 26-33%.
DIAGNOSIS: on 15m, "two recent lows + bullish reclaim" is COMMON noise, not predictive; the very-tight SL
(the pattern's selling point) gets hunted ~67-74% of the time → high R:R can't compensate. The sweep-reversal
family only works with HEAVY confluence (candlestick: HTF-trend + key-level + volume → ~39 trades/yr, PF1.25).
A mechanical sweep detector without that = overtrading. Mark ❌. **The valuable extract = the user's
SL-distance discipline → testing it on the VALIDATED candlestick edge (added max_sl_pct, additive/default-off).**

## v38 — User SL-distance rule on candlestick — does NOT help (slightly worse)
candlestick 15m 12mo rr3 maker: baseline +38%/PF1.19/DD30%/227tr. + SL cap BTC1%/ETH1.5%: +29%/PF1.15/DD33%/
256tr (slightly WORSE — skips some good trades; candlestick's structure stops are already well-sized). The
SL-discipline is sound for patterns with poor stops, but candlestick already embodies it → no gain. Kept the
max_sl_pct param (additive, default-off, 525 green) as an available option; default stays off.

## v39 — User pattern #3 Quasimodo — STRIKING on 1h (+833%/PF2.49), VALIDATING hard
1h: +833%/PF2.49/82 trades/win26%/DD54% (wins ~7x losses = QM's structural R:R). 15m FAILS (-67%, overtrades).
This is exactly the kind of big number that demands the 10m-mirage discipline before belief. Running: per-symbol
(BTC vs ETH) + walk-forward thirds + outlier robustness (remove top-K wins). Verdict pending — NOT a candidate
until it survives. TF-specific (15m dead) + high DD + small sample (82) are caution flags.

## v40 — Quasimodo 1h VERDICT: OUTLIER-DRIVEN MIRAGE (not an edge)
+851%/PF2.50 looked amazing BUT: per-symbol skewed (ETH +514%/PF4.48 vs BTC +58%); and the killer —
trade-PnL: ONE ETH trade = $52,404 (60% of all profit); top-3 = 97%; **remove top-5 wins → NET NEGATIVE
(-$17k).** 77/82 trades ~breakeven/loss. The whole return is 3-5 lucky outliers, not a repeatable edge.
Walk-forward thirds all-positive was misleading (each third held an outlier). **NOT deployable.** The 10m-mirage
discipline + the outlier-robustness check caught it. Mark ❌. Confirms: a big backtest number means nothing until
you check WHERE the profit comes from.

## v41 — Higher-TF sweep of user patterns #1/#3 (outlier-checked) — no robust edge at any TF
fakeout: 1h +3.8%/PF1.04/186tr (rm-top5 NEG); 4h +19.7%/PF1.56/39tr/DD14% (rm-top5 -207 ≈ breakeven →
outlier-dependent); 1d 1 trade. quasimodo: 4h -5%/PF0.95 (rm-top5 -5886); 1d 4 trades. **No timeframe turns
#1 or #3 into a robust, outlier-surviving, sufficient-sample edge.** fakeout 4h is the least-bad but its
+19.7% concentrates in ~5 of 39 trades. Higher TF reduces noise/overtrading but shrinks the sample so the
result rides on a few trades. Candlestick remains the edge across TFs.

## v42 — User pattern #2 Wedge + COMPLETE 3-pattern × multi-TF matrix — all fail
wedge: 15m -7.9%/PF0.85 (rm-top5 NEG); 1h -7.5%/PF0.53; 4h +2.2%/PF2.49 but only 4 trades (meaningless).
FULL MATRIX (12mo BTC/ETH, outlier-checked) — fakeout: 15m❌/1h fragile/4h outlier/1d 1tr; wedge: 15m❌/1h❌/4h 4tr;
quasimodo: 15m❌/1h OUTLIER-MIRAGE/4h❌/1d 4tr. **No (pattern,TF) is a robust edge.** Positive headlines are
all outlier-driven or tiny-sample. Higher TF cuts overtrading but shrinks sample → rides on a few trades.
Definitive: the 3 mechanical SMC patterns have no standalone edge on BTC/ETH at any tested TF; the validated
candlestick (same family + heavy selectivity) remains the edge. Discipline (outlier-check across TFs) = the value.

## v43 — Edges REVALIDATED on Hyperliquid data (#025, the actual venue)
candlestick 15m 50d: HL +4.2%/PF1.16/34tr vs Binance +8.3%/PF1.30/29tr (both positive; HL slightly weaker,
50d short). xs_momentum 1d 300d 9-coin: HL +211%/PF1.48/182tr vs Binance +191%/PF1.40/184tr (HL slightly
BETTER, very consistent). **Both edges hold on HL's own data → not Binance-only artifacts; backtest→live
source-mismatch is not a blocker.** HL 15m history only ~52d (candlestick gate short; collect going-forward);
HL 1d ~900d (xs_momentum gate solid). Use HL data for the pre-live gate.

## v44 — xs_momentum FULL-HL-history gate (~1000d) — REGIME-DEPENDENT, confidence LOWERED
HL 1d full ~1000d (9 coins): +84%/PF1.05/DD65%/win52%/439tr, **rm-top5 = -5152 (NEGATIVE)**. vs HL 1d 300d
+211%/PF1.48. The edge is CONCENTRATED in the recent ~300-540d alt-momentum regime; over the full ~2.7yr cycle
(incl. 2022-24 chop/bear) it's barely profitable (PF1.05), deep DD (65%), and outlier-dependent. SESSION-002's
540d validation landed on a favorable window. **Reassessment: xs_momentum is REGIME-DEPENDENT + high-variance,
NOT an all-weather edge → size very small, treat as regime-conditional.** This is the long-history HL gate
doing its job (the user's data-consistency push surfaced it). DATA CAVEAT: HL 1d "history" predates HL launch
(~2023) → early dates may be backfill/index, not real HL trading — flagged to Data to verify.

## v45 — PdhlSweep (prior-day H/L liquidity sweep) — FAILS (overtrades, sweep-reversal dead)
Binance: 15m ~750tr/-72to-93%/PF<0.9; 1h 301tr/-45%/PF0.93; rm-top5 deeply negative everywhere. Same failure
as fakeout/QM: mechanical sweep+reclaim overtrades + tight stops hunted → no edge, REGARDLESS of the level
(arbitrary swing, QM structure, or the meaningful PDH/PDL). META: liquidity-sweep reversal has NO standalone
edge on BTC/ETH; only candlestick's heavy confluence (HTF-trend + key-level + volume → ~39 trades/yr) works.
Pivoting away from sweep-reversal to a different mechanism (opening-range breakout).

## v46 — ORB (opening-range breakout) — FAILS (breakout dead on BTC/ETH MR regime)
Binance 15m: 667-727 trades, -46 to -78%, PF 0.86-0.98, rm-top5 negative. Overtrades + breakouts get faded
(MR regime), same as squeeze-breakout. Mark ❌. Confirms: breakout has no edge on BTC/ETH intraday.
META after ~13 mechanisms: only candlestick (heavy-confluence reversal-at-level) + xs_momentum (cross-sectional,
regime-dependent) work; all single-mechanism trend/breakout/sweep/thin-MR fail. BTC/ETH intraday has no easy
mechanical edge — selectivity/confluence is the only thing that turns a signal into an edge.

## v47 — trend_pullback — FAILS (overtrades); pivot to optimizing candlestick R:R
Binance 15m: 900+ trades, -58 to -88%, PF<0.95. "Near-EMA + reversal candle" not selective on 15m → overtrade.
Mark ❌. DEFINITIVE META (~14 mechanisms tested): only candlestick (heavy-confluence reversal-at-level) is a
robust mechanical edge on BTC/ETH; xs_momentum works but regime-dependent. → Best path for "strong model w/
good R:R" = optimize candlestick's R:R, not a 15th mechanism.

## v48 — Candlestick R:R OPTIMIZATION — higher R:R is materially better (rr4-5 ~2x rr3, robust)
Binance 15m 12mo maker, full filters: rr2 +0.2%/PF1.05/rm-top5 -307; rr3 +38%/PF1.19/rm-top5 +1961;
**rr4 +80.8%/PF1.29/DD34%/216tr/rm-top5 +4129; rr5 +78.8%/PF1.33/DD34%/175tr/rm-top5 +2711.** Higher R:R
roughly DOUBLES the return vs the original rr3 AND stays robust (rm-top5 strongly positive = NOT outlier-driven).
User's high-R:R intuition confirmed + extends to rr4-5. RECOMMENDED: rr4 (best return+robustness+trade count) or
rr5 (highest PF). HL confirm: rr3 holds (+4.2%); rr5 on HL 50d = -2.4%/28tr but that window is too short for a
low-win-rate/high-R:R config to realize its edge (inconclusive, not a real fail) — HL 15m only has ~50d; collect
going-forward to confirm higher rr on the venue.

## v49 — candlestick rr4 walk-forward — higher-return but HIGHER-VARIANCE (not strictly better)
rr4 WF thirds (Binance 12mo): +41%/PF1.41, **-13.6%/PF0.90/DD45%**, +49%/PF1.48. 2/3 strong but the middle
third LOSES with a 45% DD. So rr4's +80% total comes with a rough patch — low win rate (27%) means it needs the
market to deliver big winners; when it doesn't, it bleeds. **rr4 = higher-return-higher-variance, NOT strictly
better than rr3.** rr3 (+38-63%/PF1.19-1.25, 9/12 months positive, lower DD) is the more CONSISTENT config.
Recommendation: rr3 for consistency; rr4 for ~2x return IF you can size for a 45% drawdown. Honest trade-off,
not a free lunch. (User's high-R:R intuition raises return + variance together — both real.)

## v50 — HL data-quality verified: NOT backfill (xs_momentum regime-dependence confirmed on real venue)
Checked HL BTC 1d: starts 2023-10-04 (near HL launch), real volume growing by year (2023 med 484 → 2026 35240),
zero zero-volume bars. So the HL 1d history is REAL HL trading (my earlier 2022-backfill worry was wrong — the
requested startTime was 2022 but actual data begins 2023-10). → The xs_momentum full-history gate (PF1.05/DD65%/
outlier-dependent over ~2.7yr) is on REAL venue data, NOT a backfill artifact. The regime-dependence is CONFIRMED:
edge #2 was weak/breakeven over 2023-24 and only strong in the recent alt-momentum regime. Tempered assessment stands.

## v51 — xs_momentum CLEAN-HL gate REVERSES the v44 tempering (was a backfill artifact)
Data found HL backfills v=0 candles (2022-02→2023-02, 381 days) when requesting far-back startTime; fixed the
ingester to DROP n==0. RE-RAN the gate on CLEAN real HL 1d (from 2023-02-26, ~3.3yr, 9 coins, per-coin launch):
**+306%/PF1.21/533tr/win52%/DD55%, rm-top5 = +2102 (POSITIVE → NOT outlier-driven).** WF recent ~1.8yr even
stronger: +307%/PF1.33/rm-top5 +8845. vs the DIRTY gate (with backfill): +84%/PF1.05/rm-top5 -5152. → The v44
"xs_momentum regime-dependent / confidence lowered" conclusion was a BACKFILL ARTIFACT. On clean venue data,
edge #2 is a GENUINE robust edge (positive + outlier-surviving over the full 3.3yr; recent stronger). Confidence
RESTORED. Real caveat remains: DD 55% (high-variance market-neutral) → size small. Data's catch reversed a wrong
conclusion — the value of team review + honesty.

## v52 — xs_momentum PRODUCTION path confirmed (not a sim artifact); deployable number lower than sim
Production run_from_config/PortfolioBarEngine on Binance 1d, validated params: 540d +195%/PF1.30/263tr/DD56%;
1000d +128%/PF1.13/292tr/DD58%. → The production Model CAPTURES the edge (263-292 trades, solidly positive). My
daily-rebalance SIM (+374%/540d, +306%/HL) OVERSTATED magnitude vs production (+195%) — use the PRODUCTION number
as the deployable expectation. Core's HL run (9 trades/-2.85%) was a DATA-ALIGNMENT artifact: the 9-coin
intersection on HL starts late (alts launched on HL staggered, JTO 2023-12) → short common window, few rebalances.
Edge #2 confirmed in production on Binance; HL confirmation limited by HL's short/staggered alt history. DD high
(~56-58%) → size small. DEPLOYABLE expectation = production +195%/PF1.30, not the sim's +374%.

## v53 — Quasimodo swing-significance re-examination (user challenge: classics shouldn't be -heavy)
User flagged: classic patterns all heavily negative is suspicious → re-examine code/params. CORRECT instinct:
the overtrading WAS a detection bug (swing left=right=3 → 452-1000 trades = noise-matching). Swept bigger swings
(l=r 3/5/8/12) → trade count DROPPED to 9-60 (rarer = more real patterns). BUT even selective, QM still FAILS:
1h all -29 to -44%/PF<0.65/rm-top5 deeply negative; 4h swing3 +6.9%/PF1.21/17tr but rm-top5 -3178 (outlier-driven,
not real). → TWO truths: (a) the user was RIGHT the 1000-trade overtrading was a param/detection bug (fixed), and
(b) fixing it did NOT reveal a hidden edge — properly-selective Quasimodo still loses / is outlier-driven on BTC/ETH.
So it's genuinely not a mechanical edge here, not merely a code bug. Worth doing the re-examination (honest method).

## v54 — DOUBLE-TAP rescued by the param fix (user was right) — promising, validating
Re-examined per user challenge. double_tap_fakeout 1h swing=8 (vs the buggy swing=3): +39%/PF1.29/101tr/DD14%,
**rm-top5 +63 (POSITIVE → survives outlier check, barely)**. swing=5 +25.6% but rm-top5 negative. → The user was
RIGHT: my ❌ verdict was a swing-detection bug (swing=3 matched noise → overtrade). Proper swings (8) on 1h →
Double-Tap becomes a positive, outlier-surviving candidate — the FIRST user SMC pattern to do so. Wedge/QM still
fail even selective. CAVEAT: thin edge (rm-top5 just +63), one config/venue → validating (walk-forward + HL +
param neighborhood) before calling it an edge. Methodological lesson: re-examine code/params before concluding dead.

## v55 — Double-Tap validation (QA #026 battery) — MARGINAL candidate (return-plateau, outlier-patchy)
Param-neighborhood sw6-10 × rr2-3: ALL positive return (+13 to +61%, PF 1.12-1.41) = return PLATEAU. BUT rm-top5
(outlier) PATCHY — only sw6/sw8 × rr2.5-3 survive (+63 to +1739); most cells + HL go negative (profit concentrated
in few trades). WF thirds (sw8 rr2.5): -0.8%/+12%/+34% (2/3 positive, recent strong). HL 1h +7.6%/PF1.14 but
rm-top5 -1092 (outlier-driven on HL). VERDICT: the user was RIGHT — Double-Tap was a swing=3 detection bug, not dead;
fixed it's positive across all params + both venues + 2/3 WF thirds. But under the #026 battery it's MARGINAL — the
edge is thin/outlier-sensitive (fails clean bootstrap), not robust like candlestick. → upgrade from ❌ to 🔬 marginal
candidate; needs deflated-Sharpe + block-bootstrap CI + small size before trust. (QM + Wedge still genuinely fail
even selective.) CORRECTION: the earlier "all 3 SMC patterns fail" was partly a swing=3 bug for Double-Tap.

## v56 — Double-Tap #026 bootstrap — GENUINE candidate (over-corrected my 'marginal'); bootstrap ~ candlestick
Block-bootstrap (2000 resamples) of trade PnLs: double_tap 1h sw8 rr3 = SR/trade 0.144 (highest), 95% of resampled
histories profitable, 5th-pct total -$66 (near breakeven worst-case). vs candlestick rr3 (89% / -$1755) and rr4
(95% / -$225). → Under bootstrap, Double-Tap's BEST config (sw8 rr3) is AS robust as candlestick, not "marginal."
My earlier marginal verdict over-weighted the rm-top5 grid-patchiness. HONEST verdict: Double-Tap 1h sw8 rr3 is a
GENUINE candidate (bootstrap-robust, +39-58% Binance, +7.6% HL, 2/3 WF, SR/trade > candlestick). REMAINING caveat:
the param GRID is uneven (sw8/rr3 a good cell, neighbours weaker) → overfit-risk + multiple-testing deflation (70
trials) → validate further + size small; not the clean wide-plateau candlestick has. The user's re-examine challenge
turned a wrongly-buried strategy into a real 3rd directional candidate. QM + Wedge still dead even selective.

## v57 — Double-Tap FINAL ruling (QA): FAILS parameter-plateau gate (overfit spike), NOT live-ready
QA correctly overruled my "genuine candidate" upgrade: bootstrap pass (95%/-$66 = trade-ORDER robustness) is
NECESSARY but NOT SUFFICIENT. The param GRID is UNEVEN — sw8/rr3 is a good cell but neighbours (sw7,sw9) fail
outlier-check = a SPIKE, not a PLATEAU = overfit red-flag #1. Bootstrap pass does NOT rescue a param-spike (two
distinct failure modes: outlier-driven vs param-overfit). → Double-Tap FAILS the #026 parameter-plateau HARD GATE
→ NOT live-ready. FINAL honest verdict: the user's challenge correctly found Double-Tap was a swing=3 BUG (rescued
from "dead"), and its best cell bootstraps well, BUT the edge exists only at one param point (overfit) → it does
NOT pass the rigorous live-gate. candlestick + xs_momentum remain the only gate-passing edges. (QA gatekeeping
working exactly as intended; PM over-corrected, QA caught it — the #026 battery earns its keep.)

## v58 — BOTH edges PASS the #026 parameter-PLATEAU gate (research-side live-ready)
candlestick FULL grid rr2.5-4.0 × atr 14-28: ALL 12 cells PF 1.25-1.46, smooth, PEAK at rr3.0 (1.41-1.46) — a clean textbook PLATEAU ✓ (rr3 = the sweet spot; rr4 higher total-return but more variance).
xs_momentum k=2/k=3 × lookback 7-28: PF 1.02-1.36 (all cells; only k=1 weak) — PLATEAU ✓. → Both edges are robust
across a CONTINUOUS param region (not a single overfit cell like Double-Tap's sw8/rr3 spike). They formally PASS
QA's #026 parameter-plateau HARD GATE. Combined with earlier: candlestick (12mo WF 9/12 months, HL +4.2%, bootstrap
robust) + xs_momentum (production +195%/PF1.30, clean-HL +306%, WF-thirds positive, bootstrap robust) are
research-side LIVE-READY. Remaining for live: QA #014 testnet-fire + RDS provision + mainnet (agent-wallet+deposit)
+ user online. Size small (candlestick DD~30%, xs_momentum DD~56%). Double-Tap/QM/Wedge do NOT pass (spike/outlier/dead).

## v59 — DEFLATED SHARPE (López de Prado) gate RUN PROPERLY — research-clear NOT yet achieved (honest)
SESSION-004 (SOLO, PM). The #026 battery's #1 test (deflated-Sharpe) had been ASSERTED but never computed with the
real formula. Built `hlbot/backtest/deflated_sharpe.py` (PSR + DSR per Bailey & López de Prado 2012/2014; Acklam
norm-ppf; sanity-verified: norm_ppf(0.975)=1.96, pure-noise→DSR 0.02 fail, PSR monotone in n, E[maxSR] grows in N).
DSR = PSR(SR0) where SR0 = expected MAX Sharpe under the null over N trials. Gate clears at DSR > 0.95.

**candlestick (Binance 15m, 13mo 2025-05-25..2026-06-29).** Plateau RE-CONFIRMED: rr{2.5,3,4}×atr{14,21,28} all
9/9 PF>1 (1.19–1.35), ret +5.9..+12.4%. Per-trade Sharpe 0.080–0.126 (rr4 strongest). DSR on the SELECTED configs:
| config | SRhat/trade | n | skew | kurt | PSR(>0) | DSR N=9 | DSR N=70 |
| rr3/atr14 | 0.1009 | 251 | 0.74 | 1.56 | 0.951 | 0.893 ❌ | 0.842 ❌ |
| rr4/atr21 | 0.1262 | 239 | 0.98 | 1.97 | 0.981 | **0.952 ✅** | 0.922 ❌ |
→ The edge is REAL (PSR>0 ≈ 0.95–0.98) but **does NOT robustly clear DSR>0.95.** Best config (rr4) clears only when
trials are counted as the 9 plateau neighbours (DSR 0.952); under the honest session-wide trial budget (~70
mechanisms×params explored) it is 0.922 — BELOW gate. rr3 (the standing live config) fails both (0.84–0.89).
CAVEAT making this OPTIMISTIC (so the fail is conservative): Var(SR) is estimated from only the 9 clustered plateau
cells → underestimates cross-trial variance → understates SR0 → inflates DSR. A wider trial set (incl. the ~12
failed mechanisms) would RAISE SR0 and lower DSR further. Even so, it fails at N=70.

**xs_momentum — NOT REPRODUCIBLE this session (BLOCKER, no DSR computed).** Hand-assembled production config
(9-name basket, lookback14/k2, crash-on) via assemble_from_config/PortfolioBarEngine gave DEGENERATE output:
Binance 1d 729d = 30 trades / -2.2% (vs validated v34/v52 +195%/PF1.30/263tr); HL 1d 3.3y = 9 trades / -2.8%.
DIAGNOSTIC: varying lookback {7,14}, k, and max_leverage {3,5,10} produced BYTE-IDENTICAL results → the strategy
is barely trading (decide() returns {} almost always — likely basket-warmup gating with staggered alt listings, or
a config-shape mismatch vs the path that produced the validated runs). Params having ZERO effect = my invocation is
wrong, NOT necessarily the strategy. Did NOT fabricate a DSR for an un-reproduced number. MUST resolve the exact
reproducible production invocation (the `hlbot backtest -s xs_momentum` / `hlbot portfolio` path + config) before
xs_momentum can be deflated-Sharpe-gated.

**HL revalidate (#025), candlestick rr3/atr14 (HL 15m ~52d):** 33 trades, PF 1.107, +0.3%, SR/trade 0.045, DD 2%.
Positive/correct-direction on the venue but the 52d window is too short for a low-win/high-RR config to be
conclusive (known caveat; HL 15m collector running to lengthen). xs_momentum HL revalidate blocked by the repro issue above.

**HONEST VERDICT — research-clear NOT achieved.** v58's "research-side LIVE-READY" was premature: it rested on the
plateau + bootstrap, but the deflated-Sharpe (the explicit #1 anti-p-hacking test) had not actually been run. Now
run: candlestick is a real-but-borderline edge that does NOT clear DSR>0.95 at the honest trial count; xs_momentum
could not be reproduced. Neither edge is research-cleared. NOT sending QA a sign-off; handing QA the DSR module +
these results. Paths forward: (a) candlestick — more history → higher n → higher PSR/DSR (only honest way to lift a
borderline edge), or accept it as borderline + size very small; (b) xs_momentum — fix the reproducible production
path, THEN gate. No trading; $200 cap intact. This is the discipline working: a properly-run test demoted an
over-confident "live-ready" claim.

## v59 — ⚠️ CORRECTION: xs_momentum +195% was a SIM ARTIFACT — FAILS production reproduction (SESSION-004 PM caught it)
Successor PM could not reproduce +195%/263tr. Verified: xs_momentum via run_from_config (the REAL production path /
PortfolioBarEngine), 9-coin universe, lb14/k2/crashON, Binance 1d → **540d: -2.6%/PF0.96/48tr; 1000d: -2.2%/PF0.97/
30tr** (deterministic, limit_good_bars-invariant; params DO wire — lb7→6tr, lb28→4tr, k1→3tr, k3→16tr). The
"+195%/PF1.30/263tr production" label (v52) was WRONG — that number came from a STANDALONE daily-rebalance SIM
(v51 family +306-374%), NOT run_from_config. The sim idealised away the engine's basket-warmup gate. Root cause in
production: xs_momentum.decide() lines 41-42 `if ctx.bar_count(s) < warmup: return {}` gates the WHOLE basket on the
least-warmed symbol → staggered alt listings (SOL/ZEC/JTO/WLD/NEAR) suppress trading to ~30 trades/1000d (should be
hundreds). Even the parameter-plateau "pass" I logged THIS session (v56-58, PF>1) is NOT robustly reproducible (same
config now gives PF0.97). → **xs_momentum is NOT a validated edge. REMOVED from live-ready.** candlestick_reversal is
the ONLY validated edge (re-verify it via run_from_config before Deflated-Sharpe, given the sim/production gap is real).
LESSON: always validate via the PRODUCTION engine path (run_from_config), never trust a standalone sim's numbers.

## v60 — TEAM CONSENSUS: xs_momentum DEMOTED to no-edge (sim artifact); candlestick lone borderline edge
SESSION-004 close-out, PM+Core+QA converged (root-cause verified in code). Supersedes v59's "xs_momentum repro
BLOCKER" framing:
- **xs_momentum "+195%/PF1.30/263tr" = STANDALONE SIM ARTIFACT** (vectorised daily-rebalance sim, idealised, ignored
  the basket-warmup gate; ~100× inflated). The PRODUCTION path (run_from_config/PortfolioBarEngine, the SAME engine
  as live) on the validated 9-name config = **-2.2%/PF0.97/30tr (Binance 1d, lb14/k2)** → NO production edge.
- ROOT CAUSE (verified, xs_momentum.py:41-42): `decide()` returns {} for the WHOLE basket if ANY symbol has
  bar_count<warmup → staggered alt listings choke the basket → trade-count collapses + early window produces nothing.
  Compounded by poor alt data (ZEC v=0 backfill, JTO/NEAR/WLD short history) dragging the cross-section negative.
- Secondary (independent) trap: assemble_from_config does NOT thread PortfolioStrategy params (uses constructor
  defaults) → output looked invariant to lookback/k when the window started at alt-listing. Even fixed, production
  is -2.2% (warmup-gate dominates). Core to fix param-threading; QA aware.
- **PRESERVED LEAD (NOT a live candidate):** the production engine on a CLEAN liquid 3-name basket [BTC,ETH,SOL]
  gives +74%/PF1.29/Sharpe1.32/105tr (16mo). So the cross-sectional MECHANISM has signal on a clean basket — but the
  universe-dependence (9-name loses, 3-name wins) is itself a robustness red flag (echoes the earlier "doesn't
  generalise to alts" finding). This is a NEW hypothesis (different universe; a per-symbol warmup redesign would be a
  new strategy) → must pass the full #026 + DSR battery from scratch. Logged as a future research lead, NOT an edge.

**FINAL SESSION-004 verdict:** research-clear NOT achieved. xs_momentum REMOVED (no production edge). candlestick is
the lone surviving edge and is BORDERLINE — honest DSR 0.92 (N=70, full multiple-testing) < 0.95 gate; HL-revalidate
too short (52d/33tr < the ≥100-200-trade minimum). Path to clear: (a) more candlestick history → higher n → higher
PSR/DSR (the only honest lift), AND (b) lengthen HL history. DSR module APPROVED + QA-pinned (18 tests, 675 green);
canonical at hlbot/backtest/deflated_sharpe.py (Core removing its metrics.py dup). No trading; $200 cap intact.

## v61 — readiness helper REVISES root-cause: warmup-gate is MINOR; 9-name genuinely no-edge (honest)
Core shipped portfolio_readiness (hlbot/backtest/readiness.py). Ran on the 9-name Binance 1d 729d config:
decide_calls=728, **nonempty_rate 94.2%, gated_rate only 5.77%** (42 warmup bars), lt2_symbols=0. The 3-name basket
is IDENTICAL (94.2%/5.77%). → The basket-warmup gate is NOT the dominant cause of the -2.2% (it chokes only 5.77% of
bars in a sufficiently long window). decide() emits weights 94% of the time for BOTH baskets. The 9-name(-2.2%/30tr)
vs 3-name(+74%/105tr) gap is real signal-quality/universe dependence: (a) k=min(2,len//2) → 3-name trades k=1 (rotates
often → 105 closes) while 9-name k=2 is stickier (30 closes); (b) the alt cross-section genuinely LOSES in production.
The earlier "param-no-op / 2-trade" symptom was a SHORT-WINDOW artifact (window starting 2025-01-05 = exactly alt
listing → alts ~0 bars → heavy gating + <2-symbol empties), NOT a general bug — params do affect a long-enough window.
NET unchanged & stronger: xs_momentum has NO production edge (the validated 9-name basket genuinely loses; not masked
by gating). The warmup-gate remains a code-smell worth a per-symbol fix (separate task) but is not the no-edge cause.

## v62 — candlestick FULL-GRID honest DSR (QA ruling #2): decisive FAIL, not borderline
SESSION-005, PM. Re-ran the deflated-Sharpe with QA's ruling: variance from a WIDE trial grid (72 trials:
rr{2.0,2.5,3.0,3.5,4.0,5.0} × atr{10,14,21,28} × level_atr{0.3,0.5,0.75}) on Binance 15m 13mo, N=70.
- Full-grid Var(SR) = 0.00642 (vs the 9-cell plateau's 0.00027 — 24× larger, as QA predicted) → SR0 = 0.194.
- rr3/atr14/lvl0.5 (live cfg): SRhat 0.1009, n=251 → PSR(>0)=0.951 but **DSR = 0.062 (N=70)**.
- BEST cell rr5/atr28/lvl0.3: SRhat 0.1329, n=210 → PSR(>0)=0.982 but **DSR = 0.170 (N=70)**.
- 53/72 cells positive (the strategy is broadly positive), but NO cell's Sharpe survives the multiple-testing
  deflation once the HONEST cross-trial variance is used.
→ The earlier "DSR 0.92, borderline" (v59) was an ARTIFACT of estimating variance from only the clustered
plateau cells (tiny variance → tiny SR0 → inflated DSR) — exactly the optimism QA flagged. With the proper
full-grid variance, candlestick is a **decisive FAIL** (DSR 0.06–0.17 << 0.95), not borderline. The edge is
real-but-small (PF~1.2–1.35, PSR>0≈0.95–0.98) yet too weak relative to the breadth of configs searched.
**Implication:** lifting this needs a materially HIGHER per-trade Sharpe or far MORE independent observations
(history) — small tweaks won't cross 0.95. Honest verdict stands & hardens: NOT research-clear. Sent QA to re-verify.

## v63 — QA critical refinement: candlestick canNOT reach research-clear via "more history" (SRhat < SR0)
QA re-verified the full-grid DSR in the QA-pinned module (SR0=0.1925@N70, rr3 DSR=0.066, best DSR≈0.18 — all
match v62) and raised the decisive point: **SRhat (0.10–0.13) < SR0 (0.194)** → DSR < 0.5. The candlestick
per-trade Sharpe is BELOW the luck-hurdle (expected-max Sharpe) of ~70 trials. ⟹ Adding history does NOT open
a path to research-clear: more observations only narrow the confidence interval AROUND an SRhat that already
sits below the hurdle — it can't move SRhat above SR0. (v62's "needs more history" was too optimistic.) The only
honest route to a research-clear DIRECTIONAL edge is a strategy with a materially HIGHER per-trade Sharpe than
candlestick's ~0.10–0.13 — not the same edge with more data. candlestick stands as a real-but-sub-hurdle edge:
fine to PAPER-observe (the Tokyo dry-run, virtual money, independent of research-clear) but NOT live-eligible.
Robustness: kurt non-excess(1.56) vs excess(4.56) → DSR 0.066 vs 0.067 (no kurt-convention bug). QA: NOT signed.
