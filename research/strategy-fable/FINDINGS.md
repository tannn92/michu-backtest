# Strategy-Fable FINDINGS log

Conventions: fees = maker 1.5bps/side crypto, taker 4.5+1slip bps for market-style exits;
VN 0.15%/side + 0.1% sell tax. IS crypto = 2020-01→2024-06, OOS = 2024-07→2026-06.
OPT = optimistic touch-fill, CON = conservative (0.25 ATR penetration required).
drift = percentile of strategy mean gross vs random duration/direction-matched entries.

---
## Idea 1: Funding-extreme contrarian LONG (BTC/ETH perp) — **NULL (regime-dead + partial fill artifact)**
Hypothesis: extreme negative funding = crowded shorts/panic -> long collects funding + bounce drift.
Event study (IS, hourly overlapping): bottom-5% funding -> BTC fwd24h +75bps vs +14 uncond; looked strong.
Trade rule: funding <= rolling-90d 5th pctile -> limit buy at close (or -0.5ATR), TTL 8h, hold 24/72h, one pos at a time, funding P&L incl.
- IS: net +62..185bps/trade, tSR 1.2-3.1, drift 78-100. **OOS: NEGATIVE on nearly all variants** (BTC 24h: -25bps CON, drift 14; ETH 72h: -86bps CON, drift 22).
- Absolute threshold (<= -1bp/8h): OOS n=7-21 (<30, thin) — deep-negative funding events almost stopped post-2024 (BTC OOS: 10 events vs 149 IS). CON-fill IS flat/negative -> 24h variant also a maker-fill artifact.
Verdict: 2020-22 funding-panic bounce was real but the funding regime changed; no tradeable OOS edge. NULL.
(Extreme-POSITIVE funding short: event-study weak/mixed IS — not pursued.)

---
## Idea 2: ETH/BTC relative value (ratio z-score MR + momentum, 1h) — **NULL (signal-info gate)**
Signals: log-ratio z & momentum over 7/30/90d; forward ratio returns 24/72/168h; dollar-neutral spread.
- 7d mom/z: IC IS +0.04..+0.06, OOS -0.02..-0.07 (SIGN FLIP).
- 90d mom: IC IS -0.115 @168h (looked like LT mean-reversion), OOS -0.005 (gone).
- Buckets non-monotonic everywhere. No signal survives IS->OOS; never reached trade sim. NULL.

---
## Idea 3: Crypto hour-of-day / US-close drift — **REAL ANOMALY, NOT TRADEABLE (sub-cost / fill artifact)**
Finding: BTC & ETH drift UP in the 2h after US equity close (h21-22 UTC), down h23.
- Stability: positive 6/7 years (2020-26) on BOTH syms; IS t=2.6/2.3, OOS t=1.8/2.1 (h21-22 hourly).
- Mechanistic fingerprint: effect FOLLOWS US DST (summer: h21 strong t~3.1-3.2; winter: shifts to h22 t~2.3-2.7). Present weekends too (weaker).
- Gross: BTC +8.5bps IS / +6.5 OOS per 2h window; ETH +9.2/+11.0 (t~2.6-3.7). REAL.
- But: taker-taker cost 11bps -> net ~0. Maker-entry 1m-sim: OPT-fill net +1..3bps (t<1); CON-fill (2bps penetration) net NEGATIVE (missed days drift +30..88bps = adverse selection measured).
- Maker-both-sides: OPT net +5bps t~1.5-2.2, CON net -1..-6bps => **edge exists only under touch-fill = MAKER-FILL ARTIFACT** per protocol. Rebate venue (-0.5bps) CON: +2.6-3.2bps t<=1.0 — too thin.
Verdict: anomaly real & scientifically clean, but exactly cost-sized. NOT COUNTED. (h23 short leg: -3..-4bps gross < costs, dead on arrival.)

---
## Idea 4: Vol-squeeze breakout + maker RETEST entry (BTC/ETH 1h) — **NULL (retest = adverse conditioning)**
Rule: rv24 bottom-quintile squeeze, close breaks 48h high/low, limit AT broken level TTL 12h, tgt +2ATR maker / stop 1ATR / time 48h.
- Both fills, both periods NEGATIVE: BTC CON IS -37bps/trade (drift-pctile 0), OOS -18bps (drift 7); ETH similar.
- Mechanism confirmed: breakouts that RETEST are the failures; runners never fill you. Retest filter actively selects losers.
- Raw signal without retest (taker chase at close): BTC gross +16-37bps @24-48h holds IS+OOS, ETH flips sign OOS. Taker RT ~11bps eats most; chasing is outside maker mandate. Not pursued.

---
## Idea 5: Low-vol regime range-edge fade, maker (BTC/ETH 1h) — **NULL (adverse selection again)**
Rule: calm regime (rv24 pctile<0.3), limit at 48h range edge when close within 0.5ATR, tgt 1.5ATR maker / stop 1ATR / 48h.
- OPT: ~0 net. CON: BTC -17/-23bps IS/OOS (drift 11/2), ETH -35/-26 (drift 0/5).
- Same signature as RSI2 lesson: passive edge-fades get picked off; bounce-winners don't penetrate, breakout-losers do.
Crypto maker-fade family (RSI2, range-edge, retest) = conclusively adverse-selected on OHLC-honest fills.

## Crypto phase summary (Ideas 1-5)
No countable candidate. Two real-but-untradeable findings: (a) US-close drift anomaly (Idea 3, cost-sized), (b) funding-panic bounce existed 2020-22 but funding regime died. Passive-fill strategies uniformly destroyed by adverse selection under honest CON fills.

---
## Idea 7: VN cross-sectional (MOM 12-1/6-1/3M/1M, REV-1M, LOWVOL, 52wk-high; k=3/5, monthly) — **NULL**
26 VN30 large caps daily 2009->2026 (SURVIVOR-BIASED universe — flagged), 0.4% RT costs, 1-day exec lag + 7% price-limit deferral. Benchmark = EW same universe (shares the bias). IS 2009-21 / OOS 2022-26.
- Nothing beats EW consistently: MOM_12_1 act -6.0%/yr IS / +4.5% OOS (flip); MOM_6_1 negative both; REV_1M -15%/yr IS (=> 1M continuation existed IS, gone OOS); LOWVOL/HI52/MOM_1M/3M all |IR|<0.6 and inconsistent. NULL on this universe (note: 26 survivor names is a weak testbed for XS effects).

## Idea 8: VN seasonality — **REAL overnight effect, untradeable; rest weak**
VNINDEX daily 2009->2026 (IS/OOS = pre/post 2022):
- **Overnight carries ALL return**: overnight +4.7bps/d t=4.0 IS, +10.5 t=5.8 OOS; intraday +1.3 IS, **-7.7 t=-2.3 OOS**. Consistent, strengthening. Untradeable directly (0.4% RT daily + T+2.5 forbids next-morning sale). VALUE = execution rule: enter at ATC close, never at open; intraday holding has negative expectancy. (VN30F1M futures overnight-gap trade plausible — no futures data to test.)
- Turn-of-month: +17.3bps t=3.8 IS but +8.3 t=1.2 OOS — not confirmed.
- Day-of-week: Wed positive both (t=2.4/3.7), Mon negative both — but 2-day holds can't clear 40bps RT. Untradeable.
- Months: Jan/Feb mildly positive both periods (Tet-ish), too coarse to trade.

---
## Idea 9: Cross-venue funding-spread carry (short-HL/long-BN delta-neutral) — **REAL BUT DECAYED TO ~0; monitor only**
HL funding systematically > Binance: spread mean +0.69bps/8h (2023-06->2026-07), autocorr(1)=0.66-0.69, hit 77-84%.
Rule (tuned IS 2023-06->2025-03 only): 7d trailing spread mean, enter |s|>0.3bps, exit hysteresis 0.05bps; costs 3bps per transition (2 maker legs).
- BTC: IS net +11.0%/yr (t=25); OOS (2025-04->2026-07) net **+3.0%/yr** (t=11.9). ETH: IS +8.8%, OOS +3.4%.
- Yearly net: 2023 +7.4/8.5, 2024 +11.7/8.0, 2025 +4.9/2.8, **2026 +0.0/+1.2** — being arbed away, near zero now.
- t-stats overstate safety: venue-basis drift, leg-in risk, margin cost NOT modeled and are same magnitude as residual edge.
Verdict: technically passes all gates (net+, IS+OOS, n huge, delta-neutral so drift-bench trivial) but current-regime expectancy ~0-3%/yr and shrinking. NOT deployable; keep as MONITOR (re-activate if spread regime widens: new listings, vol shocks, HL incentive changes).

---
## Idea 10: Liquidation-cascade deep-bid harvesting (bid k*ATR below, re-quoted hourly) — **NULL, strongly negative**
k=2/2.5/3 ATR24, long & short, tgt +1ATR maker, 24h time exit. n=86-725 per cell.
- ALL cells negative: e.g. BTC long k=2 CON: IS -44bps/trade (drift 0), OOS -47bps (drift 0). Shorts worse IS.
- Win rate 60-80% but tail continuation dominates: deep fills = front-running liquidation cascades.
META-RESULT (with Ideas 4,5, prior RSI2): on OHLC-honest fills, passive-liquidity entries on BTC/ETH lose at EVERY distance from mid (edge-fade, retest, 2-3ATR cascade bids). The maker rebate does not compensate adverse selection at 1h granularity.

---
## Idea 11 (scan): Binance funding-window drift (hours-to-funding x upcoming-rate sign) — **NULL at scan gate**
No IS->OOS-consistent pattern; OOS conditional cells thin (n~49). Not pursued.

## Idea 12 (scan): VN intraday session shape (15m, 2023-09->2026-07, split-half consistency)
- Open bar (09:15): strongly + (overnight gap prints). **Morning bleed 09:45->11:30: consistently NEGATIVE** across VNINDEX/FPT/HPG/SSI in BOTH halves (index -1.5..-2.7bps/15m slot, t to -3.6; ~-10..-15bps cumulative/morning). Early afternoon mildly +.
- Long-only cash: untradeable (no shorting; costs). VALUE: execution rule — never buy the open; buy lunch/ATC. LEAD (untestable, no data): VN30F1M short 09:45->11:30, futures costs ~2-3bps RT vs ~10bps bleed — needs VN30 futures + VN30 index intraday data.
- Artifact note: VNINDEX 14:30/14:45 slots show a huge H2-only spike pair (-17/+12bps, t~|7-11|) not present in single names — index ATC computation artifact, not tradeable.

---
# CAMPAIGN SUMMARY (2026-07-03)
Families tested: funding-level contrarian, ETH/BTC RV, hour-of-day seasonality, squeeze breakout-retest,
range-edge fade, cascade deep-bids, x-venue funding carry, funding-window drift, VN cross-sectional (7 signals x 2 sizes),
VN calendar/session seasonality. All with honest OPT/CON maker-fill bracket, drift-matched benchmarks, IS/OOS, n>=30.

**Candidates that COUNT (per protocol): NONE deployable.**
- Closest: Idea 9 x-venue funding carry — passes every formal gate (IS+OOS net+, delta-neutral) but edge decayed to ~0-3%/yr in current regime with unmodeled venue-basis risk of similar size. Status: MONITOR, re-activate if spread regime widens.

**Real-but-untradeable anomalies (knowledge, not P&L):**
1. US-close drift (crypto): +6.5-11bps gross per 2h (21:00-23:00 UTC), t~3, 6/7 years, DST-tracking fingerprint. Cost-sized; maker version is a fill artifact. Use as EXECUTION TIMING: schedule buys into 21:00-23:00 UTC, avoid buys at 23:00-00:00.
2. VN overnight effect: ALL of VNINDEX return is overnight (OOS: overnight +10.5bps/d t=5.8, intraday -7.7 t=-2.3) + morning bleed 09:45-11:30. EXECUTION RULE: enter at ATC, never at open. LEAD: VN30F overnight/morning trades (need futures data).
3. Funding-panic bounce (2020-22) existed but the funding regime died post-2024.

**Meta-result (strongest finding):** on OHLC-honest fills BTC/ETH, passive-liquidity entries lose to adverse
selection at EVERY distance from mid (range-edge fade, breakout-retest, 2-3 ATR cascade bids; + prior RSI2).
Maker fee advantage (1.5bps, even -0.5 rebate) does NOT compensate. Any future maker strategy must have a
non-price-conditioned fill trigger (time/schedule-based) or live-L2 evidence, per the maker-fill-realism lesson.

**Strongest next leads:** (a) VN30F futures data -> test morning-bleed short + overnight gap (only lead with
fresh gross edge > realistic costs); (b) keep x-venue funding-spread monitor (weekly check, threshold 0.5bps/8h);
(c) if L2 data ever available: re-certify the US-close drift with queue-position-aware fills.

===========================================================================
# CAMPAIGN 2 (2026-07-03) — VN30F1M futures + schedule-triggered maker class
Data: data_store/vn_futures/VN30F1M {1d 2017-08→2026-07 (2207), 1h/15m 2023-09→now}.
ts encodes LOCAL VN wall-clock (raw hour = session time; no tz convert). Futures shortable,
no T+2.5, RT cost ~2-3bps. IS/OOS: daily split 2022-01-01, intraday split 2025-01-01.
Roll = 3rd Thursday (flagged/excluded variant). Entry ATC(14:30 auction)/exit ATO(09:00
auction) = SCHEDULED auction crossing = honest fill, no adverse-selection artifact.

## Idea 11: VN30F1M overnight-hold (buy ATC -> sell next ATO) — REAL beta-timing overlay, not standalone alpha
- Overnight-only long: IS +4.67bps/day t=2.19, OOS +3.70bps t=1.96. Intraday-only: +3.01 IS / -0.34 OOS (day session dead OOS). Overnight std 71bps vs full-day 158bps -> HALF the vol.
- Sharpe (net 2bps): overnight 0.60 IS / 0.43 OOS vs buyhold 0.79 / 0.39. So overnight-only ~matches buyhold Sharpe at half exposure; intraday-only Sharpe 0.12/-0.30.
- BUT market-neutral night-minus-day spread t<1 (0.36 IS / 0.99 OOS) -> the session tilt alone is NOT significant; raw overnight fails random-daily-hold drift bench (market drifts up).
- Verdict: useful RISK-REDUCTION overlay for a long-VN30 holder (hold overnight, skip day session), not standalone market-beating alpha. Net dies at 5bps.

## Idea 11b: ⭐ VN30F1M OVERNIGHT AFTER UP-DAY — STRONGEST CANDIDATE OF CAMPAIGN (qualified survivor)
Rule: at close t (ATC) if close_t>close_{t-1} (prior session up, known at close) -> LONG overnight, exit next ATO. Else flat. Overnight continuation of positive momentum.
- Net@2bps: IS +5.72bps/day (t=2.05), OOS +4.41bps/day (t=2.09). Positive through 5bps (IS +2.72 / OOS +1.41).
- Sharpe (net 2bps): 1.32 IS / 1.36 OOS — remarkably stable. annNet +14.4%/+11.1%, maxDD -11.3%/-9.6%.
- After DOWN-day overnight = NEGATIVE both periods (-1.35/-1.84) — clean sign split, the conditioning is real.
- DRIFT BENCH: up-day selection beats random-subset-of-overnights at pctile 94.4 IS AND 94.0 OOS (adds ~3bps over the raw overnight-drift baseline, consistently). n_sel≈600/period.
- Yearly: positive EVERY year except 2022 bear (-2.07); t≥1.9 in 2017/21/23/24. Roll-exclusion IMPROVES it (net@2bps +6.11 IS / +5.13 OOS) — not a roll artifact.
- Honest caveats: (1) drift-pctile 94 is just under my pre-set p95 bar — borderline, but 94 in BOTH periods is far more convincing than one lucky 96; (2) direction is always LONG so it carries VN30 beta (drift bench controls the overnight baseline, but not equity beta); (3) fails in sustained bear (2022) — a trend filter (SMA20 gate: IS Sharpe1.26/OOS0.79) partly fixes but adds a parameter.
- **VERDICT: qualified SURVIVOR. Net+ after realistic cost, beats drift in BOTH IS+OOS (p94), n≥600, honest scheduled auction fill. Best lead in either campaign. Deploy-candidate pending forward paper + a bear-regime guard.**

## Idea 12: VN30F1M morning-bleed SHORT (09:45->11:30) — NULL at drift gate
- Net@2bps positive (IS +4.4, OOS +1.7) BUT drift-pctile ~53-55 both periods = NO better than a random equal-duration intraday short. The specific 09:45-11:30 timing adds nothing over generic mild intraday-short premium (which is itself fragile, OOS t=1.37). Fails "must beat drift benchmark". NOT a candidate.
- 15m slot profile: 09:00 open bar volatile, 11:00 slot mildly negative, 13:00 afternoon-open +2.8/+4.9 positive (t~3.2) — no clean tradeable slot net of cost.

## OBJECTIVE 2: Schedule/time-triggered trades (honest clock-time crossing)
Rationale: a scheduled marketable order crosses at the clock time -> honest fill, no
adverse-selection artifact (unlike resting price-conditioned limits). Cost = taker-at-schedule
(11bps RT crypto) OR maker-with-timeout-then-taker (measured on 1m).

### Idea 13a: US-close drift as SCHEDULED long 21:00->23:00 UTC (crypto) — NULL (still fill-bracket)
- Maker-timeout(20m)-then-taker: BTC net IS +3.71/OOS +0.98bps; ETH IS +4.38/OOS +4.30. Looks ok BUT maker-both%=99 => the "maker fill" is just the OPTIMISTIC touch (price wiggles below prior close within 20m ~always; a touch != a queue-guaranteed fill). Honest CONSERVATIVE bound = pure-taker: BTC -4.25/-6.98, ETH -3.56/-3.61 bps => NEGATIVE. Edge lives inside a fill-bracket spanning zero -> NOT certifiable. Same artifact as Campaign 1.

### Idea 13b: Crypto scheduled hourly grid (24 entry-hours x 5 holds x 2 dirs, survive 11bps taker IS+OOS)
- BTC: NOTHING survives.
- ETH: only (enter 18:00 UTC, hold 4h=exit 22:00, long) survives: gross IS +14.3/OOS +12.0bps, net@11bps +3.3/+1.0, t=3.50/2.27, drift-pctile 100/92 (beats random 4h holds — REAL: US-afternoon-into-close drift).
  BUT: (1) net OOS +1.0bps is razor-thin; (2) 1 winner out of 240 tests = multiple-testing suspect; (3) same window on BTC nets OOS -3.78 (NEGATIVE) — not robust across the two majors; (4) yearly gross weakened 2022-23 (1-2bps) then returned. => confirms US-session drift is a robust GROSS anomaly but cost-sized; NOT a countable candidate.
- Meta: crypto scheduled taker trades don't clear the 11bps RT cost. The ONLY schedule-triggered survivor is on VN30F futures (Idea 11b) where auction fills are cheap+honest AND the overnight-up-day conditioning ~doubles the edge.

===========================================================================
# CAMPAIGN 2 SUMMARY (2026-07-03)
Objective 1 (VN30F1M futures) — the lead PAID OFF:
  ⭐ SURVIVOR: overnight-long conditioned on prior-day-up (enter ATC 14:30, exit ATO 09:00).
     Net@2bps IS +5.72bps t=2.05 / OOS +4.41bps t=2.09; Sharpe 1.32/1.36; drift-pctile 94 both;
     positive every year but 2022; honest scheduled auction fill. QUALIFIED SURVIVOR (borderline
     p94 vs p95 bar; carries VN30 beta; needs bear-guard). Best lead of BOTH campaigns.
  Plain overnight = risk-reduction beta-timing overlay (Sharpe ~ buyhold at half vol), not alpha.
  Morning-bleed short = NULL (fails drift bench, no better than random-timed short).
Objective 2 (schedule-triggered class):
  Crypto US-session drift (18-22 / 21-23 UTC) = robust GROSS anomaly (drift-pctile 92-100) but
  cost-sized: pure-taker nets ~0 (ETH +1bp OOS, BTC negative); maker version = touch-fill artifact.
  NO countable crypto scheduled survivor. The class works only where fills are cheap+honest (VN auctions).

Cross-campaign takeaway: the one genuine survivor (VN30F overnight-after-up-day) is EXACTLY the
schedule-triggered form the meta-result predicted would be the viable maker class — auction crossing
(honest fill) + momentum conditioning + a market (VN overnight) whose drift exceeds realistic cost.

===========================================================================
# CAMPAIGN 3 (2026-07-03) — characterize the VN30F1M survivor (full writeup: VN30F-SURVIVOR.md)
## Beta/alpha decomposition (PER CALENDAR DAY, net 2bps)
- Pure overnight beta (always-long-ON): +2.67/+1.70 bps/day, Sharpe 0.60/0.43 (IS/OOS).
- Strategy (up-day ON): +3.14/+2.38 bps/day, Sharpe 0.98/1.00.
- Conditioning INCREMENT: +0.47/+0.68 bps/day of RETURN only; but ~DOUBLES Sharpe & halves DD.
- Signal reg r_on=a+b·1[up]: b=+6.75(t1.58)/+5.90(t1.55) per half — borderline; pooled t=2.21.
- => ~60-70% of P&L is BETA; conditioning = modest borderline return edge, real RISK improvement.
## Bear gate (PRE-REGISTERED SMA50, frozen in VN30F-GATE-PREREG.md before testing)
- PRE-REG PRIMARY SMA50 FAILS: OOS Sharpe 1.00→0.89, 2022 only halved (-5.2%→-2.1%).
- SMA30 removes 2022 (+0.6%) & lifts Sharpe(1.49) but NOT pre-reg & band unstable (50/100 fail) = parameter-luck.
- No simple trend gate robustly fixes 2022. Bear vulnerability = real unpatched weakness.
## Robustness: threshold-stable (cc thr -0.2%..+0.5% all Sharpe~1+); NOT roll-driven (excl-roll IMPROVES OOS Sharpe 1.36→1.60; roll-exits -3.14bps drag); overnight-SPECIFIC (hold-through-day → Sharpe 0.06/0.30).
## VERDICT: real+robust+honest, but MOSTLY BETA; conditioning mainly de-risks (Sharpe .5→1.0), small borderline alpha. NOT deployable (no VN-index-futures infra; unpatched bear risk). Research-validated finding.

## SECONDARY crypto (fresh angle only): BTC-ETH short-horizon lead-lag — NULL
- Contemp BTC-ETH IC ~0.83 (co-move). Next-bar lead IC NEGATIVE (-0.04..-0.05, slight overshoot-reversal, not momentum). Best conditioned (BTC>0.5%→long ETH next bar) gross +2.6bps IS → +0.2bps OOS: sub-cost, decays. 2-asset crypto well confirmed DRY; real avenue = universe expansion (cross-sectional), untestable with BTC/ETH only.

===========================================================================
# CAMPAIGN 4 (2026-07-04) — crypto cross-sectional / stat-arb across 43 perps
Data: 43 Binance perps daily. Data-start (NOT true listing) varies; majors ETH/SOL/XRP/AAVE/etc
TRUNCATED in this store (data begins 2024-2025) -> PIT eligibility = data-availability (conservative).
Cross-section thin pre-2021 (18 coins EOY2020), rich 2023+ (31→43). Survivorship: today's top-43
survivors -> long-only inflated; we use MARKET-NEUTRAL winners-minus-losers (strips beta+most
survivorship). EW benchmark: IS Sharpe 0.96 (2020-23 bull) / OOS -0.13 (2024-26 alt bear) — being
long alts OOS LOSES, so any positive MN result is meaningful. IS/OOS split 2024-01-01.
Funding: only BTC/ETH funding data exists; MN L/S nets funding across legs (flagged, unmodeled for alts).

## Idea 16: Stat-arb PAIRS cointegration — NULL (doesn't persist OOS)
Selected 25 pairs with IS-stationary log-spread (AR1 half-life 2-30d), FROZE hedge ratio + spread
mean/std from IS, traded z>2 in / z<0.5 out on OOS (no lookahead). OOS portfolio: annNet +11.0% but
Sharpe 0.50, t=0.80 (NOT significant), only 16/25 pairs net-positive (~coin-flip). Crypto
cointegration relationships don't robustly persist out-of-sample. Marginal/NULL. (Caveat: crude
AR1 half-life proxy, no true ADF — but even generously it's not a candidate.)

## Idea 14/15: ⭐ Cross-sectional MOMENTUM (market-neutral winners-minus-losers) — SURVIVOR (first clean crypto edge)
Rule: weekly, rank PIT-eligible coins by past-return, LONG top tercile / SHORT bottom tercile (equal
weight, dollar-neutral). Best cell: lookback 7d SKIP most-recent 7d, rebal 7d. Maker 1.5bps on turnover.
- lb7 skip7 rb7: IS Sharpe 0.57 (t=1.41), OOS Sharpe 1.27 (t=2.01), annNet +18%/+22%.
- COST-ROBUST: survives taker 4.5bps (OOS SR gross 1.33 → maker 1.27 → taker 1.15).
- BEATS EW benchmark decisively: EW is NEGATIVE OOS (alt bear, Sharpe -0.13) — so MN momentum is
  genuine cross-sectional ALPHA, not long-alt beta.
- BEATS RANDOM-PORTFOLIO L/S (same k, weekly): pctile 93 IS, **100 OOS** (strat +6.11bps/day vs p95 +2.57).
- LEG DECOMP: MN combo (OOS SR 1.27) >> either leg alone (long 0.21, short 0.35) — the neutralization
  cancels alt-beta and isolates the winners-minus-losers spread. This is the honest source of edge.
- ROBUST neighborhood: OOS positive in 11/12 cells (lb 5-14 × skip 3-10); lb10 skip7 OOS SR 1.35.
  skip=10 collapses; skip~7 (skip the recent-week short-term-reversal) is the sweet spot — economically
  coherent (reversal family below confirms last-week reverses).
- HONEST CAVEATS: (1) IS significance MARGINAL (t=1.41) — the edge is strong OOS, weak IS; likely the
  cross-section is far richer OOS (36-43 coins vs 18-27 IS) so winners-minus-losers is better
  diversified — NOT overfit (OOS is the held-out & is stronger) but concentrated in the recent data-rich
  regime. (2) Funding P&L unmodeled for alts (no data); MN nets funding across legs but residual basis
  risk exists. (3) Weekly turnover ~141%/rebal — needs the 43 to stay liquid (they are). (4) Survivorship:
  MN L/S is far more robust than long-only, but dead-coin absence still slightly flatters the SHORT leg
  (delisted coins that went to zero would have been profitable shorts we can't see — this biases AGAINST
  us, i.e. real short-leg edge may be understated, so the caveat is conservative here).
- VERDICT: PASSES the campaign gate — beats EW AND random-portfolio net-of-cost (through taker),
  market-neutral, BOTH IS+OOS, n huge, survivorship-handled. FIRST clean crypto survivor across all 4
  campaigns. Deploy-candidate pending forward paper + a live funding-cost model for the alt legs.

## Idea 17: Cross-sectional SHORT-TERM REVERSAL (buy losers) — NULL (momentum dominates)
lb 1/3/7d, rebal 1/3/7: negative or ~0 in essentially every cell IS and OOS (e.g. lb1 rb1 IS/OOS SR -0.53/-0.53).
The 1-7d cross-section has MOMENTUM, not reversal — consistent with the momentum survivor. NULL.

## Idea 18: Cross-sectional LOW-VOL (long low-vol / short high-vol) — NULL
lb 30/60d vol rank: IS SR -0.70..-0.86 (t to -2.1), OOS ~0. Crypto pays a HIGH-vol premium (opposite of
equities' low-vol anomaly) IS; nothing OOS. NULL.

===========================================================================
# CAMPAIGN 4 SUMMARY (2026-07-04) — the crypto universe-expansion avenue HAS something
Tested cross-sectional momentum / reversal / low-vol + stat-arb pairs across 43 PIT perps, market-neutral,
EW + random-portfolio benchmarks, IS/OOS, honest cost (through taker), survivorship-handled.
- ⭐ SURVIVOR: MARKET-NEUTRAL CROSS-SECTIONAL MOMENTUM (weekly winners-minus-losers, lb~7-10d skip~7d).
  OOS Sharpe 1.27-1.35 (t~2.0-2.1), survives taker, beats EW (which is NEGATIVE OOS) and random-portfolio
  (pctile 100 OOS). IS marginal (t~1.4) & OOS-concentrated, but genuine market-neutral alpha. First clean
  crypto edge in the whole program.
- NULLS: short-term reversal (momentum dominates), low-vol (crypto has a high-vol premium), pairs
  cointegration (OOS SR 0.50 t0.80, doesn't persist).
- Answer to the sponsor's question: YES, the last crypto avenue (cross-sectional across many assets) has
  a real edge — but it's momentum, not stat-arb, and it needs the wide universe (invisible with BTC/ETH only).

===========================================================================
# CAMPAIGN 5 (2026-07-04) — DIAGNOSIS of MN momentum 2026 inversion (full: REGIME-DIAGNOSIS.md)
Q: is 2026 SR −1.79 a temporary crash or structural death? VERDICT: TEMPORARY/CYCLICAL (dispersion compression).
- Q1 recurring: crashes of −24%(2020), −19%(2021), −38%(2021-24), −25%(2026 ongoing). 2026 within envelope; rolling-90d SR −4.7 ≈ 2021-12's −4.25.
- Q2 mechanism = DISPERSION not Daniel-Moskowitz: momentum STRONGER on rebounds (+30% vs +16%); scales with XS dispersion (Q5-high +47% SR1.04 vs Q2 −4%). Market-DD-from-peak is dead (alts permanently −57..−81% ATH).
- Q3 cyclical: 2026 is low-dispersion (272bps, pctile 34) + low-vol (64%); 2024-25 were BEST years (SR 1.89/1.94) right before → peak-then-crash = cyclical, not decay. Caveat: 2026 live/unfinished, recovery unproven.
- Q4 pre-reg gate: PRIMARY vol-scaling (TARGET=0.5) FAILS — 2026 exposure MAXES to 1.5x because crash is LOW-vol (vol-scaling designed for high-vol equity crashes; wrong tool). SECONDARY dispersion gate HELPS: OOS SR 1.27→1.62, 2026 −1.79→−0.80, 2024 1.89→2.51, band-robust; but doesn't fully rescue + adds DoF.
- BUILD verdict: real episodic momentum premium (SR ~1.9 high-disp / ~−1.8 low-disp, mean-reverting); NOT dead; size by dispersion (not vol); expect long negative stretches; forward-paper through a dispersion recovery.

===========================================================================
# MONITOR DELIVERABLE (2026-07-04) — xsmom_monitor.py
Standalone, idempotent weekly monitor of the MN XS-momentum edge + dispersion-regime ALERT.
Reads 43-perp 1d data (PIT), computes weekly MN winners-minus-losers book + trailing-30d
cross-sectional dispersion + its pctile vs trailing 365d; regime LOW/HIGH (below/above median);
dispersion-gated sizing (half when LOW); paper P&L from BASELINE 2026-01-01 (maker 1.5bps +
0.5bps/day funding proxy). Appends xsmom_monitor_log.csv, prints STATUS line. ALERT on LOW->HIGH.
FIRST RUN (data thru 2026-07-02): STATUS regime=HIGH disp_pctile=88 cum_pnl=+3.3% alert=NO.
NOTABLE — LIVE CONFIRMATION OF THE CYCLICAL THESIS: dispersion was LOW Jan-Apr 2026 (paper cum dipped
to -4.2%), then RECOVERED to HIGH from ~2026-05-07 (LOW->HIGH turn), after which momentum revived and
paper P&L climbed to +6.8% peak (the +5.9% week of 06-04 hit dispersion pctile 99.7), now +3.3%.
The 2026 low-dispersion crash appears to have ALREADY turned — dispersion is back in the high regime.
Caveat: median-crossing alert whipsawed 3x around the boundary in Jan-Feb (a hysteresis buffer would
reduce false turns); the decisive sustained recovery is May 2026. Weekly cron re-run recommended.

## MONITOR UPDATE (2026-07-04) — hysteresis buffer added
Replaced the raw median-crossing alert with a STATEFUL percentile-band hysteresis: enter HIGH only when
dispersion pctile >= 70 for >= 2 consecutive weekly marks; drop to LOW only when pctile <= 30 for >= 2
consecutive marks; the 30-70 band holds the prior regime. Round thresholds (70/30), not tuned to the
data. Result: the 3 Jan-Feb boundary whipsaw alerts are ELIMINATED (the Jan pop hit pctile 73.5 only
once, never 2 consecutive >=70), and the decisive May recovery still fires ONE alert on 2026-05-21
(80.1->80.3). Log now contains exactly 1 alert (was 3). Cost: real turn confirmed ~2 weeks later than a
raw crossing (honest lag). STATUS/log schema/idempotency unchanged -> cron-ready.
Current STATUS: regime=HIGH disp_pctile=88 cum_pnl=+2.2% alert=NO.

===========================================================================
# RECONCILIATION with QA (2026-07-04) — MN xsec-momentum: forking-paths audit
QA is largely RIGHT. Straight answer: the tradeable HEADLINE (OOS SR 1.27) is mostly a best-of-grid +
daily-t artifact that does NOT survive multiple-testing. Underneath there IS a real but MODEST,
economically-coherent short-horizon gradient. Net: closer to (ii) forking-paths for the deployable claim,
with a small genuine (i) effect underneath. Revised forward Sharpe ~0.4-0.7 (high-disp), not 1.3.

(a) MY "11/12 CELLS" WAS A CORRELATED NEIGHBORHOOD, not independent robustness. It was lb∈{5,7,10,14} ×
    skip∈{3,7,10} at rebal=7 — a TIGHT cluster around the winner (7,7). Adjacent lb/skip cells are
    highly autocorrelated, so their co-positivity is autocorrelation around the winner, NOT evidence
    against forking-paths. I overstated it. QA correct.

(b) HONEST BROAD GRID (lb∈{5,7,10,14,21,30,60,90} × skip∈{0,3,7} × rebal∈{7,30} = 48 mom cells),
    WEEKLY (non-overlapping) returns for honest t-stats:
    - Winner (7,7,7) on WEEKLY returns = SR 1.08, t=1.72 — NOT the daily SR 1.27/t=2.01 I reported.
      Daily-return t OVERSTATED significance (within-holding-week autocorrelation). Even single-config
      p=0.085 (>0.05).
    - Best cell overall = (10,7,7) SR 1.23 t=1.96 (p≈0.05 single-config).
    - Grid: OOS_SR>0 in 32/48, but mean OOS_SR=0.20, only 7/48 >0.7 (all in short-lb corner).
    - MULTIPLE-TESTING: honest N=144 configs (48 grid × 3 modes mom/rev/lowvol). Bonferroni p=1.00.
      Deflated-Sharpe: expected best-of-N SR under null = 1.29 > winner 1.08 -> DOES NOT SURVIVE.
    => The headline Sharpe is NOT statistically significant after honest correction. QA correct.

(c) YES the edge is concentrated in the SHORT-lookback corner — but as a MONOTONE GRADIENT, not a lone
    spike: mean OOS_SR by lb = {5:0.30, 7:0.65, 10:0.64, 14:0.52, 21:0.03, 30:0.05, 60:-0.07, 90:-0.51}.
    Spearman(lb, OOS_SR) = -0.83. Short-lb (5-14) cells: mean 0.52, 96% positive; long-lb (21-90): mean
    -0.12, 38% positive, lb90 reliably NEGATIVE. (Group t's inflated by cell-correlation — treat as
    DIRECTIONAL, not t=7.) This gradient across the whole short region is more than a lucky corner:
    ECONOMIC reason — crypto has short-horizon (days-2wk) cross-sectional CONTINUATION (retail
    momentum-chasing, narrative/sector rotation) but longer-horizon (1-3mo) REVERSAL (overextension
    corrects) = the negative lb90. Coherent sign flip. So a REAL short-horizon tendency exists; its
    tradeable magnitude is just far below the headline (honest OOS weekly SR ~0.5, regime-dependent).

(d) 2026 — QA's "systematic reversal" and my "low-dispersion crash" are the SAME thing, not a conflict.
    When cross-sectional dispersion compresses (2026), short-horizon momentum has no spread to harvest
    and the ever-present short-horizon reversal component dominates -> BROAD systematic negatives (45%
    winrate, mostly-negative months) — exactly QA's finding, and NOT tail-day-driven (consistent).
    So QA's within-2026 read is correct AND consistent with my mechanism. WHERE I OVER-CLAIMED: "will
    revive to SR ~1.9." Given the headline is inflated, I DOWNGRADE the revival expectation. The forward
    monitor did show dispersion recovery + positive paper P&L in May-Jul 2026, mild real-time support for
    regime-dependence, but it's a short window and the true effect size is modest. Honest read: the edge
    likely revives WEAKLY (modest SR) when dispersion returns, not strongly. "Cyclical" is right about the
    MECHANISM; "steady decay" is right that 2026 is systematic (not a few bad days). Both fit.

## REVISED VERDICT
- The XS-momentum candidate is DEMOTED from "survivor" to "weak, regime-dependent, structurally-plausible
  short-horizon tendency." The SR~1.3 headline is not real (best-of-grid + daily-t inflation; fails
  Bonferroni & deflated-Sharpe over N=144).
- Realistic forward expectation: short-horizon (~7-10d) MN XS-momentum, OOS Sharpe ~0.4-0.7 in
  HIGH-dispersion regimes, ~0 to negative in LOW-dispersion, wide uncertainty. NOT worth building/
  capitalizing on the inflated headline; the short-horizon gradient is real enough to keep the (cheap,
  already-built) dispersion monitor running and re-evaluate ONLY if a dispersion-conditioned forward
  paper independently shows a modest positive over a full high-dispersion window. Do not deploy on
  current evidence.

===========================================================================
# CAMPAIGN 6 (2026-07-04) — DIVERSIFIED CRYPTO TSMOM BASKET (f21_tsmom_basket.py)
Pre-registered BEFORE running: TSMOM-PREREG.md (7 signals x 2 rebal = the whole grid; headline =
a-priori 7-signal ENSEMBLE long/flat, inverse-vol, weekly — chosen by design, NOT best cell).
Universe: 43 binance daily series, PIT-eligible after first real bar + warmup. Costs 5.5bps/turnover.
Funding: BTC/ETH REAL binance series (material: longs paid ~11.7%/14.1%/yr avg 2019-26); alts have
NO funding data -> headline carries a committed 10%/yr drag on alt gross (conservative deployable est).
Window 2020-01-01..2026-07-03, IS/OOS split 2024-07-01.

DATA CAVEATS (stated up front): (1) several majors' history is BACKFILL-TRUNCATED, not listing
(ETH from 2024-06, SOL/XRP/NEAR/AAVE/JTO/WLD/ZEC from 2025-01) — early panel is old-alts-heavy,
missing ETH/SOL; conservative (no look-ahead) but unrepresentative. (2) SURVIVORSHIP: the 43 are
today's survivors; LUNA/FTT-class 2021-22 blowups are ABSENT — this matters below.

## HEADLINE (ensemble L/F wk, 10%/yr alt drag, BTC/ETH real funding)
SR 1.01 (weekly-return cross-check 0.94), CAGR 42%, vol 44.8%, maxDD -47.8%, turnover 47x/yr,
avg gross 0.39 (range 0..1). IS_SR 1.30 / OOS_SR 0.06. Sensitivity: no-alt-funding SR 1.09,
5%/yr drag 1.05 — funding does not kill it.
Benchmarks (same costs/funding): invvol-hold SR 0.79 maxDD -84.9% (OOS -0.21); EW-hold 0.83 -83.0%;
BTC hold 0.86 -76.6% (0.66 with funding); BTC SMA200 overlay (#014 repro) SR 0.72 maxDD -18.6% OOS 0.07.

## GRID (robustness, N=28 incl L/S; multiple-testing context)
All 14 long/flat cells SR>0: mean 0.96, median 0.91, min 0.55 (TSMOM180 dy), max 1.39 (MA50 wk);
E[max SR | null, N=28, T=6.5y] = 0.80 — grid MEAN exceeds the null-max expectation and 100% of cells
positive => the trend family on crypto is not a lucky cell. 10/14 cells beat invvol-hold (0.79).
Clear gradient: FASTER signals dominate (MA50 1.39/1.25, DON55/20 1.32/1.20) vs slower (MA200
0.83/0.63, TSMOM180 0.75/0.55) — consistent with campaign-5's short-horizon-continuation gradient.
LONG/SHORT (secondary; shorts get 0 funding credit): ensemble 0.74 < L/F 1.01, grid mean 0.67 < 0.96.
Shorting SUBTRACTS value full-period (helped only in 2025-26 OOS: L/S OOS 0.46) and is the
survivorship-fragile side. Long/flat is the honest deployable version.

## PER-YEAR / REGIME (ensemble, 10% drag)  [vs invvol-hold | BTC hold]
2020 +71% (DD-36) [+252 | +302]; 2021 +398% (DD-43) [+739 | +60]; 2022 -24% DD-25 [-75 | -64];
2023 +61% [+149 | +156]; 2024 +29% [+36 | +121]; 2025 -22% DD-30 [-59 | -6]; 2026H1 -6% [-29 | -29].
COVID fast-crash window (2020-02-15..04-15): ens -35.4% vs BTC -36.0% — trend did NOT protect in a
days-fast crash (signals lag); it protects in SLOW bears (2022, 2025). Textbook TSMOM profile, shown
honestly: shines in trending years, bleeds in chop, useless against gap-crashes.

## HONESTY CONTROLS THAT WEAKEN THE HEADLINE (post-hoc, labeled)
1. EXPOSURE-MATCHED CONTROL: constant-gross invvol-hold at the ensemble's avg gross (x0.39):
   SR 0.68, maxDD -47.1% — i.e. the ensemble's maxDD (-47.8%) is NO better than just holding 39%
   and cash. The dramatic DD reduction vs full holds (-85%/-77% -> -48%) is MOSTLY LOWER AVERAGE
   EXPOSURE, not timing. At matched VOL (hold x0.54): DD -60.8% vs -47.8% => genuine timing DD
   improvement exists but is ~21% relative, NOT the ≥1/3 the raw comparison suggests. Where timing
   shows instead: CAGR 42% vs 18% at the same maxDD; Sharpe 1.01 vs 0.68 (scale-invariant).
   Alpha regression vs scaled hold: +21.7%/yr, beta 1.08, t=1.94 (iid SE) — borderline, not proof.
2. OOS (2024-07..2026-07): ensemble total -5.8%, SR 0.06, and the FULL-PERIOD WORST DD (-47.8%)
   OCCURRED IN OOS (late-2024 peak -> 2025 trough). Exposure-matched hold OOS DD -45.4%, BTC hold
   -53%/total -0.3%. The last 2 years provide NO evidence of timing alpha — only that the book
   bled less than full holds because it de-exposed (2025: -22% vs invvol -59%).
3. 2021 CONCENTRATION + SURVIVORSHIP INTERACTION: total x9.8, of which x4.98 from 2021 alone.
   Ex-2021: ensemble SR 0.53 vs invvol-hold 0.24 (relative edge over the diversified hold SURVIVES)
   but vs BTC hold 0.84 — ex-2021 you were better off just holding BTC. And 2021 (the driving year)
   is exactly where survivorship flatters most: a real 2021 trend book would have been long the
   LUNA/FTT cohort; LUNA lost ~96% in ~3 days (faster than weekly rebal + trend exit) — both the
   2021 upside and the 2022 "DD control" are survivor-tilted. Unquantifiable with this data store;
   direction of bias is UP.

## VERDICT (straight)
- Is diversified crypto TSMOM a robust risk-adjusted improvement over holding? PARTIALLY, WEAKER
  THAN THE RAW NUMBERS. Real and family-robust (all cells positive, survives 10%/yr funding drag +
  costs, relative edge over diversified-hold survives ex-2021): as a WAY TO HOLD crypto beta it
  beats holding the basket (Sharpe 1.01 vs 0.68-0.79 matched, +24%/yr CAGR at equal maxDD). It is
  NOT pure repackaged beta — but it IS beta-timing, corr 0.61 to BTC, with alpha t only 1.94 and
  zero OOS timing alpha in 2024-26, and its best year is survivor-inflated.
- More robust than single-asset SMA200 overlay (#014)? Sharpe higher (1.01 vs 0.72) and it fixes
  single-name dependence, BUT it runs 45% vol with a -48% drawdown REALIZED IN OOS — it is a
  higher-octane, less proven claim than #014's modest reliable one. Not a clean upgrade.
- Long/short? No. Worse full-period, survivorship-fragile, funding-unmodeled. Long/flat only.
- PRE-REG RULE: passes the LETTER ((a) DD -48% vs -85%/-77% ≥1/3; (b) SR 1.01 ≥ 0.79, OOS 0.06 > 0)
  — but the rule was mis-specified: it compared DD against FULL-exposure holds, and the
  exposure-matched control + 2021-survivorship finding gut the spirit of claim (a), while OOS 0.06
  is statistically zero (2y, SE≈0.5). I will not launder a weak result through a loophole.
- RECOMMENDATION: NOT QA-gate yet. DOWNGRADE to FORWARD-PAPER FIRST: run the ensemble L/F weekly
  book as a paper monitor (cheap, deployable mechanics already exist; forward data is immune to
  survivorship and backfill truncation). Re-propose for QA-gate only if forward-paper shows the
  matched-exposure Sharpe gap persisting over a meaningful window (≥2 quarters incl. one trending
  leg). The honest claim if it ever ships: "vol-scaled trend-timed basket beta — better Sharpe and
  faster de-risking than holding, NOT a drawdown-proof product (it held -48% in 2024-25, and fast
  crashes go through it)."
