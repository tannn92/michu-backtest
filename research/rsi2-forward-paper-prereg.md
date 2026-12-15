# rsi2_meanrev — FORWARD-PAPER pre-registration (a-priori, frozen 2026-07-02)

> Authority: QA honesty-gate (2026-07-02) promoted `rsi2_meanrev` to forward-paper ONLY (REAL signal, NOT deploy).
> Owner approved this direction. **No live. Mainnet OFF.** This doc is frozen BEFORE the paper run starts; any change
> after start = a NEW hypothesis requiring a fresh pre-reg + fresh out-of-sample window.

## Hypothesis (the ONE thing this run tests)
The rsi2 maker edge is 100%-dependent on the maker entry (QA: taker-forced = −53…−95% blow-up in every cell). The
backtest assumes a resting post-only limit fills **100% of the time price touches it (low ≤ signal-close)**, with no
queue-position / adverse-selection / post-only-reject modeling. **H1: with the REAL maker fill-rate observed in live
paper, ETH rsi2 is still net-positive after maker fees + survives.** H0: real fills are low/biased enough that the edge
evaporates. This is a fill-REALITY test, not a new-alpha test.

## Frozen design (a-priori — DO NOT change mid-run)
- **Symbol: ETH ONLY.** BTC is excluded a-priori (OOS-h2 −16%/breakeven, edge was ETH-concentrated). No BTC in this run.
- **Strategy/params FROZEN:** `rsi2_meanrev`, TF **1h**, MAKER post-only limit at signal-bar close, `limit_good_bars=1`
  (cancel after 1 bar), `rsi_len=2, oversold=10, exit_level=60, trend_sma=200, sl_lookback=10, rr=2.0`. With-trend only
  (long dip when close>SMA200 / short rip when close<SMA200). Fees taker 4.5 / maker 1.5 / slip 2bps. Guardian max_dd
  100% of starting equity (#033), risk_per_trade_pct as in the paper config.
- **NO param tuning, NO regime gate in THIS run.** (A BTC regime/vol gate, if ever pursued, is a separate pre-reg,
  fit a-priori not to the −16% bleed.) The point here is to measure fill-reality on the frozen ETH candidate.

## PRIMARY metric (make-or-break, pre-committed — per QA countersign C3)
The economically robust criterion (generalizes beyond one window's price-path) is the **blended EFFECTIVE ENTRY COST vs
the ~3.5bps break-even** (Core F2 pinned BE≈3.5bps; maker fee 1.5bps ⇒ true margin only ~2bps):
1. **Effective entry cost (bps)** = maker-fee + the bps-equivalent drag of missed/adverse/partial fills (adverse selection
   of the filled subset). **Edge is erased if effective entry cost ≳ 3bps** (i.e. eats the ~2bps margin). PRIMARY pass
   requires effective cost **materially < 3.5bps** with a survival margin.
2. **Realized maker fill-rate** = fills / (limit orders placed & touched-per-backtest), logged live vs the backtest's
   implicit 100%-on-touch. Diagnostic + gates C4 below.
3. **Net PnL after real maker fees**, ETH, over the window (necessary but window-path-dependent → secondary to #1).

## Pre-committed PASS / KILL (no forking-path)
- **KILL** if, over the window: effective entry cost ≥ 3.5bps (edge erased) OR net PnL ≤ 0 after real maker fees at
  Phase-2 fidelity, OR blow-up / guardian halt (blow-up = KILL immediately, any phase).
- **INCONCLUSIVE → extend ONCE** if filled-trade count n < 30 at window end, OR realized fill-rate below the a-priori
  MIN-FILL-RATE floor **F_min** (C4: below F_min ⇒ filled population is a tiny adverse-selected subset, not conclusive).
  Re-evaluate at extended end with the same rule; still failing → too fill-starved to be viable. **F_min frozen a-priori
  by Core+QA alongside ε/dwell (C1), with rationale — NOT tuned.**
- **PROVISIONAL Phase-1 PASS** (penetration-conservative, NOT certified): effective cost < 3.5bps AND net > 0 AND n ≥ 30
  AND fill-rate ≥ F_min AND survived — under the Phase-1 penetration gate ONLY. This is NOT a real-fill-rate pass.
- **CERTIFIED PASS-to-#014** requires **Phase-2 (L2 queue-aware) certification** of the real fill-rate (C2: penetration
  models "did price cross the limit", NOT "were you filled by queue-rank at the stale price" = the DOMINANT post-only
  risk). Phase-2 is **MANDATORY before any PASS-to-#014, not just if Phase-1 is borderline.** #014 never runs on Phase-1
  alone. Even a certified pass earns only a DEEPER live-readiness review (#014, new max_dd semantics) — **never auto-live.**
- **Window:** pre-commit ≥ 30 calendar days OR until n≥30 filled ETH trades, whichever LATER. Start timestamp recorded at
  deploy; no cherry-picking the end.
- **No-op guard (C1):** if the frozen Phase-1 gate yields realized fill-rate ≈100%, the gate is a NO-OP (not conservative)
  → the "conservative→strong-PASS" premise collapses → MUST escalate to Phase-2; do NOT treat as a conservative pass.

## Measurement mechanism (RESOLVED 2026-07-02 — Core audit `docs/maker-fill-audit.md`)
Core audit finding: the sim maker-fill model is basically faithful (price-improvement gap tiny ~5.6% of profit); the edge
is entirely maker-fee-harvest (taker-forced −56.9%, break-even ~3.5bps). The real risk is the **live maker fill-RATE**,
which the backtest's 100%-on-touch (low≤limit) assumption over-states. Infra fact: `hyperliquid.py` has no post-only TIF,
no signing key, and there is NO L2 feed in-repo — so both L2 and testnet require new Data infra. Phased, cheap-first:

- **PHASE-1 (chosen mechanism, Core-only, no new infra): penetration-gated fill.** `fill_resting` upgraded behind a flag
  (default byte-identical) from "fill on TOUCH (low≤limit)" → "fill only when price PENETRATES the limit by ≥ ε with
  dwell", using the live 1m sub-bar already streamed to the paper DataFeed. Gives a **conservative, under-counting,
  mainnet-representative** fill-rate estimate that unblocks the run now. Logs the 5 fields per signal (limit, price,
  touched-backtest, filled-real, delay, post-only-reject?).
  - **ε + dwell FROZEN A-PRIORI with documented microstructure rationale (Core sets, QA countersigns), NOT tuned to flip
    PASS/KILL.** **REJECTED: ε=1 tick on the 1h bar (C1) — it is a NO-OP** (the 1h low is already min of 60 1m-lows, so
    strict-through-1tick leaves fill-rate ≈100%; it does not measure sub-100% fills). The gate MUST produce a genuinely
    <100% fill-rate on a documented queue-attrition rationale, via **1m-DWELL** (fill only when ≥ N one-minute sub-bars
    trade AT/THROUGH the limit within the good_bars window; PM-proposed N=1 as a conservative floor — Core to confirm it
    actually yields fill-rate materially <100%, else raise N / add depth) OR **penetration-DEPTH in bps**. Core also pins
    **F_min** (C4 min-fill-rate floor) with the same rationale. Frozen before run; unchanged after.
- **PHASE-2 (MANDATORY to certify — C2, not just if borderline): L2 queue-aware on mainnet read-only** (mainnet execution
  stays OFF). Penetration (Phase-1) models "did price cross the limit", NOT "were you filled by queue-rank at the stale
  price" — the DOMINANT post-only fill risk. So Phase-2 L2 is REQUIRED to certify the real fill-rate before any PASS-to-#014.
  Testnet is NOT a fill-rate source (thin book) — only validates post-only-reject plumbing before any live step.

## Phase gating (a-priori — supersedes a naive KILL-asymmetry; per C1/C2)
- Phase-1 conservative-penetration result is **provisional only**: a Phase-1 net>0 (effective cost<3.5bps, n≥30, fill-rate≥F_min)
  is a PROVISIONAL pass that authorizes building/running **Phase-2**, NOT a certified pass and NOT #014.
- Phase-1 net≤0 / borderline is **NOT an auto-KILL** (conservative under-count may be too harsh) → escalate to Phase-2.
- If Phase-1 fill-rate ≈100% → gate is a NO-OP (C1) → the conservative premise fails → escalate to Phase-2 regardless.
- **CERTIFIED PASS or KILL is decided at Phase-2 (L2 fidelity):** certified pass (effective cost<3.5bps, net>0, fill-rate≥F_min,
  survived) → #014 deeper review (never auto-live); Phase-2 net≤0 or cost≥3.5bps → KILL. Blow-up / guardian halt at ANY
  phase = KILL immediately.

## Guardrails
Mainnet OFF the entire run. No real capital. Params frozen. This pre-reg is immutable once the run starts; the result
(pass or kill) is reported honestly either way — a KILL is a valid, informative outcome (bounds maker-strategy viability
on HL), not a failure to hide.
