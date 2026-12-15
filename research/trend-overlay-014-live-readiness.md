# Trend-overlay — #014 LIVE-READINESS review (opened 2026-07-03, PM)

> Candidate: trend-overlay (SMA200 daily long/flat), QA-PASS research-validated ([[michu-trend-overlay-pass]]).
> #014 = live-readiness gate (Risk+QA own e2e). **Mainnet OFF; this is prep, no live until user-online + full re-gate.**

## Live-readiness open questions (must resolve before any mainnet)
1. **SPOT vs PERP — THE key decision (PM funding analysis done):**
   - SPOT (hold BTC / flat to USDC): funding = 0 → validated edge holds CLEAN (BTC Sh0.95, ETH Sh1.13 vs hold 0.85/0.89).
   - PERP (HL native): funding drag while long (~54% of time). Sensitivity: **BTC loses its Sharpe-edge above ~10%/yr
     funding** (DD-reduction survives); ETH robust to ~20-30%/yr. Bull-market long funding is often 10-30%/yr → **BTC-perp
     is funding-fragile.** BUT the fair benchmark for a perp deploy is perp-HOLD (pays funding 100% of time vs overlay 54%)
     → vs perp-hold the overlay's funding drag is LESS than the benchmark's. **Resolve: which venue/instrument + which
     benchmark.** (Data: fetch real BTC/ETH funding history — HL from ~2023, binance-perp further back — to replace the
     constant-funding stress with actual rates.)
2. **Engine representation (Core):** build the overlay as a production strategy (assemble_from_config + run_backtest) so it
   runs the REAL execution path, not the pandas probe (QA deferred this from research-PASS to #014). Verify parity with the
   pandas/QA numbers. Daily rebalance = market order at/near daily close→next-open; model that fill + slippage.
3. **Sizing / guardian (Risk):** overlay is 100%-long or 0%. Post-$200 guardian = per-model max_dd 100% (#033). At 1x spot
   there is no liquidation; at perp 1x, confirm no-liq + guardian semantics. The raw backtest DD (−58..−64%) is REAL and
   large — sizing/allocation must own that (it is "less catastrophic than hold," not "safe").
4. **Execution mechanics:** close→fill timing (decide on daily close, fill next bar — the shift(2) robustness check says a
   full-day-late fill still works, so timing is forgiving), rebalance frequency (~monthly), monitoring, partial-fills.
5. **Honest caveats carried from research-PASS:** DD reduced not eliminated; return LAGS hold (insurance premium); known
   TSMOM; ~6yr history. Live sizing must be conservative.

## Sequence
Data → funding history. Core → engine-repr + parity. Risk → guardian/sizing/spot-vs-perp + funding-adjusted re-run. QA →
re-gate e2e with the new max_dd semantics + funding-real numbers. Then, and only then, user-online decision. Mainnet OFF.

---

## FUNDING GATE — RESOLVED 2026-07-03 (PM, real data): ETH-perp PASS, BTC-perp KILL
User chose **ETH-perp 1x**. Ran funding-adjusted with REAL funding (Data-fetched: binance-perp per-8h 2019+,
HL per-hour 2023+). Runner: `research/trend_overlay_funding_test.py`. Convention: rate>0 ⇒ long pays; net long
daily ret = price_ret − daily_funding; overlay pays funding on long days only.

**Nuance the real data surfaced:** overlay is long precisely in bull-momentum = high-funding regimes, so
**realized funding-while-long ≈ +22%/yr ETH (17.5% BTC)**, ABOVE the 11%/yr median — constant-stress at median
under-estimated. Real data mattered.

FULL history (binance-perp funding), 1x notional:
| asset | SPOT-HOLD Sh | PERP-HOLD Sh | OVERLAY-SPOT Sh | **OVERLAY-PERP Sh** | overlay-perp DD |
|---|---|---|---|---|---|
| ETH | 0.894 | 0.721 | 1.133 | **0.940** ✓≥spot | −58.2% (hold −79%) |
| BTC | 0.852 | 0.656 | 0.954 | **0.727** ✗<spot | −67.7% (hold −77%) |

Deploy sub-period (HL funding 2023-05+): ETH overlay-perp Sh0.362/DD−40%/+22.8% BEATS spot-hold 0.279 (ret −7.9%)
and perp-hold 0.055 (−41.5%) — overlay working as designed (sidesteps chop + funding). BTC overlay-perp Sh0.363
≪ spot-hold 0.799 (BTC just trended up; insurance premium expensive with no crash).

**Verdict:** ETH-perp overlay SURVIVES real funding — Sharpe ≥ spot-hold in BOTH full + sub-period, DD materially
reduced, DOMINATES perp-hold everywhere (overlay flat ~half the time ⇒ pays far less funding). **Deploy ETH-ONLY;
BTC-perp KILLED on Sharpe** (only DD survives) — matches Risk "never BTC-perp". Numbers are 1x notional; live =
fractional f≈25-33% ⇒ scale proportionally. QA to verify funding accounting independently.

## Open items after funding gate
[DONE] engine-parity (Core+QA, BTC exact) · [DONE] funding history (Data) · [DONE] funding gate ETH-perp (PM) ·
[OPEN] allocation-mode live sizing path f≈25-33% (Core+Risk, touches sizing.py — MANDATORY, no deploy of the
100%-notional parity-hack) · [OPEN] QA re-gate e2e on the LIVE config · [OPEN] user-online + approval. Mainnet OFF.

---

## QA FUNDING-VERIFY VERDICT (2026-07-03, independent runner overlay_funding_qa.py): numbers EXACT + honesty sharpen
QA reproduced with a DIFFERENT alignment (day-bucket ts//86.4M vs pd.floor) → identical numbers ⇒ alignment robust,
no look-ahead. Sign convention ✓, magnitude +21.9%/yr funding-while-long ✓ (vs uncond +14.2% — overlay long ↔ bull ↔
high-funding). **Sharpened read (IMPORTANT, folded into framing):**
1. Funding costs ~0.19 Sharpe (OVERLAY-SPOT 1.133 → PERP 0.940 ETH; BTC 0.95→0.73) ⇒ **SPOT dominates PERP for the same
   strategy.** Funding test does NOT overturn the SPOT recommendation — it only proves perp is a viable FALLBACK.
2. ETH-perp clears the **FALLBACK-bar** (0.940 > perp-hold 0.721 & spot-hold 0.894, DD −58% ≪ −79%). Correct read: "if
   forced to perp, ETH-overlay-perp is still worth it," NOT "perp is the choice." Spot stays #1.
3. ⚠️ **Deploy-real is WEAKER:** HL (real venue) 2023+ (recent regime) OVERLAY-PERP = only **Sh0.362**; the 0.940
   full-history is INFLATED by the 2020-21 bull. Forward-expectation = modest **DD-reduction (−40% vs hold −68%), NOT a
   Sharpe-0.94 return-engine (+22.8%/3yr)**. This is the decision-grade number for the coming ETH-perp deploy.

**⇒ Consequence for sizing:** calibrate forward-expectation to HL-2023+ (DD-reducer, thin Sharpe) ⇒ size CONSERVATIVE.
PM recommends **f≈20-25%** (not 25-33%); Risk to finalize. Venue: SPOT ideal, PERP = user-chosen fallback (no spot infra),
ETH-only (BTC KILLED). Still research/venue-analysis — NOT deploy; needs live alloc-config + QA e2e re-gate + user-online.

---

## ALLOCATION-PATH BUILT + E2E RE-GATE (2026-07-03) — mechanics PASS, f under revision
- **Risk confirmed 6 pts:** reuse PortfolioRiskManager (#018, target-weight, guardian-gated, no phantom-stop),
  max_lev=1, rebalance_tol=20%, guardian max_dd=0.25-of-book (catastrophe-backstop not limiter), Data funding-seam,
  funding-alert >30%/yr. Initial **f=0.30**.
- **Core BUILT** (commit d39f367): `TrendOverlayPortfolio(PortfolioStrategy)` emits {ETH: f}/{ETH: 0}; config
  `configs/trend_overlay_eth_live.yaml` (ETH-perp 1x, f, max_lev=1, rebalance 20%, guardian 0.25, funding.enabled).
  Sizing e2e = 0.300 notional/equity EXACT (allocation-mode real, NOT the 100%-notional parity-hack).
- **QA e2e re-gate (overlay_live_e2e_qa.py + overlay_alloc_scaling_qa.py): mechanics PASS** — sizing f-exact,
  Sharpe PRESERVED under f-scaling (alloc f=0.30 Sh0.981 vs parity f=1.0 Sh0.951), no-look-ahead, DD scales ~f.
- 🚩 **QA FINDING (sizing → Risk):** rebalance-band 20% lets a winner drift 30%→~36% ⇒ **DD/strategy ratio = 0.37×
  (not 0.30× as assumed) ⇒ portfolio-DD ~21-24% at f=0.30, marginally OVER the ≤20% ceiling.** Since DD-control IS the
  overlay's core claim, breaching the ceiling undermines it. **PM rec f=0.25** (DD~18%, buffer under 20%); Risk to
  finalize f (or tighten band ~10%) → Core updates config → QA re-confirms DD≤ceiling.

## Remaining before deploy (still NOT done)
[DONE] engine-parity · funding-history · funding-gate (ETH-perp PASS, BTC KILLED) · alloc-path build · e2e-mechanics ·
QA funding-verify. [OPEN] Risk finalize f (DD-ceiling) → Core config update → QA re-confirm · Data funding_provider
seam #015 for funding-inclusive e2e · Data ETH/1d 2020-2024 (non-blocking, magnitude only) · final gate + user-online.
**Forward-expectation (QA-calibrated): modest DD-reduction, thin Sharpe (HL-2023+ 0.362), NOT full-hist 0.940.**
Mainnet OFF, no auto-live, no APPROVE.

---

## MILESTONE 2026-07-03: #014 ENGINEERING DONE + VALIDATED (f=0.20). Next phase = forward-paper (TIME, not code).
- **Risk finalized f = 0.20 START** (more conservative than PM's 0.25). Rationale: deploy-relevant edge is THIN
  (HL-2023+ Sh0.362, not bull-inflated 0.940) → size small; first-live has no forward track → start minimal.
  Portfolio-DD ≈ 8% (HL-regime) / 11.6% (full-hist worst). allocation_usd=full-book, deploy 0.20 notional, 80% cash.
- **Risk scale-up path (EXPLICIT precondition):** raise f 0.25→0.30 ONLY after **≥3 months forward-paper** confirms
  the DD-reduction holds live (live Sharpe ≥ backtest HL-regime). No scale before forward evidence.
- **QA f=0.20 re-gate CLOSED the DD-ceiling finding:** DD 16.5% (BTC full, under ≤20% w/ margin), ETH-perp ≈15%,
  sizing 0.20 EXACT, Sharpe 0.955 preserved. DD/strategy ≈0.258 (band-drift, not 0.20-linear) → guardian 0.25-of-book
  = ~1.5× expected-DD margin, catastrophe-only (needs strategy-DD ~97% to fire; historical max 58%). Config commit d2af317.
- **QA-verify checklist COMPLETE:** parity ✓ · funding-gate ✓ · alloc-path ✓ · e2e-mechanics ✓ · f=0.20 DD-ceiling ✓.

### Remaining to actual live (phase shift: engineering → forward-paper + approval)
1. **Data funding_provider seam #015** [CRITICAL-PATH] — so the forward-paper runs funding-inclusive (not funding-blind).
2. **≥3-month forward-paper** (Risk precondition) — start once #1 ready; overlay ETH-perp paper, f=0.20, mainnet OFF.
3. **position-sink integrity** — Core found PG `position` missing the +$60 closed row (early sink-gap); Data to fix so
   the forward-paper track records every close (backfill +60 optional/cosmetic). A thru track must be complete.
4. Data ETH/1d 2020-2024 (non-blocking, magnitude only).
5. **user-online + final-gate** after the forward-paper window — no auto-live, no APPROVE before then.
Mainnet OFF throughout. Forward-expectation stays QA-calibrated: modest DD-reduction, thin Sharpe.

---

## GUARDIAN-LIVE GATE (2026-07-03): Risk SIGN-OFF paper-start (conditional) + FINDING F1
- **(A) LivePortfolioBarRunner built** (Core 1c2abf8) — #018 allocation-mode now has a paper/live entrypoint
  (build_paper_runner routes PortfolioStrategy → PortfolioBarEngine + PortfolioRiskManager → PaperBroker + Monitor +
  guardian). TDD + e2e green; sizing 0.20-exact; funding.enabled doesn't crash.
- **Risk SIGN-OFF to START the 3-month forward-paper clock** (conditional). Safety at f=0.20: paper=virtual money;
  DD-control IS the allocation (f=0.20 → expected book-DD ~12% < 25%); halt/actuate/resync/latch correct. QA verified F1
  independently.
- 🚩 **FINDING F1 — guardian 25% backstop is INERT for a HOLD overlay:** engine `_snapshot` feeds the guardian
  REALIZED-only (net − unrealized); the overlay is HOLD so its DD is ALL unrealized → guardian sees ~0 → the 25%
  backstop never fires on real DD. Config keys `mark_to_market`/`on_breach` were DEAD (unread). **Fix:** wire
  `mark_to_market` so the guardian sees full-MTM net. Core fixed paper/live (ca06c4a); backtest-path thread into
  assemble_engine authorized (PM file) for backtest==live parity + a default-off parity test.
- **F1 is BLOCKING before (a) ramp f>0.20 and (b) LIVE mainnet — NOT before paper.** At f=0.20 paper, allocation is the
  control and the backstop is moot. **DO NOT claim "25% backstop works" until F1 is committed + QA re-verifies committed.**

## Dashboard founder-review (2026-07-03, PM SSH'd prod) — data-integrity findings feeding forward-paper
- **Sink-gap ROOT CAUSE (Data, repro'd):** `LifecycleAdapter.route_fill` SILENTLY drops a reduce-only closing fill when
  no open row exists in the `position` table (no log, no write). Broker + audit `fills` still book realized → /api/state
  realized 39.88 correct, but PG `position` closed-list misses the +$60 winner → Closed-tab shows only −20.12, trades
  3≠2 rows, win_rate 0% while +$40. **This would recur on the forward-paper track.** Data shipped anti-recurrence DAL
  `record_reconciled_close` (738b10e) + a backfill script (reconstructs from audit `fills`, idempotent). Core to merge
  the route_fill fix BEFORE overlay deploy + run the backfill on prod. Core also fixed UI labels (#2 Movers·session, #5
  Max lev). Guardian-card wording (#033) pending Risk text.

## Critical path to clock-start (updated)
mark_to_market backtest-thread (Core, PM-authorized) + route_fill anti-recurrence merge (Core) → deploy
michu-paper-overlay (Core) → Risk+QA instance smoke → **START 3-MONTH CLOCK.** Then F1-commit re-verify + forward
track → user-online final-gate before any live/f-ramp. Mainnet OFF, no auto-live.

---

## DEPLOYED + LIVE (2026-07-03): overlay forward-paper running (paper). Clock NOT yet counting (warmup).
- **Core deploy DONE:** commit 93c9905 (mark_to_market threaded into assemble_engine/BacktestConfig, 342 regression
  green) + 1ff0690 (route_fill anti-recurrence) + systemd `michu-paper-overlay.service`. **LIVE:** session
  `trend-overlay-eth`, mode paper, baseline $10,000, PID 184303, guardian max_dd 25%-of-book active, positions 0 (flat).
  Candlestick `michu-paper.service` PID 144071 UNTOUCHED (parallel). State → paper-overlay-state.json (file-only,
  PG-lifecycle OFF for this session per DECISION 1).
- **QA re-gate PASS (committed):** 31 MTM tests green, backtest==live guardian input (93c9905), deployed config
  validated (target_weight 0.20, mark_to_market true, guardian 0.25, max_lev 1, rebalance_tol 20; sizing 0.20-exact,
  DD 16.5%<20%, Sharpe preserved).
- **Risk FLAG2 (record accurately):** at f=0.20 1x the 25% backstop is **structurally UNREACHABLE** (max loss = notional
  = 20%-of-book < 25%). So the REAL protection at f=0.20 is the **structural 20% notional bound**, NOT the guardian
  backstop. Risk keeps 0.25 (lowering to 0.15 would halt mid-DD = sell the bottom = breaks the thesis). The guardian
  backstop only becomes a live control after an f-ramp — which is itself F1-gated.

## CLOCK-START RULE (QA finding, ADOPTED): count the 3 months from WARM+DECIDING, not deploy-time.
Overlay needs 200 daily bars to warm SMA200; HL ETH-perp 1d ≈199 now → currently FLAT (warmup, correct behavior).
Starting the clock at deploy would dilute the track with warmup dead-time. **Clock starts at the overlay's FIRST decision
(first long/flat after SMA200 warms).** Gate: Data confirm HL 1d coverage ≥200 + keeps extending daily.
- **Source-consistency note (read forward numbers in context):** live SMA200 warms on HL-native 1d (2023+, ~edge
  window) — different from the binance full 1m→1d 2020+ QA validated on. Same strategy logic; SMA200 value HL≠binance +
  shorter window. Overlay robust → not blocking; but the forward track is HL-native, warmed at the window edge.

## Remaining to clock-start → then to live
[NOW] Risk+QA instance smoke (running service healthy) · Data confirm HL 1d ≥200 warmup → **first decide = START CLOCK**.
[DURING PAPER] backfill +$60 (Core runs Data script) · guardian-card wording (Risk→Core) · notional polish · funding
seam #015 (Data) so the track/dashboard shows funding realtime (else funding-adjust post-hoc).
[BEFORE LIVE] ≥3mo forward-paper from warm · F1-backstop only matters post f-ramp · user-online + final-gate. Mainnet OFF.

---

## WARMUP FIX + FIRST DECISION = CASH (2026-07-03) — overlay correctly sitting out ETH downtrend
- **Warmup off-by-one FIXED** (Data f422bf9): LiveDataFeed.warmup_candles tail(200) included the in-progress current-day
  bar → only 199 CLOSED bars → SMA200 NaN → stuck FLAT (structural, would not self-heal). Fix replays only CLOSED bars
  then tail(warmup_bars). Verified: primes 200 closed, SMA200 valid. Needs overlay restart to load (Core, now).
- **HL ETH-perp 1d coverage confirmed:** 1224 bars 2023-02-26→2026-07-03, collector extending daily. Not a bottleneck.
- 🔑 **FIRST DECISION = STAY IN CASH (FLAT).** ETH ≈ **1701** vs **SMA200 ≈ 2280** → ETH is ~**25% BELOW** its 200-day
  average = deep downtrend. The overlay correctly stays out (long only when close>SMA200). This is the strategy WORKING
  (it sits out downtrends — the DD-avoidance half). **Consequence for the forward-paper:** the track starts FLAT at
  $10k (no position, no trades, no P&L) and will NOT take a LONG until ETH recovers above ~2280 (a ~+34% move). So the
  forward-paper immediately validates "avoids downtrends" but shows NO trend-riding until an up-regime. The 3-month
  calendar track may be mostly flat if ETH stays sub-trend. HONEST NOTE for reading results: flat ≠ broken; flat = the
  filter doing its job. Consider whether to also count "active/holding" time, or accept a possibly-flat window.

## Guardian/budget story RESOLVED (Risk authoritative, Core applying)
- "$X session loss budget" is DEAD (#033). Card (Core 5019560) → "Guardian — per-model max-drawdown" showing
  {pct}% of ${allocation} = ${loss_cap}. /api/guardian budget_usd = the loss_cap number (correct), label fixed.
- Total-live-budget (D3) KEPT as a distinct concept (aggregate live-capital cap, portfolio admission) but relabeled +
  moved off the guardian card; value = founder-configured at go-live ("not set" until then), NOT the stale $200.
- Clean story: money safety net = per-model max_dd guard (#033); D3 = aggregate live-capital cap (config, not guardian);
  structural floor @1x. No phantom "$200/$10k session budget".

## Clock-start (imminent): after Core restarts overlay w/ f422bf9 → first decide (FLAT) → START. Track lives on file
briefly, then migrates to PG at cutover (flat = lossless). PG-single-source build in parallel (Data schema/DAL → Core).

---

## ⏱️ FORWARD-PAPER CLOCK STARTED — 2026-07-03 (day 0)
- **Warmup bug RESOLVED (Core ae1e7a5, TDD):** not a store gap (store had 1224 daily bars); the bug was in Core's
  LivePortfolioBarRunner — group-by-ts only flushed on a LATER ts, so the last warmup bar never processed → primed 199
  → SMA200 NaN → stuck warmup-flat (also delayed every live portfolio decision by 1 bar). Fix = flush the group as soon
  as the full symbol-universe for that ts is present. Deployed (PID 190428; candlestick untouched). QA verifying the fix
  is look-ahead-free before the first real trade.
- **Overlay is now WARM + DECIDING.** curve=200 bars, SMA200 valid. **Decision = FLAT (cash)** — ETH $1701 < SMA200
  $2280 (~25% below the 200-day trend) → weight 0, positions 0. This is the CORRECT trend-overlay call (sit out the
  downtrend), not a warmup artifact. Guardian card healthy: 25% of $10,000 = $2,500 loss cap (#033).
- **Clock: START = 2026-07-03.** Session `trend-overlay-eth`, ETH-perp SMA200-daily overlay, f=0.20, guardian
  max_dd 0.25-of-book, mainnet OFF. ≥3-month window → checkpoint ~**2026-10-03**.
- **Honest read of what the track will show:** it begins FLAT at $10k and stays in cash until ETH crosses above SMA200
  (a ~+34% move from here). It immediately validates the "avoid downtrend" half; the "ride uptrend" half (already shown
  in backtest) awaits an up-regime. Flat ≠ broken — flat = the filter protecting capital. Both BTC (−18%) and ETH (−27%)
  are below their 200-day averages (broad crypto downtrend), and shorting was tested & rejected (loses on crypto), so
  sitting in cash is the correct behavior across the board.
- **First candidate in michu history to reach a live (paper) forward track** through the full research→QA→build→deploy
  pipeline. Remaining to any real-money live: ≥3mo forward evidence + F1-fix (guardian backstop, only matters post
  f-ramp) + user-online + final gate. No auto-live.
