# Al Brooks — backtest log

## ═══ FOLLOW-UP 2026-07-02 (owner: test higher-TF + STOCKS; suspicious nothing profits) ═══
Owner (rightly) suspicious of a universal null + noted we tested the WRONG asset class (Brooks = Emini/stocks, not
crypto). Ran higher-TF (crypto) and STOCKS. **Verdict: still no ALPHA — the one "profit" is beta/survivorship, fails B&H.**

**Higher-TF crypto (TAKER, TEST halves):** fee×frequency mechanism confirmed — losses shrank ~5–10× on 1h/4h vs 15m
(S1 −19/−24% → −3.5/−6.4%). breakout_pullback@1h TEST-h1 +3.3%/PF1.37/win60% (n71) but TEST-h2 −11% → not robust;
4h n too low (5–23) → inconclusive. No pass.

**STOCKS (14 mega-caps, daily, pooled, TAKER 4.5bps conservative):**
| model | TRAIN 16-20 | TEST 21-26 | note |
|---|---|---|---|
| breakout_pullback | +0.4% (n104, PF1.10, win60) | **+14.9%** (n114, PF1.68, win52) | both positive — but... |
| al_brooks_h2 (S1) | −1.7% (n28) | +4.4% (n27) | n<30, mixed → inconclusive |

**★ THE KILLER — buy-and-hold benchmark (owner's-bar):** equal-weight B&H of the same 14 stocks 2021→2026 = **+229.4%**
(NVDA +1393%, GOOGL +313%, XOM +307%, JPM +201%…). breakout_pullback made **+14.9%** = **~6% of B&H, a ~15× UNDER-
performance.** The positive nominal return is **long-bias beta in a bull market on survivor stocks**, NOT alpha. Fails
the owner's-bar (beat B&H) catastrophically. Confounds: survivorship (universe = today's winners), long-only-in-bull,
thin daily n. A market-neutral / non-survivor / short-capable test would remove the beta — direction is unambiguous: no alpha.

**Meta-conclusion (crypto ALL TFs + stocks):** the mechanical auto-version of Brooks has **no alpha vs the honest
bar** anywhere tested. Owner's suspicion vindicated — not from a harness bug (fable independent audit running to confirm),
but as a real (hard) result: mechanized discretionary TA doesn't beat holding. Does NOT mean Brooks is useless for a
discretionary human. (Fable audit verdict pending; will note if it finds any artifact.)

## ═══════════ LINE CLOSED — 2026-07-02 (owner call: chốt line, pivot) ═══════════
**Al Brooks mechanical auto-line = NO AUTO-EDGE. Closed.** 4 models mechanized from the 4 books through the production
engine with full pre-reg discipline (S1 al_brooks_h2 H2/L2 pullback; breakout_pullback; failed_breakout; ii_breakout).
**All 4 net-negative on TRAIN + both TEST halves**, win-rate at/below the 1:1 geometric break-even; S1 also fails at
2:1 and trailing; the fade-everywhere models (failed_breakout, S1-B) blow up (−98…−100%) from firing thousands of
coin-flip trades into fees.
**Fee-sensitivity (the decisive test):** at ZERO fees the models are only ~break-even (PF 1.00–1.06) ⇒ the entry is
**~zero-info gross** — there is essentially no edge to rescue. **Maker (1.5bps) does NOT cross into profit** (cuts the
loss ~3–4× but stays negative), and stop entries can't obtain maker fills anyway. So it is "gross-breakeven +
fee-killed", robust across exit (1:1/2:1/trailing) and fee (taker/maker/zero) regimes.
**Attribution (the one positive):** the market-state hard-gate is a **real, large bleed-reducer** (cuts trade count
~10×, converts −94% blow-ups into −20…−31% controlled losses) — validated Brooks essence #6 / "H2/L2-in-range = noise".
It is a **reusable building block, not an edge.**
**Not pursued** (line closed before, foregone given 4/4 + fee result): #5 wedge/3-push, #6 double-bottom-pullback
(reversal-adjacent, lower prior, trap-prone). Roster: `al-brooks-batch-prereg.md`.
**Meaning:** consistent with Volman R1–R3, Wyckoff, xs_momentum, candlestick(taker) — **crisp mechanization of a
discretionary, dynamically-managed TA method on BTC/ETH 15m under realistic fees has no mechanical auto-alpha; the fee
is the executioner.** This does NOT falsify Brooks' discretionary trading. Owner's passive-income auto-model bar: not
met by any Al Brooks setup. **Pivot options handed to owner:** higher timeframe (1h/4h, fewer trades), limit-native
setups (range-fade / limit-at-EMA → maker achievable + faithful), or leave mechanical-TA. Mainnet OFF throughout.
No QA honesty-gate needed (no winner). Salvage = the state-gate infra.
════════════════════════════════════════════════════════════════════════════════


## ═══ BATCH LEADERBOARD (breadth scan, momentum-first) — PRIMARY 1:1, S1-A-style gate unless noted ═══
Owner asked for dozens of models from the 4 books. Streamlined batch (`al-brooks-batch-prereg.md`); a model PASSES only
if net>0 TRAIN+both TEST halves at 1:1 with win>BE + n≥30 + survival. **Only a PASS → QA honesty-gate.**

| # | model | family | TRAIN | TEST-h1 | TEST-h2 | win% (BE50) | verdict |
|---|---|---|---|---|---|---|---|
| 1 | al_brooks_h2 (H2/L2) | pullback | −31% | −19% | −24% | 37–45 | **FAIL** (also 2:1 & trailing) |
| 2 | breakout_pullback (S2) | momentum | −74% | −42% | −54% | 40–48 | **FAIL** |
| 3 | failed_breakout | trap-fade | −99.6% | −97.7% | −99.6% | 47–50 | **FAIL** (blow-up, n=2k–4.4k) |
| 4 | ii_breakout | contraction | −53% | −37% | −44% | 41–47 | **FAIL** |
| 5 | wedge_3push | reversal | _running_ | | | | _pending_ |

**Pattern (4/4, decisive):** every model net-negative on TRAIN + both TEST halves, **win-rate at/below the 1:1
geometric break-even (50%)** — the zero-info + taker-fee-doomed signature, identical to S1/Volman/Wyckoff, now
reproduced across FOUR distinct setup families (pullback, momentum-breakout, trap-fade, contraction). The
gate-off/fade-everywhere models (failed_breakout, S1-B) additionally **blow up** (−98…−100%) from firing thousands of
coin-flip trades into taker fees. This is strong evidence that **crisp mechanical entry of Al Brooks setups on BTC 15m
under taker fees has no auto-edge** — the fee is the executioner, exactly as Brooks' own "6-tick-to-net-4-tick" math
predicts. (Detail per model below.)

### Fee-sensitivity (answers "would MAKER rescue it?") — NO. TEST-halves, 1:1:
| model / window | taker 4.5bps | maker 1.5bps | zero-fee |
|---|---|---|---|
| S1-A H2/L2 · TEST-h1 | −19.1% | −5.5% (PF0.84) | +0.2% (PF1.01) |
| S1-A H2/L2 · TEST-h2 | −23.7% | −7.1% (PF0.86) | −0.01% (PF1.00) |
| breakout_pullback · TEST-h1 | −42.2% | −11.0% (PF0.96) | +4.6% (PF1.06) |

**Decomposition:** at ZERO fees the models are ~break-even (PF 1.00–1.06) → the entry is **~zero-info gross** (not
strongly anti-predictive, but essentially no edge). Maker (1.5bps) cuts the loss ~3–4× but does **NOT cross into
profit** — the razor-thin gross edge can't carry even the maker fee. So it is **"gross ~breakeven + fee-killed", not
pure fee-doom**: maker isn't a rescue because there is no edge to rescue. And **stop entries can't obtain maker fills
anyway** (a stop takes liquidity), so maker isn't even mechanically available to these setups. Fee unit = bps: 4.5bps
= 0.045%/side (realistic HL taker), ~0.13%/round-trip incl. slippage — small, but fatal to a zero-edge, high-frequency
entry (Brooks' "6-tick-to-net-4-tick").

---

# S1 with-trend H2/L2 — detail

> Pre-reg: `research/al-brooks-s1-prereg.md` (QA full countersign ebdd950; entry-model A approved a85c385;
> F1/F2 reconciled). Prod-engine (`hlbot.cli backtest`), BTC 15m, binance data 2020→2026-06, **TAKER 4.5bps +
> 2bps slippage**, guardian max_dd 100%, max_concurrent 1. PRIMARY bracket = **1:1** (sole pass/fail); 2:1 = robustness.
> Split: TRAIN 2020-01→2022-12 (sanity, params a-priori) · TEST-h1 2023-01→2024-06 · TEST-h2 2024-07→2026-06 (lockbox).

## S1 R1 — PRIMARY 1:1 (decisive) — 2026-07-02

| variant | window | trades | win% | return | PF | maxDD |
|---|---|---:|---:|---:|---:|---:|
| **S1-A** (state-gate ON) | TRAIN   | 174 | 44.8 | −31.0% | 0.57 | 31% |
| **S1-A** | TEST-h1 | 65 | 36.9 | −19.1% | 0.46 | 20% |
| **S1-A** | TEST-h2 | 99 | 42.4 | −23.7% | 0.54 | 24% |
| **S1-B** (state-gate OFF) | TRAIN   | 1526 | 47.7 | −93.8% | 0.61 | 94% |
| **S1-B** | TEST-h1 | 757 | 38.7 | −90.7% | 0.49 | 91% |
| **S1-B** | TEST-h2 | 888 | 40.3 | −93.2% | 0.44 | 93% |

## CANDIDATE VERDICT (pending QA honesty-gate): **S1 FAILS — no auto-edge.**
Against the pre-registered kill-criterion (§7):
1. **Net > 0 on TRAIN + both TEST halves (1:1)? NO.** S1-A is net-negative in every window (−19% … −31%). **FAIL.**
2. **A >> B by margin? YES (but both negative).** The state gate is a **large, real effect** — it cuts trade count
   ~10× (174 vs 1526 on TRAIN) and turns B's −91…−94% blow-up into A's controlled −19…−31% loss. This **confirms
   Brooks essence #6 / "H2/L2 in a range = noise"**: firing everywhere (B) bleeds catastrophically; the gate suppresses
   the worst. But the gate is **not sufficient to reach positive expectancy.**
3. **Win-rate > 50% at 1:1? NO.** S1-A win 37–45% across all windows — **below the 1:1 geometric break-even (50%)**,
   nowhere near the a-priori ~60% bucket. This is the "trigger carries little/no predictive info net of fees" signature
   (same shape as Volman/Wyckoff), not a bracket-tuning issue (PF 0.46–0.57 is far from 1.0).
4. **Survival:** S1-A survives (maxDD 20–31%, no blow-up); **S1-B nearly ruins** (maxDD 90–94%) from over-firing.
5. **n ≥ 30 for S1-A each TEST half? YES** (65, 99) → **CONCLUSIVE, not inconclusive.**

## FAITHFULNESS-FIRST read (per QA hypothesis #1 — did the mechanization drop context?)
- The **state gate worked as designed** (attribution is strong) — the loss is NOT "H2 firing in a range". So the null
  is not explained by a loose gate.
- Remaining faithful caveats (do NOT rescue the verdict, but bound the claim):
  - **Fixed 1:1 bracket ≠ Brooks' real management** (take ½ at 2R, trail below higher-low, breakeven-after-retest). The
    edge may live in the *dynamic exit*, which a fixed bracket cannot express (§5.2 honest flag). A trailing-exit round
    is the one remaining faithful variant worth a look IF warranted.
  - **Trigger-anchored bracket + N+1-open fill** makes realized R:R deviate from nominal 1:1 (pessimistic when the open
    gaps past the trigger); QA to compute realized EV from actual fills. But PF 0.46–0.57 is too far from 1.0 for fill
    mechanics alone to explain.
- **Conclusion:** this is a null on the *mechanized with-trend H2/L2 + hard state gate + fixed 1:1 bracket, taker*, NOT
  a falsification of Brooks' discretionary method. Same pattern as Volman/Wyckoff: crisp auto-entry of a discretionary,
  dynamically-managed method ⇒ no mechanical auto-alpha. The **state gate is a validated bleed-reducer** and a reusable
  building block; the **entry trigger + fixed bracket has no edge net of taker fees.**

## 2:1 ROBUSTNESS (S1-A) — 2026-07-02 — DOES NOT RESCUE; confirms zero-info trigger

| window | trades | win% | BE(33.3%) | return | PF | maxDD |
|---|---:|---:|---:|---:|---:|---:|
| TRAIN   | 184 | 34.2 | 33.3 | −30.6% | 0.69 | 32% |
| TEST-h1 | 77 | 36.4 | 33.3 | −17.2% | 0.66 | 18% |
| TEST-h2 | 103 | 31.1 | 33.3 | −27.2% | 0.54 | 27% |

**Zero-info signature across BOTH brackets (the decisive read).** Compare each bracket's win-rate to its geometric
break-even: **1:1 → BE 50%, actual 37–45% (at/below); 2:1 → BE 33.3%, actual 31–36% (at/below).** The win-rate tracks
the bracket's break-even line as the target moves — i.e. **the entry carries essentially no predictive information**;
the bracket just plays out its own geometry and taker fees push it negative. This is the same "tell" that closed
Volman R3. **The bracket choice does NOT flip the verdict** — 1:1 and 2:1 both fail the same way. (This corrects the
earlier over-reliance on the 1:1 primary: the user rightly flagged that 1:1 is scalp-like and near coin-flip
break-even for a with-trend method; running the faithful 2:1 confirms the null rather than lifting it.)

## TRAILING exit (Brooks' real with-trend management) — S1-A, trail_atr_k=2.0 — 2026-07-02

| window | trades | win% | return | PF | maxDD |
|---|---:|---:|---:|---:|---:|
| TRAIN   | 190 | 24.7 | −24.7% | 0.82 | 29% |
| TEST-h1 | 77 | 26.0 | **−8.5%** | **1.03** | 17% |
| TEST-h2 | 102 | 21.6 | −30.3% | 0.43 | 30% |

Trailing gives the **best PF of any exit** (0.82 / 1.03 / 0.43 vs 1:1's 0.57 / 0.46 / 0.54) — the classic
trend-following shape: win-rate falls to **21–26%** but a few big winners carry it. This is exactly the "let the winner
run" edge the with-trend method is supposed to have. **But it still net-loses in all 3 windows**, and the single window
where the gross edge appears (TEST-h1 **gross PF 1.03** = gross ~breakeven) is **turned negative (−8.5%) by taker fees
alone** — Brooks' own "6-tick move to net a 4-tick scalp" cost, realized. One marginal window is not an edge; TRAIN and
TEST-h2 are clearly negative. (Stop-entry = taker by nature, so maker fills are not available to rescue the fee drag.)

## ═══ FINAL VERDICT — S1 R1: NO AUTO-EDGE (airtight across all exit regimes). Pending QA honesty-gate. ═══
S1-A (mechanized with-trend H2/L2 + hard state gate) is **net-negative on TRAIN + both TEST halves under ALL THREE exit
regimes** — fixed 1:1, fixed 2:1, and the faithful trailing trend-ride:

| exit | TRAIN | TEST-h1 | TEST-h2 | signature |
|---|---|---|---|---|
| fixed 1:1 | −31% | −19% | −24% | win 37–45% ≤ BE 50% |
| fixed 2:1 | −31% | −17% | −27% | win 31–36% ≈ BE 33% |
| trailing 2×ATR | −25% | −8.5% | −30% | PF↑ but fee-doomed |

**The bracket/exit choice does NOT flip the verdict** (this is the airtight answer to "was 1:1 a bad choice?" — yes it
was scalp-like, but 2:1 and trailing fail too). The **entry trigger carries no predictive information** (win-rate tracks
each bracket's geometric break-even; trailing's edge is gross-marginal and fee-killed). This is the **same null as
Volman R1–R3 and Wyckoff**: a faithful *mechanization* of a discretionary, context-read method has no mechanical
auto-alpha, and taker fees are the executioner.

**What IS established (not null):** the **market-state hard-gate is a real, large effect** — it cut trade count ~10×
and converted S1-B's −91…−94% blow-up into S1-A's controlled −17…−31% (validates Brooks essence #6 / "H2/L2 in a range =
noise"). It is a **reusable, validated building block**, not an edge by itself.

**NOT a falsification of Brooks** — it falsifies this faithful-but-mechanical auto-entry. Brooks' real edge (discretionary
always-in read, signal-bar/context selectivity, dynamic scale-out) does not reduce to a crisp auto-trigger. Owner's-bar
for a passive-income auto-model: **S1 does not meet it.**

## NEXT
- **QA honesty-gate** (send now): reproduce all cells, verify TAKER+slippage, TEST-lockbox, A>>B margin, realized-EV
  from actual fills (trigger-anchored disclosure), zero-info signature, survival. No edge is claimed until QA signs.
- If QA confirms → **close S1 R1** honestly. The with-trend Al Brooks auto-line joins Volman/Wyckoff as "no mechanical
  auto-alpha; state-gate salvageable as infra." Reversal setups (S3) remain lower-priority (trap-prone). Mainnet OFF.

## NEXT
- QA honesty-gate: reproduce numbers, verify TAKER/slippage/lockbox, A>>B margin, realized-EV-from-fill, survival.
- If QA confirms: **close S1 R1** honestly (no auto-edge; state gate validated). Decide whether a **trailing-exit variant**
  (Brooks' real management) is worth one more faithful round before closing the with-trend line. Reversal setups (S3)
  remain lower-priority (trap-prone). Mainnet OFF throughout.

---

## INDEPENDENT AUDIT (2026-07-02, fable-5, own instrumented rig) — no-edge CONFIRMED, harness SOUND
Owner suspected the harness might be rigged-to-lose ("sao cả bộ sách ko lãi, nghi quá"). Verdict: **suspicion NOT warranted.**
- **Reproduced prod exactly:** S1-A TEST-h1 n=65/win36.9%/−19.1%/PF0.461; zero-fee cells match too. Deterministic, real.
- **Decisive counterfactual (fable's own rig):** fairest fill (stop fills AT trigger, no dropped signals, TP-first):
  | variant | al_brooks_h2 | breakout_pullback |
  |---|---|---|
  | trigger-fill zero-fee | **win 50.0% / +0.3% / PF 1.016** | win 52.0% / +7.1% / PF 1.087 |
  | trigger-fill taker | −19.0% / PF 0.517 | −39.9% / PF 0.716 |
  Zero-fee win-rate sits **exactly on the 1:1 break-even (50.0%)** → **null is a property of the SIGNAL, not the harness.**
- **5 quirks found, all EV-neutral or FLATTER the strat** (opposite of rigged): N+1-open fill mildly favorable (−0.009R);
  per-trade PnL excludes entry fee (inflates win/PF); no look-ahead. Harness produces winners when edge exists (BOPB@1h +3.3%).
- **Fee math fully explains the gap:** tight-15m-stop sizing → notional 2-5× equity → ~13bps/rt = large fraction of R × 65-290 trades.
- **Real minor bug (worth fixing, EV-neutral):** manager.py validates bracket vs confirm-bar CLOSE not the TRIGGER → drops
  strongest breakouts (12/77 S1, 29/319 BOPB). Sent to Risk.

## FAIR MIXED-REGIME B&H TEST (owner demand: "tìm đoạn có cả up+down") — verdict STRENGTHENED
| window (regime) | strategy | strat maxDD | B&H return | B&H maxDD |
|---|---|---|---|---|
| BTC1h bear 2021-11..2022-12 | BOPB −8.2% (win35.6%) / S1 −2.3% (win50%) | 4-10% | **−72.8%** | −77% |
| BTC1h full-cycle 2021..2024 | −15.1% (Sharpe −0.81) | 19.6% | +219% | −77% |
| stock mixed 2018..2023 | +4.7% (Sharpe +0.32) | 4.0% | +270% | −47% |
Reading: strategy's ONLY skill = not-losing-big-in-a-crash (great capital preservation vs B&H), but achieved by trading
little + coinflip (win 35-50% @1:1), NOT alpha. Loses on total-return everywhere; loses/ties risk-adjusted (cash beats
negative-Sharpe BTC). Mixed-regime removes the "unfair bull B&H" objection → confirms no-edge more strongly.

## NEXT DIRECTION (owner call 2026-07-02): maker/limit-native + higher-TF
The two structural levers with real room (per fable + prior candlestick_reversal maker edge): (1) **limit-native entries**
that can REST as maker orders (mean-reversion / range-fade, not stop-chased breakouts → maker 1.5bps instead of taker 4.5);
(2) **higher TF (4h/1d)** where fee-per-R shrinks 4-16×. Stop-entry families are taker-doomed by construction — abandon.
