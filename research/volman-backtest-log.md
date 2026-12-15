# Volman price-action — backtest log

Honest running log of every Volman backtest run (mirror of `wyckoff-backtest-log.md`). Pre-reg authority:
`research/volman-combi-prereg.md`. Essence Gate: `research/volman-reference.md §0`. Prod-engine only.

---

## R3 — Pullback-Reversal (#4, PBR-A/B) + Trade-for-Failure (#5, TFF-A/B), 2 variants each — ALL FAIL → NEITHER passes

**What:** owner asked for MORE Volman setups, **2 variants/direction to guard implementation bias** (goal = passive
income). Built setup #4 (dip-to-EMA turn) + setup #5 (fade a failed break), each in a stricter-A / looser-B encoding
of the SAME essence. Pre-reg: `volman-r3-prereg.md` (committed BEFORE run 16ba8d7). Anti-bias gate = **BOTH variants
must clear** on BTC 15m TEST. Prod-engine only, TAKER fees (passive-robustness), no-op ResearchGuardian (LIVE $200 intact).

**Result (reports/volman_turns_oos.json), BTC 15m — headline TEST 2023-01→2026-06:**
| Model | window | n | RET net | PF | win% (BE 33.3%) | maxDD |
|-------|--------|---|---------|-----|-----------------|-------|
| PBR-A | TEST | 4606 | **−97.4%** | 0.66 | 33.5% | 97% |
| PBR-B | TEST | 9165 | **−100%** (blow-up) | 0.54 | 32.9% | 100% |
| TFF-A | TEST | 496 | **−21.1%** | 0.85 | 35.1% | 22% |
| TFF-B | TEST | 3851 | **−89.7%** | 0.76 | 32.9% | 90% |

(TRAIN + both TEST halves all negative for all 4 — no window is net-positive. Full grid in json.)

**The killer observation (why this is a CLEAN null, not bad luck):** win-rate sits at **≈33.3% in every window for
every variant** — exactly the geometric break-even of the fixed R:R 1:2 bracket. The entry triggers carry **zero
predictive information**; the bracket simply plays out at its own break-even rate and TAKER fees + slippage drag the
result strictly negative. PBR fires thousands of times (2.3k–9.2k trades) → fee bleed compounds to total ruin (−100%).
TFF-A is the "least-bad" only because it is the most selective (n=496, DD 22%) — but still PF 0.85, net −21%, and its
looser twin B collapses (−90%), so the anti-bias gate rejects it outright.

**Verdict (per QA countersign flags — honest scoping, NOT over-claimed):**
- **PBR-A/B (anti-bias pair, both-pass gate correct here):** both FAIL (net −97% / −100%, PF<1, all windows negative).
  Both variants agree → the null is implementation-robust, not a coding fluke. **BUT — QA FLAG 1:** PBR is a LOOSE
  proxy of setup #4 — it omits the 50–60% Fib retrace, the technical-test-at-last-S/R (ceiling magnet) and the
  buildup/stall that Volman requires (disclosed pre-reg §6). So PBR-fail does **NOT falsify pullback-reversal #4**; it
  shows the *crisp-trigger-minus-selectivity* mechanization fails — the SAME selectivity gap that sank combi. Do not
  write "setup #4 is dead."
- **TFF-A vs TFF-B (ATTRIBUTION pair — QA FLAG 2: apply attribution, NOT both-pass):** TFF-A (faithful, EMA-gated
  fade-of-counter-trend-break) net **−21%** PF 0.85; TFF-B (generic MR, no EMA) net **−90%** PF 0.76. Attribution
  table → **A fails AND B fails**: the fade has no edge *with* trend-context (A) and no edge as *generic* false-break
  MR (B). So it is neither a Volman-faithful edge nor a generic-MR edge — the crisp fade trigger is simply noise on
  BTC 15m either way. (Had A passed while B failed, that would have been a POSITIVE "fade needs trend-context" result,
  not luck — but that is not what happened.)

**Net:** the crisp mechanization of 3 Volman setups (combi #3, pullback-turn proxy #4, trade-for-failure #5) yields
**no auto-alpha**, and each fails on the SAME missing ingredient — Volman's discretionary *selectivity/context read*
(buildup, S/R harmony, pace, magnet). The killer tell is win-rate pinned at the 33.3% bracket break-even: the triggers
add zero predictive info. This does NOT prove "Volman's method is worthless" — it proves the auto-entry-minus-context
version is. Same shape as Wyckoff. No "just one more filter" (pre-reg §5). **R3 THREAD CLOSED.**

**Honest landing for the whole Volman line:** valid for a DISCRETIONARY/manual reader or a decision-support alert; no
mechanical auto-alpha found in the 3 setups mechanized so far. Owner's passive-income bar is NOT met by any Volman
auto-model. **QA honesty-gate PASS (2026-07-02, msg 002719):** reproduced all 16 cells line-by-line via prod-engine,
confirmed TAKER-not-maker + TEST-lockbox + ruff-clean + 991 pytest, validated win≈33.3%=geometric-BE tell, confirmed
PBR-B −100% is legitimate compounding-ruin (n=9165 completed, opens==closes by max_concurrent=1) not a stuck-position
bug, and both flags applied correctly. R3 closed honest.

**R:R diagnostic (post-hoc, owner Q "is 1:2 too low / is it what the book says?"):** 1:2 IS faithful (Book1: 20pip
target / 10pip stop). Swept R:R 1:1→1:5 on TFF-A + PBR-A/B over TEST to test whether a different bracket rescues them.
It does NOT — at EVERY R:R the win-rate tracks the geometric break-even `1/(1+rr)` almost exactly (TFF-A: 50.4/40.3/
35.1/26.6/22.4/19.2 vs BE 50/40/33.3/25/20/16.7; PBR sits AT or slightly BELOW BE = pure noise + fee bleed). No config
is net-positive. Higher R:R only makes it *less-bad* (fewer trades → less fee bleed; TFF-A −25.8%→−10.6%, PF 0.73→0.97
but never ≥1.0; PBR still −88%…−100% from massive over-firing). TFF-A shows a *whisper* of right-tail skew (win a hair
above BE at high rr) — too small to beat fees. Conclusion: the deficit is a **zero-info entry trigger**, not a badly
chosen bracket; R:R is the harvest, not the seed. (Contrast: candlestick_reversal uses rr3 on an *informative* trigger
→ PF>1. Same lever, opposite result — because that trigger carries edge.) Diagnostic only; nothing selected/deployed.

---

## R2 — volman_combi v2 (FAITHFUL: buildup-gate mandatory + loose-inside + frantic + adverse-magnet) — FAIL → THREAD CLOSED

**What changed vs v1:** added the mandatory buildup gate (span-based: last 6 bars within <2.0×ATR near the 25ema,
TRAIN-calibrated to ~22% of base combis — frequency not PnL, TEST untouched) + loose-inside (p115) + frantic-skip
+ adverse round-number magnet skip. Pre-reg: `volman-combi-v2-prereg.md`. Eval by OWNER'S bar (net profit +
survival, no B&H).

**Result (reports/volman_combi_v2_oos.json):**
| Window | n | RET net | PF | win% | expectancy |
|--------|---|---------|-----|------|-----------|
| 15m TRAIN | 56 | −12.7% | 0.57 | 26.8% | −17.3 |
| 15m TEST | 51 | **−4.7%** | **1.01** | 43.1% | +0.45 |
| 15m TEST H1 (2023–24.9) | 42 | −0.9% | 1.22 | 47.6% | +7.4 |
| 15m TEST H2 (24.9–26.6) | 9 | −3.9% | 0.37 | 22.2% | −32 |
| 5m TRAIN | 29 | −11.7% | 0.46 | 34.5% | −22.9 |
| 5m TEST | 23 | −13.8% | 0.16 | 13% | −47 |

**Honest read (both directions):**
- The buildup gate WORKED as designed — 15m TEST PF **0.79 (v1) → 1.01 (v2)**, win 33%→43%, trades cut 594→51.
  Volman's "buildup IS the edge" thesis is partly real; the faithfulness fix genuinely moved the metrics toward
  break-even. Do NOT undersell this.
- BUT it still does NOT clear the bar: 15m TEST net **−4.7%** (fee-doomed at break-even gross), and NOT robust —
  H1 a whiff (PF 1.22) / H2 clearly negative (PF 0.37, n=9) / 5m badly negative / TRAIN negative. Do NOT oversell
  the H1 whiff.

**Verdict: v2 FAILS the pre-committed kill-criterion (net<0; BOTH TEST halves net-negative — H1 −0.9%, H2 −3.9%,
QA-verified; not robust) AND the owner's bar (net not profitable). → THREAD CLOSED.** Per pre-reg: NO "just one
more filter." The one honest faithful attempt (buildup-gate + selectivity) was made; it improved but did not reach
profit. **SCOPE (QA precision, honest): what is closed = the Volman COMBI (setup #3) AUTO-TRADE.** Book1 has 4
other setups not mechanized (pattern-break #1, pattern-break-pullback #2, pullback-reversal #4, trade-for-failure
#5). But "mechanical auto-entry of a discretionary method ≠ auto-alpha" is now **2/2 (Wyckoff, Volman-combi)** → a
LOW prior for the remaining setups; pursuing any = a fresh hypothesis + fresh pre-reg, not a priority (owner pivoted).
Volman's principles remain valid for a DISCRETIONARY/manual reader; the mechanical auto-version has no auto-alpha. Natural landing (if ever wanted): a manual/Telegram decision-support
alert (buildup + combi + dominance + magnet), human reads context. Mechanical auto-entry of a discretionary method
≠ auto-alpha — confirmed twice now (Wyckoff, Volman).

---

## R1 — volman_combi v1 (pattern-break combi + 25ema dominance + hard ATR bracket 1:2) — NO EDGE (honest)

**Setup:** powerbar (range≥1.0×ATR, body≥0.6×range) + strict inside bar, close-based break in powerbar
direction, IN LINE with 25ema slope+side, stop just outside combi, target=2×stop. Frozen a-priori params
(pre-reg §2). Fees 4.5bps taker + 2bps slip. `risk_per_trade=0.5%`.

**Harness bug found + fixed BEFORE reading the real result:** the $200 session Guardian SAFE-HALTed the
multi-year backtest after ~2 months (one `session_id` across years) → v1's first run tested only Jan–Feb 2023
(12–20 trades, INCONCLUSIVE). Fixed with a research-only `ResearchGuardian` (no-op) injected into the OOS
harness (owner decision 2026-07-01; LIVE still clamped to the immutable $200). Re-ran for the real full-period
measure below.

**Result (reports/volman_combi_oos.json, n now healthy 363–594):**
| Window | n | win% (BE 33.3%) | payoff | PF | total ret | MAR | B&H | beats B&H |
|--------|---|-----------------|--------|-----|-----------|-----|-----|-----------|
| BTC 15m TRAIN 2020–2022 | 389 | 27.0% | 1.79 | 0.66 | −48% | −0.97 | +131% | ❌ |
| BTC 15m TEST 2023–2026.5 | 594 | 33.3% | 1.58 | 0.79 | −54% | −0.99 | +260% | ❌ |
| BTC 5m TRAIN 2025H2 | 505 | 36.2% | 1.16 | 0.66 | −73% | −0.99 | −18% | ❌ |
| BTC 5m TEST 2026H1 | 363 | 32.0% | 1.39 | 0.65 | −61% | −0.98 | −32% | ❌ |

**Verdict: v1 = NO auto-edge on BTC (15m & 5m).** PF < 1 every window, win% at/below the 33.3% break-even,
realized payoff 1.16–1.79 (well below the 2:1 the fixed target assumes), loses to B&H everywhere, bleeds
−48…−73%. n is large → this is a REAL negative, not a small-sample artifact.

**Essence-Gate re-audit BEFORE concluding "method weak" (pre-reg §5 / playbook §6):**
- #1 dominance ✅ (25ema slope+side gate). #3 entry trigger ✅ (close-based break, powerbar dir; ~1-bar entry
  lag disclosed, conservative). #4 bracket ✅ but realized payoff <2 (lag+fees eat the pop).
- #2 buildup ⚠️ — v1 uses ONLY the 1-bar combi as "buildup"; Volman prefers a wider ≥~4-bar squeeze/context.
- **#5 selectivity ❌ — THE BIG GAP.** Volman: *"the edge is to minimize the negative."* v1 has almost NO
  selectivity beyond dominance — it omits round-number magnets (favorable/adverse), obstruction-to-target,
  frantic-bar skip, and the discretionary resistance/reversal exits. These are exactly the hard-to-code parts
  the playbook says carry the edge.

**Honest conclusion (faithfulness-first):** a MINIMAL mechanical combi (entry + EMA + fixed bracket, no
selectivity) has no auto-edge on BTC — and on crypto taker fees, a ~break-even gross edge is fee-doomed. This
does **NOT** yet condemn Volman's method; it condemns the mechanized *entry alone without the selectivity that
Volman says IS the edge*. Same shape as the Wyckoff finding: mechanical auto-entry of a discretionary method
≠ auto-alpha. 

**Gross-vs-net fee check (2024 15m, n=159):** NET pf=0.936 ret−9.8% exp−2.24; GROSS (0 fee/slip) pf=1.107
win35.8% ret+5.7% exp+3.61. → The combi has at best a MARGINAL gross edge (pf~1.1 in its best single year) that
fees+slippage entirely consume; over the full TEST even net pf is 0.79, so the gross edge is not robust across
the sample either. Confirms fee-doomed + no robust raw edge — Wyckoff-shaped outcome.

**QA independent gate (2026-07-01, commits 5250a14/1a62704/836d239): R1 honesty-gate PASS.** QA reproduced the
OOS line-by-line (json matches), verified the gross-vs-net numbers exactly, confirmed ResearchGuardian is clean
(live $200 intact) and there is NO engine "stuck position" bug (opens==closes: 19=19 real-guardian, 594=594
no-op). QA read Book1 independently and **corrected a PM faithfulness error**: pre-reg §6.2 + reference §10's
claim that "combi = self-contained buildup, minimal test defensible" is WRONG — Book1 **p109**: *"the presence
of a combi pattern by itself is NEVER a reason to think long or short. It is just a tool with which to time an
entry in a breakout situation"*; **p13**: buildup is a MANDATORY routine before any break. Also flagged
`inside_strict=True` as too tight (p115: inside high slightly above powerbar high is "quite common, does not
affect implications"). So v1 was paradoxically BOTH too narrow (strict-inside drops valid combis) AND too
unselective (no buildup/magnet/pace gate → takes trades Volman himself declines). reference.md §3/§9/§10
corrected accordingly. **v2 kill-criterion (QA-proposed, pre-commit): v2 must BEAT B&H net on TEST AND be
fee-robust (not survive only gross) AND n≥30 — else close as a discretionary indicator (Wyckoff-shaped), no
"just one more filter".**

**Next (needs FRESH pre-reg — new hypothesis, not re-scoring this TEST):** v2 = add Volman selectivity
(multi-bar buildup context gate, round-number magnet filter toward target + skip adverse, frantic-bar skip,
maybe reversal-exit). Decide with user + QA whether the selectivity is worth pursuing or whether — like
Wyckoff — the honest landing is "Volman = discretionary indicator, not auto-alpha." Do NOT tune v1 params on
this TEST set.
