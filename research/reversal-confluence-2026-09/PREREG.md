# PREREG — reversal-confluence-2026-09 (Tier-1 / STAGE-1)

**Status: FROZEN.** Nothing below may change after `PREREG.sha256` is written. Any deviation
forced by reality goes in `DISCLOSURES.md`, never here.

- Campaign: `research/reversal-confluence-2026-09/`
- Researcher: Alpha Researcher subagent (Opus 5), 2026-09-08
- Gate ladder: G0 (this doc) → G1/G2 in `harness.py` → FINDINGS + kill-type.
- Vehicle: directional intraday/swing perp book (long AND short), single position per cell.

---

## 1. HYPOTHESIS (owner's, verbatim structure)

A 50-signal reversal checklist scored by confluence:

- **+3** CHoCH/MSS · H&S / inverse H&S · confirmed double top/bottom · liquidity sweep ·
  clear RSI/MACD divergence
- **+2** engulfing · pin bar · volume spike · false breakout · break+retest EMA20/50 ·
  stochastic divergence · OBV divergence
- **+1** RSI OS/OB · doji · hammer/shooting star · MA crossover · supertrend flip ·
  Fibonacci rejection
- **+1** price at a support/resistance zone

Claim: **total ≥ ~14 = "setup đảo chiều đáng chú ý"; ≤ 2 = noise.**
Secondary claim (sequential filter): **zone → sweep → divergence → rejection candle →
CHoCH/MSS → retest → entry**.

**What is actually under test.** Every individual component is already a corpse on crypto
(see §3). This campaign tests ONLY the *interaction*: is the SUM non-linear enough to
create information that the parts do not have? Prior: **LOW**.

## 2. MECHANISM (Foundation Analyst field — required before any run)

The only honest mechanism by which confluence could work where components do not is
**measurement-error averaging**: each detector is a noisy read of one latent state
("exhaustion / trapped participants"). If detector errors are partly independent and the
latent state genuinely predicts returns, a sum of 50 noisy reads identifies the state with
higher precision than any single read, even at per-detector SNR ≈ 0.

That mechanism has two hard prerequisites, both testable here:
1. **Errors must be partly independent.** They likely are NOT: most of the 50 read the same
   wick/body of the same bar or the same oscillator on the same 14-bar window. If the
   effective rank of the detector matrix is ~3–5, the "50-signal" score is a 3–5 dimensional
   variable dressed up as 50 → averaging buys nothing. → measured (§8f).
2. **The latent state must predict.** 11 mechanical-PA corpses + the 2026-07-21 RSI-divergence
   kill say it does not, on this asset class, at these horizons.

Counter-mechanism (the failure this campaign expects): a high score mechanically co-occurs
with **large recent range / high realised vol**, a known non-predictor of direction. That
makes the score a volatility proxy → kill-type 4 under the G2g price-baseline control.

## 3. GRAVEYARD-CHECK (mandatory)

| Corpse | Kill-type | Why this campaign is not a repeat |
|---|---|---|
| Mechanical PA ×11 (Brooks, Volman, Wyckoff 15m) — `priceaction-fable/REPORT.md` | 1 | Those tested **single** setups. Untested: the sum. |
| RSI divergence — `team/sessions/2026-07-21-rsi-divergence-kill.md` (7/8 cells gross PF < 1) | 1 | Same: a single detector. Here it is one of 50 and worth +3. |
| liquidity_sweep KILLED BTC15m (`TAGS` in `hlbot/signals/models.py`) | 1 | ditto |
| candlestick_reversal PARKED (maker-dependent tiny edge) | 2 | ditto; its maker-mirage lesson is why the maker leg here is a BRACKET (§6). |
| Compression-breakout TS | 1 | breakout, not reversal; but same "gate selects the WORSE bars" signature to watch for. |
| Flush-reversal BTC 4h | 4 | closest precedent: reversal-after-flush died to a 2-bar price-continuation control reproducing 99–187% of the gap. → G2g is mandatory here (§8c). |
| CVD effort-result | 1+4 | "divergence at the top gives OUTperformance" (extremes continue) → the monotonicity test below is signed, and a REVERSED monotone result is a legitimate finding, not a rescue. |

**Novelty claim:** the confluence/threshold non-linearity and the ordered chain have never
been measured in this lab. That is the entire contribution. If the answer is null, the
contribution is closing the "but you have to COMBINE them" objection permanently.

## 4. UNIVERSE / DATA / SPLIT

- **Symbols:** BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT — Binance **USDⓈ-M perpetual** klines
  (`hlbot/data/binance_loader.fetch_klines`, base `https://fapi.binance.com`).
  *Execution venue is Hyperliquid USDC perps; USDC pairs have ~1y of history, so USDT perps
  are used for price history. Same underlying, same price to within basis. This campaign's
  claim is about signal information, not venue.*
- **Timeframes:** **1h and 4h = PRIMARY.** **15m (BTC/ETH only) = declared SECONDARY** —
  reported, never used to establish a pass.
- **Regime frame:** 1d klines of the same symbol (SMA200 state, reporting only — see §6).
- **Window:** 2020-01-01 → 2026-08-31 UTC (SOL perp starts 2020-09-14, XRP 2020-01-06 —
  each symbol uses its own data start; declared, not backfilled, not simulated).
- **Split (frozen; crypto has no lab-standard split for this vehicle):**
  **TRAIN 2020-01-01 → 2023-12-31 · TEST 2024-01-01 → 2026-08-31**, by *entry bar* timestamp.
  A trade is assigned to the period of its ENTRY bar; trades open at the boundary are kept in
  TRAIN and truncated at 2023-12-31 by the time stop if still open (declared).
- **Halving-band breakdown** (G2c) additionally reported via `alpha_lib.halving_band` /
  `alpha_lib.btc_state` on the entry timestamps.
- **Gap convention:** bars missing from Binance are simply absent; all rolling windows are
  positional (bar-count), never calendar. Declared: no reindexing, no forward-fill.
- **sign(0) convention:** a forward return of exactly 0 counts as sign **0** and is excluded
  from hit-rate numerators and denominators (PREREG-CHECKLIST 5).

## 5. THE 50 DETECTORS (frozen list, weights, and lag)

All are **causal boolean** functions of closed bars only. "Lag" = bars of unavoidable
confirmation delay baked into the detector (pivot-based ones cannot fire before their pivot
is confirmed). Detectors are evaluated **per side** (bull = long-reversal evidence,
bear = short-reversal evidence). Shared parameters: `ATR = atr(h,l,c,14)`,
pivots for structure = `structure.find_swings(left=3, right=3)`, pivots for divergence =
`find_swings(left=5, right=5)` with `min_gap=5, max_gap=60` (identical to
`hlbot/strategies/rsi_divergence.py`).

### Family A — structural, weight **+3** (12)

| id | detector | rule (bull side; bear = mirror) | lag |
|---|---|---|---|
| A01 | CHoCH | prior structure making lower highs+lows; `close[t] >` last confirmed swing high, `close[t-1] ≤` it | 3 |
| A02 | MSS | A01 **and** breaking bar body > 1.0×ATR (displacement) | 3 |
| A03 | inverse H&S / H&S | 3 confirmed swing lows L1,L2,L3 with L2<L1, L2<L3; neckline = max of the 2 intervening swing highs; `close` breaks neckline this bar | 3 |
| A04 | double bottom/top | 2 consecutive confirmed swing lows within 0.5×ATR, ≥5 bars apart; `close` breaks the intervening swing high this bar | 3 |
| A05 | triple bottom/top | 3 consecutive confirmed swing lows within 0.75×ATR; `close` breaks the highest intervening swing high this bar | 3 |
| A06 | liquidity sweep | `low[t] <` last confirmed swing low `≤ close[t]` (`structure.swept_low` semantics) | 3 |
| A07 | RSI(14) divergence | regular divergence at freshly-confirmed pivots (rsi_divergence.py logic, mode="regular") | 5 |
| A08 | MACD-histogram divergence | same pivots, MACD(12,26,9) histogram at pivot bars | 5 |
| A09 | MACD-line divergence | same pivots, MACD(12,26) line at pivot bars | 5 |
| A10 | failed range breakout | `low[t] < min(low[t-20..t-1])` and `close[t] > min(...)` | 0 |
| A11 | Quasimodo | higher-high H2>H1 then lower-low L2<L1, price returns to H1: `low[t] ≤ L1` and `close[t] > L1` (bull uses the low-side mirror) | 3 |
| A12 | Wyckoff spring / upthrust | sweep of the 40-bar range low + volume > 1.5×SMA20(vol) + close back inside the range | 0 |

### Family B — confirmation, weight **+2** (16)

| id | detector | rule (bull) | lag |
|---|---|---|---|
| B01 | engulfing | `candles.bullish_engulfing(body_frac=0.7)` | 0 |
| B02 | pin bar | `candles.bullish_pinbar(0.66, 0.25, 0.10)` | 0 |
| B03 | volume spike | `vol > 1.5×SMA20(vol)` and `close>open` | 0 |
| B04 | volume climax | `vol > 3.0×SMA20(vol)` and close in top 1/3 of the bar range | 0 |
| B05 | PDH/PDL false break | `low[t] < PDL` and `close[t] > PDL` (prior UTC-day low from the 1d frame) | 0 |
| B06 | break+retest EMA20 | close crossed above EMA20 in the last 10 bars; `low[t] ≤ EMA20 < close[t]` | 0 |
| B07 | break+retest EMA50 | same with EMA50 | 0 |
| B08 | stochastic divergence | %K(14,3) at the divergence pivots | 5 |
| B09 | OBV divergence | OBV at the divergence pivots | 5 |
| B10 | Bollinger re-entry | `close[t-1] < lower(20,2)` and `close[t] > lower(20,2)` | 0 |
| B11 | RSI 30 reclaim | `RSI14[t-1] ≤ 30 < RSI14[t]` | 0 |
| B12 | three-bar reversal | 3 consecutive lower closes then `close[t] > high[t-1]` | 0 |
| B13 | key reversal bar | `low[t] = min(low[t-19..t])` and `close[t] > close[t-1]` | 0 |
| B14 | ROC(10) divergence | ROC(10) at the divergence pivots | 5 |
| B15 | VWAP(20) reclaim | `close[t-1] < vwap20[t-1]` and `close[t] > vwap20[t]` | 0 |
| B16 | retest holds after sweep | A06-bull fired in the last 10 bars; `low[t] >` that bar's low and `close[t] > open[t]` | 3 |

### Family C — weak / oscillator, weight **+1** (21)

| id | detector | rule (bull) | lag |
|---|---|---|---|
| C01 | RSI extreme | `RSI14 < 30` | 0 |
| C02 | RSI(2) extreme | `RSI2 < 10` | 0 |
| C03 | doji | `|close−open| ≤ 0.1×range`, range>0 (fires on BOTH sides — direction-agnostic) | 0 |
| C04 | hammer / shooting star | lower wick ≥ 2×body and upper wick ≤ body | 0 |
| C05 | inverted hammer / hanging man | upper wick ≥ 2×body, lower wick ≤ body, prior 3-bar close-trend down | 0 |
| C06 | morning / evening star | `candles.morning_star(small_frac=0.2)` | 0 |
| C07 | harami | prior bar body > 0.5×ATR and red; current body strictly inside it and green | 0 |
| C08 | tweezer bottom/top | `|low[t]−low[t-1]| ≤ 0.1×ATR` and `close[t] > open[t]` | 0 |
| C09 | piercing line / dark cloud | prior red; `open[t] < close[t-1]`; `close[t] >` midpoint of prior body; `close[t] < open[t-1]` | 0 |
| C10 | inside-bar break vs trend | bar t−1 inside bar t−2; `close[t] > high[t-1]`; 5-bar close-trend down | 0 |
| C11 | EMA20×EMA50 cross | EMA20 crosses above EMA50 this bar | 0 |
| C12 | EMA9×EMA21 cross | EMA9 crosses above EMA21 this bar | 0 |
| C13 | Supertrend flip | Supertrend(10, 3.0) flips to up this bar | 0 |
| C14 | Parabolic SAR flip | PSAR(0.02, 0.02, 0.2) flips to up this bar | 0 |
| C15 | Fib 0.618 rejection | last confirmed down-leg (swing high→swing low); `low[t]` within 0.10×leg of the 0.618 retrace **and** `close[t] >` that level | 3 |
| C16 | Fib 0.786 rejection | same at 0.786 | 3 |
| C17 | Bollinger %B extreme | `%B(20,2) < 0` | 0 |
| C18 | Stochastic OS + cross | `%K < 20` and `%K` crosses above `%D` | 0 |
| C19 | CCI(20) reclaim | `CCI[t-1] ≤ −100 < CCI[t]` | 0 |
| C20 | Williams %R reclaim | `%R(14)[t-1] ≤ −80 < %R[t]` | 0 |
| C21 | ADX fade | `ADX14[t-1] > 25`, ADX falling 3 bars, 10-bar close-trend down | 0 |

### Family Z — level context, weight **+1** (1)

| id | detector | rule | lag |
|---|---|---|---|
| Z01 | price at S/R zone | distance from `low[t]` (bull) / `high[t]` (bear) to the nearest **support** (resistance) zone ≤ **0.5×ATR**. Zones = the `hlbot/signals/levels.py` sources — signal-TF fractal pivots k=3 (last 20), PDH/PDL/PDC, PWH/PWL, 00:00 UTC session open, round numbers — clustered at `cluster_atr=0.25`×ATR | 3 |

**Total = 12 + 16 + 21 + 1 = 50 detectors. Max score = 36 + 32 + 21 + 1 = 90.**

### Score

`score_side(t) = Σ w_d · 1[detector d fired on the SAME side on any bar in [t−W+1, t]]`
with **W = 3** bars on the signal TF (frozen). A detector counts once regardless of how many
times it fired inside the window.

**Threshold cross:** `score_side(t) ≥ θ` and `score_side(t−1) < θ`.
If both sides cross on the same bar → **skip** (ambiguous), declared.

### Ordered chain (secondary claim)

Within a lookback of **K = 20** bars, on the SAME side, bar indices non-decreasing:
`Z01 → A06 → (A07|A08|A09|B08|B09|B14) → (B01|B02|C04|C06) → (A01|A02) → (B06|B07|B16 at bar t)`.
Fires on bar `t` when the final (retest) stage is at `t`. Entry as in §6.

## 6. ENTRY / EXIT (frozen, identical across every cell)

- **Entry (taker, honest leg):** next bar's **open** after the trigger bar closes.
  Cost **5.0 bps per side** (10 bps round trip). *7c size declaration: constant is for
  ≤$2k clip on a top-4 perp; HL taker for that size is 4.5 bps, Tier-1 lab constant is
  6.5 bps → 5.0 bps sits between them and is stressed ×1.5 in G2b.*
- **Entry (maker leg, reported never trusted):** limit at the **trigger bar's close**,
  **0 bps**. Per PREREG-CHECKLIST 7i this is run as a **BRACKET**, not a point estimate:
  - *optimistic*: assumed filled at the trigger close;
  - *pessimistic*: filled only if the NEXT bar trades through the limit by ≥ 0.05×ATR
    (`fill_min_penetration` semantics), else the signal is discarded.
  If the lower bracket end ≤ break-even, no maker claim may be made.
- **Exit — variant S (structure, primary):** `hlbot/signals/levels.choose_levels` with
  `LevelConfig(mode="structure")` **defaults**: `sl_buffer_atr=0.35`, `sl_min_atr=1.0`,
  `sl_max_atr=4.0`, `min_rr=1.5`, `tp_min_atr=0.5`, `tp_max_atr=6.0`, `cluster_atr=0.25`,
  `pivot_k_signal=3`, `pivot_k_higher=2`, `n_pivots=20`, `session_open=True`,
  `allow_atr_fallback=False`. A `Rejected` setup is **not traded** (counted and reported).
  Target = **TP1**.
- **Exit — variant A (ATR, sensitivity):** SL = entry ∓ **2.5×ATR14**, TP = **2R**.
- **Time stop:** **48 bars** on the signal TF, exit at that bar's close.
- **Intrabar tie-break:** if a bar's range contains both SL and TP → **SL fills first**
  (conservative), declared.
- **One position at a time** per (cell × symbol × TF); triggers during an open position are
  ignored (not queued), declared.
- **No with-trend gate.** A reversal checklist is counter-trend by construction; the
  production `SignalModel` with-trend gate is deliberately OFF here. SMA200-regime breakdown
  is reported instead.
- **Funding (7d):** the book is directional, so funding is booked as a constant proxy of
  **1.0 bps per 8h** charged to longs / credited to shorts (HL-typical for majors), reported
  as its own column `pf_net_fund`. Max hold 48 bars ⇒ ≤ 6 bps at 1h, ≤ 24 bps at 4h. If the
  verdict is decided on GROSS, funding is explicitly not load-bearing.

## 7. CELLS AND MULTIPLICITY

Primary grid: **TF {1h, 4h} × side {bull-long, bear-short} × θ {6, 8, 10, 14} × exit {S, A}**
= 32 reported cells. Plus **ordered chain** × TF × side × exit = 8. Plus **15m secondary**
(BTC/ETH) × side × θ × exit = 16, declared secondary.
Plus **50 detectors × 2 sides × 2 TF = 200 single-detector rows** — these are a
**REPRODUCTION of the graveyard**, printed for completeness; they are **not new evidence**,
cannot be cited as a candidate, and none may be promoted without a fresh PREREG.

**n_trials, declared both ways (rule 7j):**
- naive cell count = 32 + 8 + 16 + 200 = **256**
- **independent looks** (distinct SIGNAL definition × universe; thresholds are NESTED subsets
  of one event stream and the two exits are two read-outs of the same entries) =
  2 TF × 2 sides = 4 (threshold grid) + 4 (chain) + 2 (15m) = **10**.
DSR/Bonferroni are computed on **10**, and the naive 256 is reported next to it.

## 8. CONTROLS (all mandatory, all frozen)

**(a) Matched random-entry null (7g/7k).** For every reported cell: draw the SAME number of
entries as the cell produced, uniformly from that symbol/TF/period's eligible bars, apply the
IDENTICAL exit rules (same variant, same time stop, same costs), **200 draws**. This matches
turnover and holding time by construction; **turnover of book and of null are both reported**.
The null distribution gives the zero-line for hit-rate and PF; the reported statistic is the
**lift** `hit_rate_book / mean(hit_rate_null)` and the percentile of the book's PF in the null
distribution. Rule 6: no hit-rate is ever reported without its base-rate and lift.

**(b) Ablations.** (b1) score **without Z01** (drop the price-level component);
(b2) score **without family A** (drop every +3 detector); (b3) score using **family A only**.
Same thresholds, same exits, TEST.

**(c) G2g price-baseline control.** One-line pure-price variables, matched-count:
- primary `P1 = (close − min(low, 20)) / ATR14` (bull) / `(max(high,20) − close)/ATR14` (bear)
- secondary `P2 = ts_zscore(20-bar log return, 250)`.
For the bucket comparison, take the top-q bars by `−P1` (bull: closest to the 20-bar low)
where `q` = the fraction of bars with `score ≥ θ`, and compare the same forward-return gap.
**Ratio = baseline gap / score gap.** **≥ 70% ⇒ kill-type 4.** Per 7k this is scored ONLY
when the score gap is > 0; a ≤ 0 gap is printed as "không chấm được".

**(d) Monotonicity (the centrepiece).** Mean forward **24-bar** return (bar-level, not trade-level,
so exits cannot confound it) by score bucket `{0–2, 3–5, 6–7, 8–9, 10–13, ≥14}`, per TF, for
TRAIN and TEST, both sides. The owner's claim implies **monotone increasing for the bull
score and monotone decreasing for the bear score**. Reported with n per bucket and a
Spearman rank correlation between bucket index and mean return.

**(e) Cross-symbol robustness gate** (as in the RSI-divergence kill): a cell passes only if
**≥ 3 of 4 symbols agree in the sign of (PF − 1)** AND **n ≥ 30 trades per symbol**.

**(f) Collinearity diagnostic** (prerequisite 1 of the mechanism, §2): effective rank of the
50-detector firing matrix — the number of principal components explaining 90% of variance,
plus the mean pairwise φ-correlation. Reported, not a gate.

**(g) 7l event-vs-calendar check:** standard deviation of the score WITHIN each calendar day
(is the score a function of the bar or of the date?) plus the share of same-day candidates the
book takes. Run before the money path.

**(h) G2b cost/delay perturbation:** cost ×1.5 (7.5 bps/side) and entry delayed one extra bar.

**(i) Regime breakdown:** per-year, per `halving_band`, per 1d-SMA200 state (`btc_state`,
shift-1 per 7a).

## 9. PASS BAR (frozen — all conditions, no partial credit)

A cell is a **PASS** only if ALL of:
1. TEST **gross PF ≥ 1.10** (zero fee — is the entry informative at all?)
2. TEST **net PF ≥ 1.05** (taker leg, 5 bps/side)
3. TEST **hit-rate lift over the matched random null ≥ 1.15×**
4. passes the **cross-symbol gate** (8e)
5. **monotone** score→forward-return in the claimed direction in **both** TRAIN and TEST
   (Spearman ≥ +0.6 for bull, ≤ −0.6 for bear)
6. **G2g ratio < 70%**

**Dead band (7e):** `|TRAIN gross PF − 1| < 0.02` ⇒ the TRAIN sign is `TRAIN-INCONCLUSIVE`,
never a pass and never a "sign-inconsistent" kill.

**Money units (7h):** every expectancy is reported in **R, bps/trade AND %/yr** — an R-number
without bps is not admissible.

**Kill-type taxonomy** (must be stated): 1 zero-info-gross · 2 killed-by-costs/fill ·
3 killed-by-tail · 4 redundant-with-franchise/price · 5 self-gating.
**Verdict vocabulary:** KILL(1-5) / PARKED / FORWARD-ONLY / PROMISING.

## 10. EXPECTED FAILURE MODES (written before any number)

1. **Zero-info gross at every threshold** — gross PF ∈ [0.95, 1.05] flat in θ. This is the
   modal outcome given 11 corpses + the RSI-divergence kill. → KILL type 1.
2. **Score = realised-volatility proxy** — high score co-occurs with a wide recent range;
   G2g reproduces ≥ 70% of any gap. → KILL type 4 (flush-reversal precedent, 99–187%).
3. **Monotone the WRONG way** — "extremes continue" has now appeared 5+ times in this lab
   (dump-on-volume, CVD divergence at the top, down-streak, compression-breakout,
   second-listing). If the bull score predicts CONTINUED decline, that is a real finding and
   is reported as such; it does **not** license flipping the sign into a strategy without a
   fresh PREREG (that would be a look chosen after seeing the answer).
4. **n collapse at θ ≥ 14** — the owner's headline threshold may produce too few trades to
   judge (< 30/symbol) ⇒ the headline claim is *unmeasurable*, which must be said plainly
   rather than papered over with a pooled number.
5. **Maker mirage** — maker(0 bps) PF > 1 while taker PF < 1. Precedent rsi2. The bracket in
   §6 is the guard; only the taker leg can produce a pass.
6. **Effective rank ~3-5** — the "50 signals" are one signal counted 50 times; the score is
   then a smooth function of a couple of price variables and cannot beat control (c).

## 11. WHAT COUNTS AS A "CLEAN NULL"

If the outcome is null, the deliverable is a permanently closed door: *"confluence scoring
over the standard reversal checklist adds no information beyond its components on BTC/ETH/SOL/XRP
perps, 1h/4h, 2020-2026, at any threshold from 6 to 14, gross of fees"* — with the monotonicity
table as the primary evidence and the null distribution as the zero-line. That is the goal.
The goal is **not** to find a surviving cell.
