# Al Brooks — BATCH pre-registration (breadth scan, momentum/breakout first)

> **STATUS 2026-07-02: LINE CLOSED (owner call).** Built+tested 4 models (S1 H2/L2, breakout_pullback, failed_breakout,
> ii_breakout) → all NO AUTO-EDGE; fee-sensitivity confirms maker doesn't rescue (gross ~breakeven). #4-tier reversal
> setups (#5 wedge, #6 double-bottom, #6 MM) **NOT PURSUED** (foregone). Verdict + pivot options: `al-brooks-backtest-log.md`.

> Owner directive 2026-07-02: the 4 books hold ~dozens of setups → want dozens of models. Approach chosen:
> **fast batch, breakout/momentum FIRST**, streamlined pre-reg (this one shared doc), only escalate a NET-POSITIVE
> setup to the full QA honesty-gate. Discipline preserved: a-priori params (frozen below), TEST-lockbox, shared
> kill-criterion, prod-engine only, TAKER, owner's-bar. Reuses the S1 infra (state-gate, ABC/structure helpers,
> buy-stop-confirmation entry, OOS harness). Reference: `al-brooks-reference.md`; S1 result: `al-brooks-backtest-log.md`.

## Shared protocol (all batch models)
- Engine: `hlbot.cli backtest`, BTC 15m, binance, **TAKER 4.5bps + 2bps slip**, guardian max_dd 100%, max_concurrent 1.
- Split: TRAIN 2020-01→2022-12 (sanity) · TEST-h1 2023-01→2024-06 · TEST-h2 2024-07→2026-06 (lockbox).
- Entry realized as **buy/sell-STOP confirmation → market fill next open** (same look-ahead-free/pessimistic model as
  S1, QA-approved a85c385). Exit: primary **1:1**; robustness **2:1** + **trailing 2×ATR** (Brooks' real ride).
- **Market-state hard-gate reused** (EMA20 slope+side, not-barbwire); `state_gate` flag for A/B attribution.
- **Kill-criterion (per model):** net>0 on TRAIN + BOTH TEST halves at the primary, win-rate above the bracket's
  geometric break-even, n≥30/TEST-half (else INCONCLUSIVE), survival (max_dd<100%). A>>B margin for gated models.
- **Only a model that PASSES → QA honesty-gate.** Failing models are logged with the null; no per-model countersign
  (owner-approved streamlining) but the a-priori spec here IS the pre-registration.

## Prior (honest): the S1/Volman/Wyckoff null
Every crisp mechanization so far is zero-info + taker-fee-doomed. The pullback/mean-revert family is most exposed. The
**breakout/momentum family is the structurally-different bet** (enter WITH the move / fade a trapped breakout), so it
gets priority. Expectation is still modest — we're hunting the 1–2 that clear fees, not assuming many will.

## Setup roster (a-priori specs; frozen). Status tracked in al-brooks-backtest-log.md.
### Momentum / breakout (FIRST)
1. **breakout_pullback (S2)** — bull state; a strong trend-bar breakout (body>1×ATR) above the last swing high; a
   1–5-bar shallow pullback that HOLDS above the breakout level; buy-stop above the last pullback-bar high. Stop below
   min(pullback low, breakout level) capped 2×ATR. Mirror short. [BUILDING]
2. **failed_breakout / one-tick-failure** — a breakout of a swing high that FAILS (pokes above then closes back below
   within ≤3 bars → trapped longs); sell-stop below the failure bar (fade the trap, Brooks "trade the trap"). Mirror.
   State gate OPTIONAL (traps occur in ranges too) → test gate-on and gate-off. [QUEUED]
3. **ii_breakout** — two consecutive inside bars (ii); buy-stop above / sell-stop below the ii range in the state
   direction. Stop other side of the ii. [QUEUED]
### Reversal-adjacent (SECOND)
4. **wedge_3push** — 3 pushes up into a converging wedge + trendline break → short the reversal (mirror). [QUEUED]
5. **double_bottom_pullback** — 3-push bottom, 3rd push fails to make a new low, at support → buy. Mirror top. [QUEUED]
6. **measured_move_continuation** — after a breakout leg, target = leg height projected; enter the breakout-pullback,
   exit at the measured move. [QUEUED — variant of #1 with MM target.]

## Notes
- Reversal setups (#4/#5) are trap-prone (§5.3) — lower prior; included for catalog completeness per owner's breadth ask.
- If a whole family reproduces the S1 null, that is itself a strong, reportable finding (not wasted): it bounds what
  mechanical TA can do on BTC/ETH under taker fees. Mainnet OFF throughout; no live until a winner clears QA.
