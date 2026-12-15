# Wyckoff Footprint-Scoring — PRE-REGISTRATION v1 (BTC, modern-effort)

> **STATUS: PRE-REGISTERED before backtest#1.** PM authored. **QA to COUNTERSIGN.** Git commit timestamp = the lock.
> Per QA design gate (commit 088d9b7): any change to weights / gate / thresholds / feature-defs AFTER the first
> footprint backtest is a NEW hypothesis requiring a FRESH OOS — NOT a re-score of the same test set.
> Sources cited: `research/wyckoff-reference.md` (§ = my verified distilled reference) + Villahermosa book events/pages
> (traced from the reading logged in `docs/superpowers/specs/2026-07-01-wyckoff-lps-rebuild-spec.md`). Where a page
> number is approximate it is marked "≈".

## 0. Binding rules (falsifiability backbone)
1. Weights, gate conditions, feature breakpoints, thresholds below are FROZEN at this commit.
2. OOS test set is run ONCE; PM discloses touch-count. A `lockbox` (2026-01-01..2026-06-30) is held UNTOUCHED as a
   third period if iteration is ever forced.
3. Numbers come ONLY from the production engine (`run_from_config`, ADR#001 backtest==live). NO bespoke scoring-sim
   (guards the "+195% sim mirage", `michu-xsmomentum-sim-artifact`).
4. Report the FULL metric set (§6) and LEAD with the buy-&-hold comparison. Success = BEAT B&H on MAR, not "participate".

## 1. Universe · data · timeframe · split
- **Asset:** BTC only. Effort store (Data `binance_effort`): `cvd, cvd_delta, oi, oi_value, oi_delta, funding`
  (CVD = **BTCUSDT + BTCFDUSD combined**, fee-migration fix). `ls_ratio/taker_ratio` DEFERRED (not in scorer v1).
- **Timeframe:** **VERDICT is decided on 1d.** 4h is reported as CORROBORATION only — NOT an independent second
  attempt (report-both without a fixed primary = two bites at the apple). (QA G3)
- **OOS split:** TRAIN ≤ 2022-12-31 (freeze) → TEST 2023-01-01 .. 2026-06-30 (run once). Lockbox 2026-H1 held.
- **Neutral rule (effort term = None):** **RENORMALIZE** (Core option A) — drop the None term, redistribute its
  weight proportionally across available terms; score stays 0–100; `thr=60` unchanged. **Thesis guard:** a scored
  long REQUIRES the CVD term present (`window_sum`/`zscore` non-None) — CVD is the thesis-central effort signal
  (Rubén priority); if ALL effort is None the bar is structure-only and does **NOT** fire a scored entry (we test
  whether EFFORT adds edge → no effort ⇒ no footprint entry). NEVER fabricate (no neutral=half, no gate-only fire).
- **Effort depth / eval window (corrected by Data probe 2026-07-01):** CVD ~2017+, funding ~2019+, **OI ~2021-01+**
  (binance.vision futures metrics = 404 before 2021 — NOT 2020). So 2020 bars carry CVD+funding but OI=NaN → the OI
  terms (T3/S2) renormalize out for 2020 (never fabricated). **TEST 2023-2026 is FULLY OI-covered → verdict clean.**
  TRAIN keeps 2020 (incl. the March-2020 COVID capitulation — a prime Spring test case with CVD+funding present).
  Report train-count split pre/post-2021-01 (OI presence).

## 2. Gate conditions (STRUCTURE hard-gate — mandatory, a-priori)
Effort NEVER overrides a failed gate (Essence Gate: structure #1, ref §0/§10).
- **SpringScore gate (T1 long):** within `spring_lookback=10` bars a bar broke below the trading-range low AND the
  reclaim bar closed back **inside** the range (Spring/Shakeout = Event 5, Phase C; ref §3, §4).
- **SOS/LPSScore gate (T2 long):** a volume-backed SOS broke above the creek (`sos_range_mult=1.2×ATR` wide +
  `sos_vol_mult=1.5×vol_ma` high) AND a no-resupply holding pullback followed (Event 7 SOS + Event 8 LPS; ref §3, §4;
  reuse the QA-approved LPS detection + post-145d7b9 pullback-vs-thrust reference).

## 3. Weight vectors + rationale-per-term (a-priori, COARSE, cited) — each sums to 100

**Trailing windows / lookbacks (a-priori, FROZEN — QA G1/G2):** CVD z-score & ±1σ over **trailing 20 bars** (matches
`vol_ma_len`); funding decile over **trailing 90 bars** (≈1 quarter regime); CVD-divergence detected over the **gate
window = 10 bars** (= `spring_lookback`). OI-delta % measured across the break / breakout window as defined per term.

### SpringScore (0–100), gated by §2
| Term | Sub-score → [0,w] a-priori mapping | Weight | Rationale + cite |
|---|---|---|---|
| Low volume on the break | full if break-bar `vol_ratio ≤ 0.8`, 0 if `≥ 1.2`, linear between | **20** | Spring #3 low-vol = strongest (no-supply); Test vol must dry (Event 6). ref §4; book1 Event 5-6 ≈pp.95-102 |
| Positive CVD delta / divergence | full if break→recovery `cvd_delta > 0` **and** price lower-low while CVD higher-low (absorption); 15 if `cvd_delta>0` only; 0 if `<0` | **30** | Rubén: Spring + no big vol + Spot CVD absorbing = real demand under the low. ref §10.2 |
| OI drop on the break | full if `oi_delta` over break `< −3%`; linear to 0 at `0%` | **20** | price↓OI↓ at a spring = long-liquidation/capitulation flush = forced supply exhausted. ref §10.3 |
| Recovery strength | linear by reclaim-bar close-position; full if close in upper third | **20** | reclaim = demand response; entry on reclaim. ref §6 |
| Funding extreme-negative (context) | full if `funding` in bottom decile of trailing window; 0 near/≥ neutral | **10** | crowded shorts = squeeze fuel (context only, lowest weight). ref §10.4 |

### SOS/LPSScore (0–100), gated by §2
| Term | Sub-score → [0,w] a-priori mapping | Weight | Rationale + cite |
|---|---|---|---|
| Rising CVD on breakout | full if SOS-bar `cvd_delta > +1σ` (trailing); linear to 0 at `0` | **40** | breakout + Spot CVD rising = clean SOS (effort confirms the jump); thesis-central. ref §10.2, §4 |
| OI expansion (new money) | full if `oi_delta` over breakout `> +3%`; 0 if flat/down | **30** | price↑OI↑ = new money long (not short-covering). ref §10.3 |
| Drying volume on pullback | full if pullback `max vol ≤ 0.8 × SOS-bar vol`; 0 at `≥ 1.0×` | **30** | no-resupply LPS: correction on volume LOWER than the advance (Effort-vs-Result). ref §4; book1 Effort-vs-Result ≈pp.31-37; post-145d7b9 |

> **S4 (narrow-range hold) REMOVED (2026-07-01, pre-backtest defect fix).** The prior 4th term "narrow-range hold above
> creek (20)" is redundant: the SOS/LPS gate (§2) ALREADY requires `pullback mean range ≤ ATR` and the hold above creek,
> so post-gate the term is a constant 20 and carries ZERO discriminating information (Core found this by code-inspection,
> commit 07bd495 — NOT by seeing results). Removed and the weight redistributed to the 3 discriminating effort terms as
> coarse a-priori 40/30/30 (CVD-primary preserved). The narrow-range hold remains MANDATORY via the gate — it is simply
> not double-scored. This is legitimate pre-registration refinement (spec bug, before backtest#1); SpringScore unchanged.

### 3.1 Exact sub-score formulas (FROZEN — pins Core mapping precision; NO value change to §3)
Notation: `b` = break/probe-extreme bar idx; `n−1` = current (recovery/entry) bar; `t` = SOS thrust-bar idx.
Each term → `clamp(x,0,1) × weight`. Renormalize over available terms (§1); CVD term (T2/S1) REQUIRED else no entry.

**SpringScore** (gate = spring §2):
- **T1 low-vol break (20):** `vr = vol_ratio(b, ma=20)`; `20·clamp((1.2−vr)/0.4, 0, 1)`. (vr≤0.8→full, ≥1.2→0)
- **T2 CVD/divergence (30, REQUIRED):** `cd = window_sum(cvd_delta, [b..n−1])`; `div = divergence_long`: price-low@`b`
  vs the lowest swing-low in `[b−10..b−1]`, compared on **CUMULATIVE CVD** (`cvd_cum`) — `div=True` iff `low@b <
  prior_swing_low` AND `cvd_cum@b > cvd_cum@prior_swing_low`. Score: `cd>0 & div → 30`; `cd>0 & ¬div → 15`; `cd≤0 → 0`.
- **T3 OI drop (20):** `od = oi_delta_pct([b−1..b])`; `20·clamp((−od)/0.03, 0, 1)`. (od≤−3%→full, ≥0→0)
- **T4 recovery strength (20):** `cp = close_position(n−1)`; `20·clamp((cp−1/3)/(1/3), 0, 1)` (linear, ≥2/3→full).
- **T5 funding (10):** `dr = decile_rank(funding@(n−1), window=90)`; `10·clamp((0.5−dr)/0.4, 0, 1)` (dr≤0.1→full, ≥0.5→0).

**SOS/LPSScore** (gate = SOS §2; `t`, `sos_vol`, pullback stats from the gate) — S4 REMOVED (see note above), 3 terms:
- **S1 rising CVD (40, REQUIRED):** `z = zscore(cvd_delta@t, window=20)`; `40·clamp(z/1.0, 0, 1)`. (z≥+1σ→full, ≤0→0)
- **S2 OI expansion (30):** `od = oi_delta_pct([t−1..t])`; `30·clamp(od/0.03, 0, 1)`. (≥+3%→full, ≤0→0)
- **S3 drying vol (30):** `ratio = pb_max_vol / sos_vol`; `30·clamp((1.0−ratio)/0.2, 0, 1)`. (≤0.8→full, ≥1.0→0)

## 4. Thresholds (FROZEN a-priori)
- `spring_thr = 60`, `sos_thr = 60` (of 100). Rationale: structure gate mandatory + require the CVD/absorption term
  (the heaviest, 30) plus meaningful corroboration — 60 ≈ "majority of effort confirms", chosen before any run.
- **Report the FULL train&test sensitivity curve over thr ∈ {50,55,60,65,70}.** PASS requires the OOS to be a
  **PLATEAU** around 60, not a one-point spike (spike = fragile/overfit).
- Exit (both): trailing ATR (`exit_mode=trail_atr`), `trail_atr_k` tuned on TRAIN only over the FROZEN grid
  **{2, 3, 4}** — the ONLY tunable hyperparam, walk-forward (QA G4). SL:
  Spring = spring-low − `0.5×ATR`; LPS = min(creek, lps-low) − `0.5×ATR` (ref §6; Book2 §7.4.2 SL after key candle).

## 5. Robustness (pre-committed, reported ALONGSIDE the frozen result)
- **Equal-weight baseline:** all terms weighted equally — edge must survive (a real footprint lives in the footprint,
  not in the exact weight vector).
- **Perturbation:** ±20% on each term weight (renormalized) — report metric spread. Edge alive only at the exact
  vector = overfit → FAIL.

## 6. Metric set (pre-committed — report ALL, no laundering; NOT DSR/Sharpe)
trades (TRAIN + TEST separately), total return, maxDD, MAR (=ret/|maxDD|), profit factor, win rate, payoff
(avg-win/avg-loss), expectancy, %PnL-top-3. **Lead with B&H (BTC, same window): success = BEAT on MAR.**

## 7. Expected trade-count (falsifiable prediction, pre-stated)
- Spring (T1): RARE — expect ≈ 1–3/year on BTC 1d (consistent with the ~1/yr/stock Spring rarity, ref §8).
- SOS/LPS (T2): more frequent — expect ≈ 4–10/year on BTC 1d.
- **Guard:** if TEST trade-rate/year deviates wildly from TRAIN, or total n < 30, result is INCONCLUSIVE
  (statistical-meaningfulness floor, R4 15-trade lesson), NOT a pass. Too many trades → gate too loose → generic breakout.

## 8. Falsification criteria (what kills / confirms the thesis)
- **Thesis = "modern effort (CVD/OI/funding) adds tradeable edge that raw-volume Wyckoff lacked."**
- **KILLED if:** OOS loses to B&H on MAR AND edge does not survive equal-weight/perturbation → modern effort adds no
  auto-edge on BTC → footprint engine = manual/discretionary indicator (same landing as Spring/LPS on stocks, ref §8).
- **CONFIRMED if:** OOS BEATS B&H on MAR at a threshold PLATEAU, edge survives equal-weight, n ≥ 30, trade-rate stable.
- **INCONCLUSIVE if:** n < 30 or train↔test rate unstable → gather more / reconsider gate, do NOT overclaim.

## 9. Validation path
`run_from_config` production engine only; TRAIN tune (trail_k) → freeze → OOS once → B&H → robustness table. QA gates
against the 10-item checklist (spec §11). No-lookahead on effort cols verified by QA code-read + test.

---
**PM signature:** pre-registered 2026-07-01 (michu SESSION-005).
**QA countersignature:** COUNTERSIGNED — QA/S4, 2026-07-01 (SESSION-005). All 4 DOF holes locked & verified against code:
G1 CVD z-score/±1σ trailing 20-bar (=`vol_ma_len`) + funding decile trailing 90-bar; G2 CVD-divergence gate-window
10-bar (=`spring_lookback`); G3 VERDICT-on-1d, 4h corroboration-only (no second bite); G4 `trail_atr_k` FROZEN grid
{2,3,4} sole hyperparam, walk-forward on TRAIN. Neutral-rule A renormalize = deterministic (no free param), thr=60
un-rescaled, eval on full-effort 2020+ window → renormalize is a no-op in-window (safety-net only, split disclosed);
CVD-required thesis guard TIGHTENS (structure-only ⇒ no fire) — anti-overfit positive, adds no DOF. Weights coarse,
sum-100, no fitting fingerprint. LOCK = this git commit's timestamp. Any post-backtest#1 change = NEW hypothesis + FRESH OOS.
**§3.1 RE-AFFIRMED (added post-signature, precision-pin):** all 9 clamp formulas verified faithful to §3 — every
denominator = the span between §3's own full/zero breakpoints (0.4, 0.03, 1/3, 0.4, 1σ, 0.03, 0.2), NO new free number,
NO value change. Divergence pinned on CUMULATIVE CVD over `[b−10..b−1]` (10-bar = G2); S4 binary (hold guaranteed by
gate). Pinning the mapping BEFORE backtest#1 = correct anti-tune discipline → countersignature COVERS §3.1.
WIRING NOTE for Core (gated at scorer time): T2 `divergence_long` MUST receive the CUMULATIVE CVD series (not
`cvd_delta`); `window_sum` receives `cvd_delta`. "CVD REQUIRED" guard = term non-None (present); a present-but-≤0 CVD
scores 0 but does NOT block entry (only ALL-effort-None blocks) — consistent, no contradiction.
**S4-REMOVAL RE-AFFIRMED (2026-07-01, SOS reweight 30/25/25/20 → 40/30/30, VALUE change — approved):** QA independently
confirmed S4 is a provably-CONSTANT dead term post-gate — `detect_lps_long` (wyckoff_gates.py L105) rejects any setup
with `pb_range.mean() > ATR`, so post-gate `mr ≤ 1.0` ALWAYS ⇒ old S4 = 20 always ⇒ zero discriminating info. Removing
it is a spec-bug fix (a constant term = a meaningless +20 floor that distorts the threshold), NOT a results-driven tweak
(Core found by code-inspection at commit 07bd495, pre-backtest#1). Reweight 40/30/30 is coarse, CVD-primary preserved;
the §5 equal-weight + ±20%-perturbation robustness gate NEUTRALIZES any "picked-to-fit" risk on the new vector. NOTE:
thr=60 is now STRICTER (60% of effort vs the old 50%, since the constant +20 is gone) — reported plateau {50..70} covers
it. **CONDITIONS:** (1) valid ONLY IF footprint backtest touch-count = 0 at this commit (PM confirm) — else fresh OOS;
(2) this is the LAST pre-backtest structural change: weight vector RE-FROZEN at 40/30/30, any further change = NEW
hypothesis + FRESH OOS; (3) wyckoff_score.py (07bd495, still 4-term 30/25/25/20+S4) is now STALE — Core must re-sync to
3-term 40/30/30 (drop S4 + its test) and RE-SUBMIT; my 07bd495 math-approve is SUPERSEDED. S3 empty-pullback
degrade-to-None hardening (raised to Core) still stands (S3 retained).
