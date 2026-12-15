# WyckoffVP backtest log (honest, production path `run_from_config`)

Data: Binance BTC/ETH 15m, 2025-05-25 .. 2026-06-29. Costs: taker 4.5bps / maker 1.5bps / slip 2bps.
Risk: 0.2%/trade, max 2 concurrent, $200 Guardian. Starting equity $10,000.

## Round 1 — SMOKE (T1 Spring/UTAD, TP = nearest HVN above / fallback rr2)
| config | trades | return | profit_factor | win_rate | maxDD |
|---|---|---|---|---|---|
| default (struct240, acc0.30, probe3, rr2) | 14 | -2.02% | 0.263 | 14.3% | 2.02% |
| acc0.20 | 11 | -2.03% | 0.095 | 9.1% | 2.03% |
| acc0.15, probe2 | 21 | -2.06% | 0.458 | 23.8% | 2.32% |
| struct120, acc0.20 | 33 | -2.01% | 0.678 | 27.3% | 3.08% |

**Verdict R1: NO EDGE.** Every variant loses; profit_factor < 1 everywhere; win-rate (14-27%) is below the rr=2
break-even (33%). Trade count is low (selective, as designed) but selectivity is not producing winners.

### Honest diagnosis (NOT p-hacking — principled, from the book)
The current TP is mismatched with the setup. A Spring is a **reversion back into value** (Wyckoff 2.0 §5.8.1:
"minimum target = VPOC, maximum = opposite extreme"). Targeting the *nearest HVN above* / an rr=2 extension asks a
mean-reversion entry to behave like a breakout — wrong exit. The low win-rate at rr2 is the symptom. Next principled
test: TP at the VPOC / VAH (the reversion target the book actually prescribes), which should trade win-rate up. If that
ALSO fails to clear costs, the honest conclusion is that the Spring does not mechanize into an edge on BTC/ETH 15m
(consistent with the candlestick SRhat≈0.10 and the SMC overtrade findings) — report it, do not keep dialing params.

_No PASS claimed. This is a smoke pass; any promising variant must go through the full param-grid Deflated-Sharpe with
QA's independent audit before it is called real._

## Round 2 — reversion TP (TP = VPOC / VAH per §5.8.1) + wider SL
| config | trades | return | profit_factor | win_rate | maxDD |
|---|---|---|---|---|---|
| tp=vpoc acc0.20 | 14 | -2.06% | 0.166 | 21.4% | 2.06% |
| tp=vpoc acc0.30 | 16 | -2.05% | 0.263 | 25.0% | 2.05% |
| tp=vah acc0.20 | 27 | -2.04% | 0.642 | 14.8% | 3.23% |
| tp=vpoc widerSL0.5 | 38 | -2.11% | 0.657 | 36.8% | 2.52% |
| tp=vpoc struct120 | 60 | -2.04% | 0.811 | 45.0% | 3.33% |
| tp=vpoc probe2 acc0.15 | 33 | -2.06% | 0.607 | 36.4% | 2.85% |

**Verdict R2: STILL NO EDGE.** The reversion target lifts win-rate (up to 45%) but **profit_factor stays < 1
everywhere** (best 0.811) — winners are smaller than losers, the edge isn't there; loosening just adds break-even-ish
trades that bleed on costs. ~16 param combos tested across R1+R2, all negative.

### Decision: STOP dialing params (overfit trap). Run a defined-grid Deflated-Sharpe to CLOSE this rigorously.
Like the candlestick study: sweep a fixed param grid = the trial budget, compute observed Sharpe per cell, then the
Deflated Sharpe on the BEST cell with N = full grid. Expectation: **DSR FAILS** (SRhat < SR0 hurdle). That is the honest
scientific conclusion — not cherry-picking a winner, but proving the best-of-N doesn't beat the multiple-testing bar.
Then hand to QA for independent re-verification. (T2 continuation / value-area reversion remain unbuilt; if T1 has no
edge, building more variants without a reason would just be more multiple-testing.)

## Round 3 — FULL-GRID DEFLATED-SHARPE (64 cells = trial budget) → DEFINITIVE FAIL
Grid: struct_window{120,240} × acc_theta{0.15,0.30} × tp_mode{vpoc,vah,hvn,rr} × rr{2,3} × sl_buffer{0.25,0.5} = 64.
- **pos_cells = 2/64** (≈ what pure noise yields with a negative mean — no structural edge).
- mean(SR) = −0.876, max(SR) = +0.070, var(SR) = 11.35.
- BEST cell: struct240 / acc0.30 / tp=rr / rr2.0 / slb0.5 → 36 trades, ret +0.43%, pf 1.16, SR +0.070.
- **Deflated Sharpe (best, N=64): SRhat=+0.070, SR0(hurdle)=8.04, DSR=0.0000, PASS=False.**

### CONCLUSION — T1 Spring/UTAD has NO edge on BTC/ETH 15m (DEFINITIVE, honest).
The single marginally-positive cell (pf 1.16) is a multiple-testing artifact: its tiny Sharpe (0.07) is annihilated by
the expected-max-of-64 hurdle (SR0=8.04) → DSR=0. Only 2/64 cells are even positive against a strongly negative mean.
This is the SAME outcome as the candlestick study (SRhat≈0.10, SRhat<SR0) — a mechanized discretionary pattern that
does not survive honest multiple-testing correction. **Do NOT ship; do NOT keep dialing.** The Volume-Profile feature
layer (volume_profile.py / wyckoff_features.py, 23 tests) is sound and reusable; the *T1 entry* is what lacks edge.

### Honest options for the user (NOT auto-built — needs a decision):
1. **Stop here** — accept Wyckoff T1 doesn't mechanize on 15m BTC/ETH; keep the VP feature layer for future confluence.
2. **T2 continuation (LPS/BUEC)** — a trend-following VP setup (different failure mode than reversal); 1 more honest study.
3. **Regime filter / higher TF** — Springs may work only in specific regimes or on 1h/4h (fewer, cleaner structures).
4. **Different universe** — more coins (the engine supports a wider universe) for more independent structures.
Recommendation: present the FAIL to the user and let them pick 1–4 rather than spend the night on more multiple-testing.

## Round 4 — T2 CONTINUATION (LPS/BUEC) smoke
| config | trades | return | profit_factor | win_rate |
|---|---|---|---|---|
| tp=hvn bias0.25 | 16 | -2.04% | 0.384 | 18.8% |
| tp=rr bias0.25 | 16 | -2.04% | 0.384 | 18.8% |
| tp=hvn bias0.15 | 16 | -2.04% | 0.384 | 18.8% |
| tp=rr rr3 bias0.25 | 12 | -2.01% | 0.236 | 8.3% |
| struct120 tp=hvn | 26 | -2.05% | 0.629 | 26.9% |
| test_atr1.0 | 16 | -2.05% | 0.384 | 18.8% |

**Verdict R4: T2 ALSO NO EDGE.** profit_factor < 1 everywhere (0.24-0.63), win 8-27%, all negative — same pattern as T1.
Running a full-grid Deflated-Sharpe for T2 to close it with the same rigor (next).

### QA independent audit of T1 (recorded): CONFIRMS no-edge, over-determined by 3 independent reasons —
DSR=0; PSR(>0)=0.66 < 0.95 (fails even the zero-benchmark); 2/64 cells positive with mean(SR)=-0.876. QA note: var(SR)
is large (few-trade cells), so the SR0=8.04 hurdle is noisy — the firmest headline is PSR=0.66 + 2/64 + negative mean.
QA did NOT sign research-clear. Verdict stands.

## Round 5 — T2 full-grid DSR (48 cells) → DEFINITIVE FAIL (worse than T1)
struct{120,240}×bias_theta{0.15,0.30}×tp{rr,hvn,vpoc}×rr{2,3}×t2_test_atr{0.5,1.0} = 48 trials.
- **pos_cells = 0/48** (NOT ONE positive). mean(SR)=-0.404, max(SR)=-0.216 (the best cell's Sharpe is NEGATIVE).
- BEST cell: struct120/bias0.15/tp=rr/rr2/ta1.0 → 26 trades, ret -2.03%, pf 0.632, SR **-0.216**.
- DSR(best,N=48): SRhat=-0.216, SR0=0.407, PSR0=0.164, DSR=0.0024, PASS=False.
- **T2 is MORE clearly edgeless than T1** — the best of 48 cells still loses (negative Sharpe). Continuation doesn't work either.

QA meta-note (recorded): candlestick FAIL → T1 FAIL → T2 FAIL = this is the 3rd trial in the research PROGRAM, i.e.
META multiple-testing. Any future "winner" needs walk-forward OOS + regime confirm, not just an in-sample DSR pass.

## Round 6 (in progress) — principled timeframe check: T1+T2 on 1h (Wyckoff is inherently higher-TF)
15m is scalping noise; Wyckoff/Villahermosa is a structure method oriented to higher timeframes. Data has 1h+4h for
BTC/ETH (+ 7 more coins). Running T1 & T2 smoke on 1h to see if the edgeless result is a timeframe artifact before
concluding. If 1h also fails → conclude Wyckoff does not mechanize into an edge on this data; present options to user.

## Round 6 — TIMEFRAME CHECK: T1+T2 on 1h & 4h (BTC/ETH) → faint signal on T1/higher-TF
| config | trades | return | pf | win |
|---|---|---|---|---|
| T1 1h struct120 | 39 | -0.06% | 1.044 | 56.4% |
| T1 1h acc0.2 | 51 | -1.35% | 0.795 | 51.0% |
| T2 1h struct120 | 25 | -2.06% | 0.564 | 24.0% |
| T2 1h bias0.15 | 25 | -2.07% | 0.562 | 24.0% |
| T1 4h struct90 | 10 | +0.21% | 1.299 | 60.0% |
| T1 4h acc0.2 | 10 | +0.25% | 1.342 | 60.0% |
| T2 4h struct90 | 84 | -2.01% | 0.862 | 31.0% |
| T2 4h bias0.15 | 102 | +0.05% | 1.035 | 35.3% |

**Read:** 15m was a clean FAIL for both. On higher TF, **T1 (reversal) improves sharply** — win-rate 56-60% (vs 14-27% on
15m), pf around/above 1. BUT: 4h has only 10 trades (too few to trust), 1h is ~breakeven (pf 1.04). T2 stays weak. This is
a FAINT, NOT-yet-significant signal, not a clear edge. Running a proper **T1 1h full-grid Deflated-Sharpe** (1h has 39-51
trades/config = borderline-usable) to resolve whether it survives honest multiple-testing. Per QA: even a pass needs
walk-forward OOS before any claim (meta multiple-testing — this is deep in the program).

## ⚠️ DATA-SOURCE CAVEAT (user flagged, important)
ALL backtests above ran on **Binance** data (`source="binance"`), NOT Hyperliquid — the venue michu actually trades.
Reason: HL store history is too short for a year-long backtest (HL BTC 15m = only 2 months 202605-202606; HL BTC 1h =
~7 months 202512-202606), whereas Binance has ~13-18 months. For BTC/ETH the two venues' prices are arbitrage-tight so
Binance is a defensible PROXY for finding robust params, but HL perp funding / liquidity / exact fills differ.
**RULE:** any config that passes DSR on Binance MUST be cross-checked on HL data (the real venue) before any claim or
paper-deploy. The live/paper bot already runs on HL realtime feed. → After the T1-1h Binance DSR, cross-check the best
cell on HL 1h (~7 months) as a venue-consistency check (fewer trades = sanity check, not a full DSR).

## Round 7 — T1 1h full-grid DSR (72 cells, 18mo Binance) → still FAIL, but best on higher-TF
struct{90,120,150}×acc{0.20,0.30}×tp{vpoc,rr,hvn}×rr{2,3}×slb{0.25,0.5} = 72 trials, BTC/ETH 1h, 2025-05..2026-06.
- pos_ret=8/72, pf>1=10/72, mean(SR)=-0.165, max(SR)=+0.094.
- BEST: struct120/acc0.30/tp=vpoc/rr3/slb0.5 → 39 trades, ret +0.73%, pf 1.268, win 56.4%, SR +0.094.
- DSR(best,N=72): SRhat=+0.094, SR0=0.402, PSR0=0.728, DSR=0.024, **PASS=False** (PSR 0.73 < 0.95; only 39 trades).
Read: 1h T1 is the strongest variant so far (pf 1.27, win 56%) but still fails honest multiple-testing on 18 months.
Sample (39 trades) too small → re-running on the backfilled **6.5-year** history (2020-2026) where best cell should
have ~150-200 trades, the decisive test of whether this is a thin real edge or noise. (Data to verify backfill integrity.)

## Round 8 — LONG HISTORY (6.5yr, 2020-2026, Data-verified clean) full-grid DSR — DECISIVE
**T1 1h (72 cells, now 339 trades best cell):** pos_ret=10/72, pf>1=14/72, mean(SR)=-1.64.
- BEST: struct90/acc0.30/tp=rr/rr2/slb0.25 → **339 trades**, ret +6.72% (over 6.5yr = ~1%/yr), pf 1.187, win 38.6%, SR +0.082.
- DSR: PSR0=**0.9366 < 0.95** (fails even the zero-benchmark), SR0 hurdle inflated (var(SR)=117, noisy), DSR=0, PASS=False.
**T1 4h (72 cells):** pos_ret=2/72, BEST 96 trades, ret +0.64%, pf 1.091, win 52%, PSR0=0.649, PASS=False.

### CONCLUSION (decisive — the longer data removes the "too few samples" excuse):
With 6.5 years and 339 trades on the best cell, T1 STILL fails honest multiple-testing. The best config earns ~1%/year
(pf 1.187) — economically negligible / noise-level, not a tradeable edge, and PSR (0.937) is below 0.95 even before
deflation. 10/72 positive cells with a strongly negative mean = no structural edge. The user's hypothesis (1yr too short)
is correctly tested and REJECTED: more data confirmed no edge rather than revealing one. (T2 1h long-history pending.)

### R8 cont. — T2 1h long history (6.5yr, 1033 trades) — closest, but STILL FAIL
BEST: struct240/bias0.15/tp=hvn/rr3/ta1.0 → **1033 trades**, ret +9.79% (6.5yr = ~1.5%/yr), pf 1.103, SR +0.043.
DSR(best,N=48): SRhat=0.043, SR0=0.048, PSR0=0.9211, **DSR=0.434, PASS=False**. 6/48 positive, mean(SR)≈0.

## FINAL VERDICT — Wyckoff (T1 + T2) does NOT mechanize into a tradeable edge
Across 15m / 1h / 4h, 1yr and 6.5yr, BTC/ETH, production engine, honest full-grid DSR:
- T1 Spring/UTAD (reversal): FAIL every TF (best ~1%/yr on 1h).
- T2 LPS/BUEC (continuation): FAIL every TF; best is T2 1h 6.5yr (1033 trades, pf 1.10, DSR 0.43, PSR 0.92) — the
  closest to significance but still below the PASS bar AND only ~1.5%/yr = below realistic HL costs/slippage = not tradeable.
The 6.5-year data removes the "too few samples" excuse: more data CONFIRMED no edge. Wyckoff joins candlestick + SMC as a
mechanized-discretionary pattern with no honest edge on crypto BTC/ETH. KEEP the VP feature layer (reusable). Decision on
next direction (regime filter / wider universe / non-Wyckoff idea / stop) → user.

## xs_momentum RE-VALIDATE (SESSION-005, user req "re-validate trước seed") — PRODUCTION PATH BROKEN
9-coin 1d basket (AAVE/BTC/ETH/JTO/NEAR/SOL/WLD/XRP/ZEC), common 2025-01-06..2026-06-28 (~1.5y).
- production engine (assemble_from_config portfolio=True + run_backtest): **2 trades, ret -2.91%, pf 0.19**,
  IDENTICAL across lookback{7,14}/k{2,3}/crash{on,off} = params INERT (red flag).
- readiness diagnostic (hlbot/backtest/readiness.py): decide nonempty_rate=**0.925** (weights ARE emitted),
  gated_rate=0.075 — strategy logic runs fine — but **total_orders=0**: risk.evaluate_portfolio emits ~no orders
  from valid weights → no rebalancing → 2 trades.
VERDICT: the docs/backlog **+195%/PF1.30** does NOT reproduce on the current production path (gets ~-2.9%). Corroborates
memory michu-xsmomentum-sim-artifact (run_from_config -2.2%). The weights→orders→fills layer for a PortfolioStrategy is
broken/mis-sized. xs_momentum is NOT a working/validated model right now. → Core engine fix needed before any trust/seed.
candlestick_reversal (rr3, validated) is unaffected — still seedable as paper.

## xs_momentum RE-VALIDATE v2 — after min_symbols fix: STILL no edge on available data
Fixed the pre-roll partial-basket bug (Core root-cause): added `min_symbols` gate so the strategy holds until the FULL
9-coin basket is present (commit [pm]). With the fix it now trades the real basket (48 trades vs 2; Guardian $200 no longer
halts early — G200 == guardian-off, identical result → degenerate early halt gone). BUT the edge is absent on available data:
- 9-coin (AAVE/BTC/ETH/JTO/NEAR/SOL/WLD/XRP/ZEC) 1d, 2025-01-06..2026-06-28 (~1.5y), production engine:
  - lb14/k2/crashON (best): 48 trades, ret -2.6%, PF 0.96, Sharpe 0.07, DD 25%.
  - lb7/k2 -3.1%; gross0.5 -6.7%; crashOFF -3.4%; lb7/k3 -2.7%. ALL negative.
VERDICT: the docs/backlog **+195%/PF1.30 does NOT reproduce** even after fixing the harness bug. On the available basket+window
production xs_momentum is flat-to-negative (best Sharpe ~0). CAVEAT (honest): this 9-coin/1.5y basket ≠ the original validation
universe/period (docs cite 540d/1000d; some current alts are 2024 listings with no older data) — the +195% may have been a
different/older/longer basket or a favorable alt-momentum regime. To ATTEMPT reproduction would need the ORIGINAL universe +
multi-year history (Data backfill). As-is, xs_momentum is NOT a validated edge → HOLD seed; recommend drop or attempt-repro.
The harness fix (min_symbols) is a genuine improvement and stays regardless.

## R2 — POST-FIX (F1 knife-veto + F2 min-RR floor, commit dacfaae) full-grid DSR — crypto + STOCK
SESSION-005 +5h. After the code-review battery (Core+QA+book audit) confirmed F1 (bias-veto contradicts
reversal) + F2 (TP min-RR asymmetry) as real defects, Core patched both (TDD, suite 863 green). PM re-ran
the honest full-grid DSR on the FIXED code, adding the native-habitat test the user asked for.

**A) CRYPTO T1 1h 6.5yr (BTC/ETH, binance, 72 cells struct{90,120,150}×acc{.2,.3}×tp{vpoc,rr,hvn}×rr{2,3}×slb{.25,.5}):**
- pos_ret=7/72, pf>1=7/72, mean(SR)=-2.80, max(SR)=+0.132.
- BEST: struct90/acc0.3/tp=hvn/rr2/slb0.5 → 140 trades, ret +4.80%, pf **1.321**, win 41.4%, SR +0.132.
- DSR(N=72): PSR0=0.9448 < 0.95 → **PASS=False**.
- vs pre-fix R8 (best +6.72%/pf1.19/PSR0.937): F1+F2 IMPROVED pf 1.19→1.32 (mechanics better, fixes were real)
  but still FAILS honest multiple-testing; ret lower; pos_ret still 7/72 with strongly negative mean → no edge.

**B) STOCK T1 1d 10yr (14 US: SPY,QQQ,AAPL,MSFT,NVDA,AMZN,GOOGL,META,TSLA,JPM,XOM,JNJ,V,WMT; source=stock,
   72 cells struct{40,60,90}d×...):**
- pos_ret=9/72, pf>1=9/72, mean(SR)=-0.12, max(SR)=+0.053.
- BEST: struct40/acc0.3/tp=vpoc/rr3/slb0.5 → 139 trades, ret +2.15%, pf 1.133, win 28.8%, SR +0.053.
- DSR(N=72): PSR0=0.738 → **PASS=False**.

### R2 VERDICT (honest, decisive for the code-vs-method question):
Post-fix, the mechanized T1 Spring rule shows **NO tradeable edge on EITHER market** — including Wyckoff's own
native habitat (10yr US stocks). Fixing the 2 confirmed code defects (F1+F2) improved crypto mechanics
(pf 1.19→1.32) — so the user's "code had bugs" intuition was PARTLY right — but it did NOT reveal edge, and the
native-habitat stock test ALSO fails. This is "fail-both", not "works-on-stock/fails-on-crypto". Interpretation:
a purely MECHANICAL T1-Spring auto-entry doesn't capture edge regardless of market; Wyckoff's edge (if any) lives
in the discretionary CONTEXT our rules only partially encode.
CAVEAT (honest, not spin): only 2 of 5 flagged defects fixed. The 3 remaining — F3 (Phase-B trading-range
qualification), F6 (Spring-test before markup), F7 (spring-type recognition) — are per the book audit MANDATORY
context filters (they remove falling-knife/premature setups), unaddressed here. A complete faithful mechanization
must add F3/F6 before any FINAL verdict. R3 (F3+F6) is the last honest shot; if it also fails, the mechanization
conclusion is solid and Wyckoff's right home is a MANUAL decision-support indicator (user's stated Telegram goal),
not an auto-trader.

## R3 — after F3 (Phase-B qualify) + F6 (spring-test): BASE(F1F2) vs FULL(+F3+F6) A/B
SESSION-005 +5h. 4/5 findings now fixed. A/B the 2 mandatory context filters. probe=5 for FULL (Core: F6 needs
a wider probe to be evaluated fairly). Same 72-cell struct/acc/tp/rr/slb grid per combo. STOCK done (parallel);
CRYPTO FULL running (1h 6.5yr very heavy — F6 per-bar scan; parallel Pool(6)).

**STOCK 1d 10yr (14 US names), native habitat — DECISIVE:**
- BASE (F1F2, probe3): 72 cells, pos_ret 9/72, best struct40/acc0.3/vpoc/rr3/slb0.5 → **139 tr, ret +2.15%,
  pf 1.133, win 28.8%, SR +0.053, PSR0 0.738 → FAIL** (reproduces R2 exactly — harness stable).
- FULL (+F3+F6, probe5): best struct40/acc0.3/tp=rr/rr2/slb0.25 → **45 tr, ret +2.16%, pf 1.466, win 42.2%,
  SR +0.178, PSR0 0.887 → FAIL**.
- DELTA (the filters WORK on signal quality, exactly as the book audit predicted): pf 1.13→**1.47**,
  win 28.8%→**42.2%**, SR 0.053→**0.178** (3.3×), PSR0 0.738→**0.887** (closer to the 0.95 gate). BUT trades
  collapse 139→45 (filters strict → rare setups) → thinner sample, and STILL below the honest DSR bar.

### R3 VERDICT (nuanced, honest — NOT "fails", NOT "works"):
The 4 fixes (F1+F2+F3+F6) are REAL, material improvements — on Wyckoff's home turf they roughly TRIPLED
risk-adjusted quality (SR 0.05→0.18; pf 1.13→1.47; win 29%→42%). The user's "the code had problems" intuition is
strongly validated: fixing the mechanization defects markedly improved the signal. BUT even fully fixed and on
native habitat, the mechanized T1-Spring rule STILL does not clear the honest Deflated-Sharpe gate (PSR0 0.887 <
0.95), and the stricter filters shrink the setup to ~45 trades / 10yr / 14 stocks (≈3/yr/stock) — high-quality but
RARE, and the 0.887 on 45 trades is borderline/thin (needs a robustness check — WF / leave-one-out — before trust).
IMPLICATION: not a standalone AUTO-trader that clears DSR, but now a GOOD-QUALITY, LOW-FREQUENCY signal — which is
exactly the right shape for the user's stated goal: a Telegram DECISION-SUPPORT indicator for MANUAL buying (human
adds context; infrequency is fine for hand trading). Crypto FULL pending for completeness (not native habitat;
BASE already FAIL). Recommend: (a) robustness-check the borderline stock FULL before over-trusting; (b) pivot
Wyckoff to the Telegram manual-indicator (user to confirm direction).

### R3b — fixed-RR TP sweep (user Q: "1:5 cố định có ok?") STOCK FULL(F3+F6,probe5), tp_mode=rr
struct{40,60,90}×acc{.2,.3}×rr{2,3,4,5,6}×slb{.25,.5} = 60 cells. Best cell per RR:
- 1:2 → 45tr ret+2.16% pf1.47 win42% SR0.178 · 1:3 → 45tr +2.51% pf1.44 win33% SR0.157
- 1:4 → 44tr +3.17% pf1.40 win27% SR0.135 · 1:5 → 20tr +2.15% pf1.77 win25% SR0.205 · 1:6 → 20tr +1.74% pf1.59 win20% SR0.156
- OVERALL BEST 1:5 struct60 (20 tr) DSR(N=60) PSR0=0.844 PASS=False.
READ: win-rate decays smoothly 42→33→27→25→20% with RR (no magic level). 1:5 has best point pf/Sharpe but on HALF
the sample (20 vs 45 tr) and DSR PSR0 DROPS 0.887→0.844 (lumpier PnL + fewer trades raise the hurdle) — a small-
sample mirage, further from the gate, not closer. Highest raw return at 1:4 (+3.17%) keeping the sample. No fixed
RR makes it a DSR-passing auto-edge; RR is a discretionary knob for the MANUAL Telegram-indicator use.

### R3 crypto FULL (completeness): BTC/ETH 1h 6.5yr +F3+F6 probe5
best struct120/acc0.3/vpoc/rr3 → 15 tr, ret +0.89%, pf 1.515, win 40%, SR 0.177, PSR0 0.759 PASS=False.
Same pattern as stock: filters lift per-trade quality (pf 1.32→1.52 vs BASE) but collapse the sample (140→15 tr)
→ PSR0 DROPS 0.945→0.759. Confirms across both markets: F3+F6 improve signal quality, not DSR-passability.
NOTE: all R3 results use FIXED-BRACKET exits (sim.py) which cap the wave — the trailing/trend-ride re-test
(ref wyckoff-trailing-exit) is the fair test of the "spring → ride markup" thesis; DSR is the wrong gate for it.

## R4 — TRAILING / trend-ride exit, HONEST OUT-OF-SAMPLE (user thesis: spring → ride the wave)
Core landed exit_mode="trail_atr" (chandelier ATR ratchet, one-way, no fixed TP, look-ahead-free, QA-gated ce0e1df).
PM re-test with the trend-metric set (NOT DSR) on a proper TRAIN/TEST split (QA+Core mandate: no best-cell in-sample).
Grid struct{40,60}×slb{.25,.5}×trail_k{2,3,4}. TRAIN 2016-07..2022-12 pick best MAR → freeze → TEST 2023..2026 OOS.

- TRAIN best: struct40/slb0.25/k4 → 28 tr, ret +4.5%, maxDD 2.0%, MAR 2.21, pf 2.03, win 28.6%, payoff **5.09**,
  top3%=1.46 (fat-tail: 3 trades = 146% of net).
- **OOS TEST (frozen)**: 15 tr, ret **+1.9%**, maxDD 0.8%, MAR 2.32, pf 1.80, win 33.3%, payoff **3.59**, top3%=2.02.
- **BENCHMARK buy-&-hold, same OOS window**: SPY ret **+103.5%** (MAR 5.52) · QQQ ret **+179.4%** (MAR 7.88).
- **VERDICT: LOSES to buy-&-hold on MAR AND on absolute return, by a mile.**

### R4 VERDICT (decisive, honest):
GOOD NEWS (validates user's mechanism intuition): the trailing exit DOES produce the true trend-rider signature —
low win (33%), high payoff (3.6:1), fat-tailed (top-3 trades carry it) — and it is ROBUST train→test (MAR 2.21→2.32,
payoff 5.09→3.59 held up, NOT overfit). So "catch the spring → ride the markup" is a real, stable shape once the
exit is fixed. The earlier fixed-bracket results DID understate it.
BAD NEWS (the economics): the mechanized Wyckoff-Spring detector is so selective it barely participates — ~15 trades
/ 3.5yr / 14 stocks (≈1/yr/stock), total OOS return +1.9% while simply holding SPY made +103% / QQQ +179%. MAR also
loses (2.3 vs 5.5-7.9). And it's fragile (top-3 trades = >100% of net). maxDD is tiny (0.8%) but you cannot lever it
enough to catch B&H's return. → On US stocks, mechanized Wyckoff-Spring timing does NOT beat buy-and-hold; the
spring-timing "alpha" is smaller than just being long the secular bull.
CONCLUSION: not viable as a standalone AUTO-trader (dominated by indexing). Fit = Telegram MANUAL decision-support
signal — the setup detector is genuinely good/robust after F1-F6 + trailing, giving a human 1-4 high-quality Spring
alerts/yr/stock to consider, but framed honestly as decision-support, NOT an auto-edge (rare, fat-tail-fragile,
doesn't beat B&H mechanically). Wyckoff mechanization thread = CLOSED on the auto-trade question (honest, decisive).

## R4b — T2 (LPS/BUEC/LPSY continuation) trailing OOS + the "T2 isn't a real LPS" finding
User (correct memory): book notes flag LPS/BUEC as Wyckoff's #1 PREFERRED, lowest-risk, best-R/R entry
(research/wyckoff-models.md L211,266-273). So T2 should be the STRONG side. Tested T2 + trailing + OOS:
- T2-only: TRAIN best 16tr ret -2.1% pf 0.18 win19%; OOS 23tr ret -2.2% pf 0.35 win22% → LOSES money outright.
- "both"(T1+T2): TRAIN 954tr ret+46.6% MAR5.49 BUT OOS 16tr ret-2.1% pf0.064 win6% → 60× trade collapse train→OOS
  = ANOMALOUS/untrustworthy artifact (overfit or mechanical interaction), NOT a result. Discarded.

### ROOT CAUSE (3rd architecture miss — same class as exit & metric): T2 entry OMITS VOLUME / Effort-vs-Result.
Read `_t2_long` (wyckoff_vp.py:284-320): gate = {positive VP bias} + {price broke prior structure high} + {last bar
wicks near resistance & closes above}. Uses high/low/close ONLY — ZERO volume. A real LPS/BUEC per the book requires
(a) a volume-backed SOS/JAC breakout (WIDE range + HIGH volume), (b) a LOW-VOLUME narrow-range holding pullback (no
re-supply — the DEFINING feature), (c) an SOS-bar entry trigger (wide range, close near high, vol up), (d) a
cause→effect (P&F) target. The code has NONE of these — it is a generic breakout-retest detector, so it buys every
breakout-pullback (incl. bull traps) instead of the filtered high-quality LPS → loses. Effort-vs-Result (volume) is
the SOUL of Wyckoff (both books are built on Volume Profile) and the T2 entry ignores it entirely.
CONCLUSION: T2's loss is NOT evidence LPS fails — we never tested a real LPS. To honestly test the book's #1 entry,
Core must re-mechanize LPS with volume-confirmed SOS + no-resupply pullback + SOS-bar entry + cause target, THEN
re-test (trailing + OOS + B&H). QA to review the finding + the rebuild (lens: Effort-vs-Result/volume = the soul).

## R5 — faithful LPS (t2_entry="lps") fires 0 trades at DEFAULT thresholds → calibration/faithfulness diagnosis
Ran mode="t2" t2_entry="lps" trailing OOS grid: ALL cells 0 trades. Faithfulness-first (not "LPS fails"): diagnosed.
- legacy T2: 16 tr (harness/data OK). lps DEFAULT (pullback_vol_mult=0.8): 0. lps MID (1.2): 169 tr pf1.03.
  SOS-only (pullback-vol filter off): 256 tr pf1.19 (+3.1%). LOOSE (3.0): 420 tr pf1.24 (+7.7%). [full 10yr, all 14]
- BINDING CONSTRAINT = `pullback_vol_mult` measured vs the PRE-BREAKOUT background (vol_ma of bars before candidate).
  On daily stocks, post-SOS volume stays elevated → pullback vol rarely < 0.8× pre-breakout baseline → 0 trades.
- ROOT (faithfulness, not bug): the "no-resupply pullback" reference is WRONG. Book (Effort-vs-Result): a correction
  must be on LESS volume than the IMPULSE (the SOS breakout leg), i.e. `pullback_vol < mult × SOS_bar_vol` (drying vs
  the breakout), NOT vs the pre-breakout background. Current code compares to the wrong baseline → over-strict.
- NEXT: Core fix the reference (dry-vs-breakout) + QA gate; PM then OOS-test with a-priori thresholds (NOT tuned-to-
  fit). Even loosened it's marginal (pf 1.0-1.24 over 10yr full-period) — but that's pre-fix, pre-OOS, pre-trailing-
  tune; do NOT prematurely conclude. Also note crypto volume caveat (BTC 2024 free-fee break) — validate on stocks.

## R6 — LPS faithful OOS (post-145d7b9 pullback-ref fix) · STOCK · 2026-07-01
Setup: mode=t2 t2_entry=lps (LPS+LPSY), a-priori vol thresholds (sos_vol_mult=1.5, sos_range_mult=1.2,
pullback_vol_mult=0.8 **vs SOS thrust bar** after fix), tune only struct_window{40,60}+trail_k{2,3,4} on TRAIN by MAR,
freeze→OOS. TRAIN 2016-07..2022-12, TEST 2023-01..2026-06, 14 US stocks, trailing ATR exit.
- **Fires now** (was 0 pre-fix): TRAIN 39–46 trades/cell. But TRAIN weak: best MAR 0.24 (struct60/k4), ret +0.3%, pf 1.13.
- **OOS (frozen struct60/k4.0):** trades=11, ret=**−0.5%**, MAR −0.53, pf 0.554, win 18%, payoff 2.49, exp −4.17.
- **B&H:** SPY +103.5% (MAR 5.52), QQQ +179.4% (MAR 7.88). **LPS LOSES on return AND MAR.**
**Verdict:** faithful LPS (reference bug fixed → real setup tested) has **NO tradeable edge on clean-volume stocks**;
loses to buy-and-hold exactly like Spring (T1). Mechanical Wyckoff structure+volume ≠ auto-alpha on equities.
Consistent with whole campaign → Wyckoff = manual/discretionary indicator, not auto-strategy. The ONE untested config
remaining = structure + MODERN effort (CVD/OI/funding) on crypto = the footprint-scoring bet (separate thesis).

## FOOTPRINT-SCORING — SESSION-005 HANDOFF (2026-07-01 ~15:05, next-session PRESS-PLAY)
**Thesis:** does modern effort (CVD/OI/funding) add tradeable edge that raw-volume Wyckoff lacked, on BTC? (The one
untested config; Spring+LPS mechanical = no-edge on stocks, closed R4/R6.) Pre-registered, QA-countersigned.
**LOCKED (frozen, git-timestamped):** `research/wyckoff-footprint-prereg.md` — gate §2, weights Spring 20/30/20/20/10,
SOS 40/30/30 (S4 removed as degenerate), thr=60, exact formulas §3.1, windows (cvd σ 20 / funding decile 90 / div 10),
trail_k∈{2,3,4}, OOS TRAIN 2020..2022→TEST 2023..2026 once + lockbox 2026-H1, robustness equal-weight+perturb±20%,
metric set (no DSR), falsification. QA countersigned (be1c764, 6613452). touch-count TEST = 0.
**BUILT:** footprints.py (features, 20 TDD), wyckoff_gates.py (extracted, byte-identical), wyckoff_score.py
(WyckoffScoreStrategy registered name="wyckoff_score", spring/sos_score frozen §3.1, 966 green), aux-frame channel
(Context.features()/append(effort=), types.EFFORT_COLUMNS). Data binance_effort.py (E1-E5, validated real).
**REMAINING before OOS (next session):**
1. Core: runner effort-seed wiring — assemble/run_backtest must load EffortStore→align→ctx.append(effort=) per bar
   (else ctx.features()=all-NaN → scorer never fires). Join w/ Data feed.effort(). NO-LOOKAHEAD + regression 966.
2. Wiring detail: SYMBOL MAP — OHLCV symbol="BTC" (data_store/binance/BTC/1d) vs effort="BTCUSDT" (data_store/effort/BTCUSDT).
3. Core: weight-override hook on scorer for robustness §5 (weights currently frozen in module) — equal-weight + perturb.
4. Data: backfill data_store/effort/BTCUSDT/1d to 2023+ (verdict window); ETA from ~15:05 was ~90-120' (was at 2020-11).
   OI only 2021+ (2020 CVD+funding only; TEST fully OI-covered → verdict clean).
**PRESS-PLAY:** scratchpad/wyckoff_score_oos.py (recreate: universe=["BTC"] source=binance tf=1d strategy=wyckoff_score
params spring_thr=sos_thr=thr, trail_atr_k=k; TRAIN tune k@thr60 by MAR→freeze→TEST sweep thr{50..70} plateau + B&H BTC).
Then QA 10-item gate (spec §11). Verdict honest: BEAT B&H-MAR + survive equal-weight = confirm; else = manual indicator.

### SMOKE-TEST findings (2026-07-01 ~15:20, PM, on REAL effort data — synthetic seam-tests missed these)
Ran scorer end-to-end on real BTC effort (4h 2020-01..2021-03). Two blockers surfaced (both dispatched to team):
1. **Engine LUT crash on None effort (Core):** `engine.py:66 _build_effort_lut` does `float(v)` unconditionally →
   2020 bars have OI=None (OI only 2021+) → `float(None)` TypeError. Fix: coerce None→NaN in LUT + features treat
   NaN as absent-term (renormalize per pre-reg §1). Seam-test 9c35268 used synthetic effort w/o None → missed it.
2. **BTC 1d OHLCV gap (Data):** `data_store/binance/BTC/1d` only covers 2024-06→2026 (729 rows); 1h/4h DO cover
   2020-01→2026. Need 1d klines backfill 2020-01→2024-06 (binance.vision spot klines, tiny) for the 1d verdict.
→ After both fixed + effort-backfill reaches 2023: press-play OOS (scratchpad/wyckoff_score_oos.py). 4h smoke can
   validate the pipeline fires as soon as Core fixes #1 (4h OHLCV+effort both present 2020+). touch-count TEST still 0.

### PIPELINE VALIDATED (2026-07-01 ~15:30) — smoke/diagnostic, NOT verdict (TEST 2023-26 untouched, touch-count=0)
After Core LUT None→NaN fix (fd5f4eb) + Data 1d-OHLCV backfill (BTC 1d now 2020→2026, 2371 rows). End-to-end run on
real BTC 1d 2020-01..2021-08 (partial TRAIN):
- Effort reaches scorer: CVD 584/585 non-NaN, OI 341 (2021+ only; 2020 correctly NaN), funding 585/585.
- Gate fires: ~4 structure candidates / 20 months (consistent with Spring+LPS rarity, pre-reg §7).
- Score discriminates (diagnostic thr sweep, fire-check ONLY — NOT tuning): thr1→4 trades, thr20→4, thr40→3, thr60→0.
  The early-window candidates score ~40 → don't clear the FROZEN thr=60 (kept as-is).
- No crash; OI-NaN 2020 renormalizes correctly (T3/S2 drop → CVD-anchored score).
=> WIRING END-TO-END VALIDATED. Not a verdict (short early TRAIN window ≠ OOS). Full pre-registered OOS awaits effort
   backfill reaching 2023-2026 (was at 2021-08); then scratchpad/wyckoff_score_oos.py press-play (TEST once).

### PRESS-PLAY READY (2026-07-01 ~15:55) — Core stack 100%, only backfill→2023-2026 remains
Core footprint stack COMPLETE (cdaa653, 988 green): scorer+gates+features+aux-frame+engine-seed+weight-hook §5.
Committed runnable OOS: **`research/wyckoff_score_oos.py`** (durable; scratchpad won't survive next session). It runs
the FULL pre-registered analysis in one pass: TRAIN 2020-2022 tune trail_k∈{2,3,4}@thr60 by MAR → freeze → TEST
2023-2026 thr-sensitivity {50..70} (plateau check) + B&H BTC + ROBUSTNESS §5 (equal-weight + per-term ±20% perturb via
strategy spring_weights/sos_weights). Output → reports/wyckoff_score_oos.json. touch-count TEST=1 (all pre-committed).
**NEXT SESSION:** when `data_store/effort/BTCUSDT/1d` reaches 2026-06 (was 2022-05 @15:53; ETA ~1.5-2h) →
`PYTHONPATH=. .venv/bin/python research/wyckoff_score_oos.py` → read verdict → QA 10-item gate → log honest →
update memory. Confirm=BEAT B&H-MAR & survive equal-weight; else=manual indicator (like Spring/LPS on stocks).

## R7 — FOOTPRINT-SCORING OOS VERDICT (BTC 1d, modern-effort) — 2026-07-01 19:46 · touch-count TEST=1
Pre-registered (research/wyckoff-footprint-prereg.md, QA-countersigned), run ONCE on full data via production engine.
TRAIN 2020-2022 tune trail_k{2,3,4}@thr60 by MAR → freeze → TEST 2023-2026 thr-sweep + B&H + robustness §5.
- **TRAIN 2020-2022 @thr60: 0 trades** (all trail_k) → k defaulted 2.0 (nothing to tune). Gate+score≥60 never fired in TRAIN.
- **TEST 2023-2026 VERDICT@thr60: 5 trades, ret +0.3%, MAR 0.83.** B&H BTC +258.5%, MAR 4.95 → **LOSES return AND MAR (massively).**
- thr sensitivity: 50→9tr(MAR.37) 55→5(.83) 60→5(.83) 65→4(1.77) 70→3(.25) — **NO plateau** (spike@65, noisy, n tiny).
- Spring-only 2 trades (MAR1.26); SOS/LPS-only 3 trades (MAR0.04). Both negligible.
- **Robustness FAILS:** equal-weight → 7 trades, ret −0.1%, **MAR −0.17 (SIGN FLIP)**; perturb MAR range −0.17..1.77.
  The tiny apparent edge does NOT survive equal-weighting → it's a weight-artifact, NOT a real footprint.
- **n far below floor** (TRAIN 0, TEST 5 << 30) → statistically meaningless.
**VERDICT: THESIS NOT CONFIRMED.** Modern effort (CVD/OI/funding) does NOT add tradeable AUTO-edge on BTC — fires too
rarely, loses to buy-and-hold by ~258pp, and the sliver of "edge" evaporates under equal-weight (noise). Same landing
as mechanical Spring/LPS on stocks (R4/R6). **Mechanical Wyckoff — classic OR modern-effort — is NOT an auto-alpha;
at best a discretionary/manual indicator.** Honest nuance: TEST 2023-26 was a +258% BTC bull → any rare long-only
timing loses to holding; this does not disprove Wyckoff for a human reading structure+effort in context, only that a
mechanical threshold auto-entry doesn't beat holding BTC. Pre-registration + robustness DID their job: the equal-weight
sign-flip caught a non-edge that a naive frozen-only read (+MAR 0.83) might have oversold. NO auto-live (HARD).
