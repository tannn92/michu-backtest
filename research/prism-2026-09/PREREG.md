# PREREG — campaign `prism-2026-09` (PRISM book → mechanised model)

**Tier-1 / STAGE-1.** Frozen 2026-09-19 **before any signal→return number was computed**. Freeze =
`shasum -a 256 PREREG.md` in `PREREG.sha256`. Later method changes go to `DISCLOSURES.md`.
Nothing here is validated, deployable or a recommendation.

---

## 0. THE QUESTION (owner's words)

> "đọc hết trang này và các trang nhánh của nó rồi mechanize thành 1 model bắn telegram"

Read the PRISM book completely (done: 16 chapters, `ESSENCE.md`), build it **faithfully** (the
reading-method-books playbook: essence first, fuzzy and volume parts included, faithfulness-first on
bad results), and ship the chapter-11 entry as a `SignalModel` that sends Telegram messages carrying
the campaign's verdict. The research question:

> **H1.** The book's primary entry — a quiet (No-Supply / No-Demand) candle at the Dragon after a
> Harmony impulse, at an old node, in a daily Markup/Markdown named by Value-Area migration and
> money flow, with the stochastic floor holding — beats a matched random entry in the SAME phase
> under the SAME stop and exit by ≥ +0.25R in both halves, after costs, and that lift is not
> reproduced by a plain price-only pullback/breakout or by the SMA200 regime alone.
> **H2.** If a lift exists, the axis ablation shows which axis carries it (the book's claim is that
> Intensity and Migration — the volume axes — are the deciding ones).

**Prior: LOW.** The entry is a with-trend continuation (pullback) entry: `wyckoff-swing` /
`wyckoff-cohorts` found daily SOS/LPS gross edge but PARKED it as redundant with the trend overlay;
`rare-setups` S1 (first SMA200 pullback) was −0.17R vs null; `mechanical-PA` (Brooks/Volman
pullbacks) zero-info; `cvd-effort` found effort-vs-result on daily NULL; short legs negative six
times. What is new: (i) a *phase* classifier built from Value-Area migration + time-based money
flow rather than a moving average, (ii) VSA candle classes at the level, (iii) an entry that is
explicitly rare and multi-axis, (iv) the book's own no-target exit. Expected outcome: the setup is
≈ its phase-matched null, and the phase classifier is ≈ SMA200.

### GRAVEYARD-CHECK
`Mechanical PA ×11` (type 1, entry zero-info gross) · `CVD effort-result BTC` (1+4: daily
effort-vs-result NULL, "extremes continue") · `Wyckoff daily S2-SOS` (PARKED, redundant w/ overlay;
HL-native negative ≥$1M) · `Wyckoff S2-SOS VN` (KILL, T+2 artifact) · `reversal-confluence` (0/201)
· `pnf` (Donchian reproduces 104%) · `rare-setups` S1 KILL/S4 PARKED (+0.24–0.29R only on small
alts; majors +0.05R). This campaign differs by testing the *book's whole reading order* (five
axes, daily phase → smaller-TF entry) rather than one gate, and by ablating axis by axis.

## 1. DATA

- Binance USDⓈ-M perpetual klines (`hlbot/data/binance_loader.py`, `https://fapi.binance.com`),
  cached parquet from `research/rare-setups-2026-09/scratch/klines` (symlinked) — **73 symbols**
  = every USDT perp onboarded ≤ 2021-06-01 and still trading (survivorship-biased; hits book and
  null identically; levels not quotable, lifts are). Gate universe = **BTC, ETH, SOL, XRP**.
- Timeframes **1d** and **4h** (signal TFs). Phase, Migration and Stochastic are always **daily**
  (book 11.3 / 7.2), mapped to 4h bars as-of the last closed daily bar (no look-ahead).
- Window 2020-01-01 → 2026-08-31 UTC (klines from 2019-12-01 for warm-up). TRAIN 2020-01-01 →
  2023-12-31, TEST 2024-01-01 → 2026-08-31, by trade **entry** timestamp. TEST run once.
- Funding (rule 7d): Binance 8h funding per symbol (`scratch/funding`), booked over the hold
  (long pays positive rates, short receives) — identical for book and null. HL would be ~2×
  (stress, not run).
- Costs: taker **5 bps/side** primary (majors ≤$10k clip); maker variant **1.5 bps/side** (fill
  assumed — reported as an upper bracket, rule 7i); also 0 / 10 / 16.4 bps.

## 2. THE MODEL (frozen definitions; formulas match `prism.py` 1-1)

All series causal: a feature at bar t uses bars ≤ t only. `ATR` = Wilder ATR(14) on the signal TF.
Parameter values in **bold** are the primary; sensitivity values in brackets are ONE alternative
run per parameter, declared now (rule 7j: nested).

**Rhythm.** `dragon_hi = EMA34(high)`, `dragon_lo = EMA34(low)`, `d_mid = EMA34(close)`,
`ema_m = EMA89(close)`, `ema_l = EMA200(close)` **[34/89/200]** (alt 21/55/144). Long-side swing
state machine: touch when `low ≤ dragon_hi`; impulse when `close > dragon_hi` after a touch;
extreme = max high since the touch; retracement = bars after the extreme until the next touch.
Per bar: `bars_since_touch`, `imp_hi`, `imp_has_harmony` (≥1 bullish Harmony bar in the impulse
leg), `ret_lo` (min low from the extreme to t), `ret_has_harmony_against` (≥1 bearish Harmony in
the retracement), `imp_stretch` (max `(high − dragon_hi)/ATR` in the impulse), previous impulse's
stretch, `ret_depth = (dragon_hi − ret_lo)/ATR`, previous retracement's depth. Short side mirrored
on highs/lows.

**Intensity.** `vz = (vol − med50)/(1.4826·MAD50)`, `sz` likewise on `high − low`, MAD floored at
`0.1·med` **[50]** (alt 100). `pos = (close − low)/(high − low)`. Harmony `vz ≥ 1 ∧ sz ≥ 1`;
bullish if `pos ≥ 0.5`. Absorption `vz ≥ 2 ∧ sz ≤ 0.5`. Dead `vz ≤ −0.5 ∧ sz ≤ −0.5`. **Quiet**
`vz ≤ 0 ∧ sz ≤ 0 ∧ ¬Harmony ∧ ¬Absorption` **[quiet]** (alt: strict Dead). Climax `vz ≥ 4`.

**Structure.** Log-price bins, step **1.0% (1d) / 0.5% (4h)**; per bar volume split: body uniform,
wicks linearly tapering to 0 at the extreme; profile = sum over the last **120** bars (alt 250).
`bg(i)` = mean of bins `[i−8,i−2] ∪ [i+2,i+8]`; node if `v_i ≥ 1.5·bg(i)` and `v_i` = max of
`v[i−2..i+2]`; zones = runs of adjacent node bins (bins with `v ≥ 1.0·bg` bridging two nodes are
merged); thin if `v_i ≤ 0.3·bg(i)`; POC = argmax; VAH/VAL = 70% around POC. Per bar (long side):
`node_below_hi`, `node_below_lo` = edges of the highest zone whose lower edge ≤ close;
`node_above_lo` = lower edge of the lowest zone whose lower edge ≥ close + 0.5·ATR.

**Migration (daily).** Cycle = calendar month **[month]** (alt: 14-day blocks). Completed cycle
with < 15 bars → thin. Per completed cycle: profile (same bins), POC, VAH/VAL (70%), centre,
width, `flow = (V_up − V_down)/(V_up + V_down)` over directional sessions (`up: high > high_{−1}
∧ low ≥ low_{−1}`; `down` mirror; inside/outside excluded), `pexp = (n_up − n_down)/(n_up +
n_down)`, `disp = (centre − centre_{−1}) / mean(width, width_{−1})`, brightness = volume /
median(volume of the previous 6 cycles), `range = high − low` of the cycle. Relation to the
previous cycle per ESSENCE §1-M (higher / lower / ovl_up / ovl_dn / inside / outside; ovl with
`|disp| < 0.15` → flat). `value_dir` = up if the last 2 relations ∈ {higher, ovl_up}, down if ∈
{lower, ovl_dn}, else flat. `mf = mean(flow of the last 2 completed cycles)`; up if `> 0.05`, down
if `< −0.05`, else neutral. Running POC = POC of the current cycle's bars up to t. Readings are
those of the last COMPLETED cycle as of bar t (for bar t inside cycle c, cycles ≤ c−1).

**Phase (daily, per ESSENCE §2 table)**, NA when: fewer than 2 completed non-thin cycles; latest
completed cycle thin; latest cycle `range > 3 × median(range of previous 6)`; `sign(pexp) ≠
sign(mf)` with both beyond ±0.05; or no row matches. Markup requires `value_dir = up ∧ mf ≠ down ∧
ema34c > ema_m > ema_l ∧ ema_m > ema_m[t−10] ∧ close ≥ ema_m`. Markdown mirror. Accumulation
`flat ∧ mf up ∧ close < ema_l`. Re-distribution `flat ∧ mf down ∧ close < ema_l ∧ close < ema_m`.
Distribution `flat ∧ mf down ∧ close > ema_l`. Re-accumulation `flat ∧ mf up ∧ close > ema_l ∧
close ≥ ema_m ∧ ema_m rising`. (Accumulation vs Re-distribution and Distribution vs
Re-accumulation are decided by money flow — chapter 10's first row.)

**Stochastic (daily).** Slow 14,3,3 **[14,3,3]** (alt 21,5,5). Retracement floors from the daily
swing machine: `floor_now = min %D since the impulse extreme`; `floor_prev` = the previous
retracement's floor. Long gate: `%D ≥ 20 ∧ (floor_prev is NaN ∨ floor_now ≥ floor_prev − 10)`.
Short: `%D ≤ 80 ∧ ceil_now ≤ ceil_prev + 10`.

### The looks (each on 1d and 4h; each with a mirror leg; 12 signal cells)

**L1 — chapter-11 Markup pullback (LONG)** at bar t on the signal TF, all true:
1. (M) daily phase = Markup; 2. (S) `node_below` exists with `node_below_lo ≥ close − 3·ATR`,
`ret_lo ≥ node_below_lo` and `low_t ≤ node_below_hi + 0.5·ATR`; 3. (I) bar t quiet ∧
`imp_has_harmony`; 4. (R) `low_t ≤ dragon_hi ∧ close_t ≥ dragon_lo ∧ bars_since_touch = 0` (this
bar is the touch) ∧ `¬ret_has_harmony_against` ∧ the impulse left the Dragon (`imp_stretch ≥ 1`);
5. (M running) `running_POC ≥ VAL_prev`; 6. (Stoch) gate above. **L1 SHORT** = mirror in Markdown.
**L2 — Re-accumulation (LONG)**: daily phase = Re-accumulation; range = `hh/ll` over the last 40
bars **[40]** excluding t; bar t quiet ∧ `low_t ≤ ll + 0.25·(hh − ll)` ∧ `close_t ≥ ll`; profile
POC ≤ `ll + 0.5·(hh−ll)`; the bar with max `vz` in the 40-bar range has `close > open`; no
Absorption bar in the range's upper half; Stoch `20 ≤ %D ≤ 60`. **L2 SHORT** = mirror in
Re-distribution.
**L3 — by event (LONG)**, daily phase ∈ {Accumulation, Re-accumulation}, either
(a) Test of Spring: ∃ s ∈ [t−5, t−1] with `low_s < ll_s` (40-bar low before s) ∧ `close_s > ll_s`;
bar t quiet ∧ `low_t > low_s` ∧ `vol_t < vol_s` ∧ `close_t > ll_s`; or
(b) LPS after SOS: ∃ s ∈ [t−10, t−1] bullish Harmony with `close_s > hh_s`; bar t quiet ∧
`low_t ≤ hh_s + 0.5·ATR` ∧ `close_t ≥ hh_s − 0.5·ATR` ∧ `min(low_{s+1..t}) > hh_s − 1·ATR`.
**L3 SHORT** = mirror (UT test / LPSY after SOW) in {Distribution, Re-distribution}.
One signal per (look, symbol, TF) while a trade is open; overlapping signals dropped and counted.

**Chapter-12 filters (primary = ON; one run with all OFF):** F1 silence (warm-up 250 bars, ≥2
completed non-thin cycles, VSA baseline defined, thin/erupting cycle → NA), F2 no entry within 10
bars after a climax bar (`vz ≥ 4`), F3 aging (L1 only: `imp_stretch < imp_stretch_prev ∧
ret_depth > ret_depth_prev` → skip).

**Ablation (L1 only, both sides, both TFs; each drops ONE axis' conditions):**
`noR` drop condition 4 (keep phase); `noI` drop condition 3; `noS` drop condition 2; `noM`
replace the daily phase by ribbon-only (`ema34c > ema_m > ema_l ∧ ema_m rising ∧ close ≥ ema_m`)
and drop 5; `noStoch` drop 6.

## 3. STOPS AND EXITS (identical for book and null)

`SL_long = min(low over the last K bars incl. t) − 0.35·ATR_t`, `K = 10` (L1, L3), `K = 40` (L2);
short mirrored on highs. This is the book's "below the structural level just used as support":
for L1 the retracement low (always inside the 10-bar window by construction of the touch), for
L3a the spring low (≤ 5 bars back), for L2 the range low. **The node edge is NOT used to extend
the stop** — declared now so book and null carry identical R units (`rare-setups` precedent).
`R = |entry − SL|`. Entry = **open of the bar after the signal bar** (primary); bracket (7i):
signal-bar close (limit-at-close, optimistic) and next-bar close (adverse).

- **E1 "book" (primary)**: SL, plus thesis invalidation at the close of any bar where
  `close < ema_m` (long; the medium threshold, ch. 3.2) or the daily `mf` of the last completed
  cycle has turned `down` (11.2) → exit at that close; cap 250 bars.
- **E2 "next level"** (the task's "target = next histogram level / VA edge", not the book's):
  SL, TP = `node_above_lo` at entry (else the 120-bar profile VAH if ≥ entry + 0.5 ATR, else
  entry + 2R); cap 250.
- **E3 trail**: SL, then once running extreme ≥ entry ± 1R, trail at 3×ATR from the extreme;
  cap 250. **E4 fixed 2R**: SL / TP = 2R; cap 250.
Fill conventions: stop → open if gapped through else stop price; TP → open if gapped else TP;
SL checked before TP within a bar; time exit at close; entry-bar stops live.

## 4. THE NULLS (200 draws each, per symbol, count-matched to the book per period)

- **N1** unconditional: random eligible bars (warm, ≥ 1 forward bar), same K/SL/exit/costs.
- **N2 (primary) phase-matched**: random bars whose daily phase equals the look's required phase
  (Markup for L1-long, …). Beating N2 = the five axes add information beyond the phase.
- **N3 SMA200-matched** (the #014 redundancy control for the phase classifier): random bars with
  `close_1d > SMA200_1d` (long) / `<` (short). The phase classifier is redundant with the overlay
  if `E[N2] − E[N3]` is within the null noise AND the Markup/SMA200-UP state overlap ≥ 0.85.
Holding time endogenous for both; mean hold of book and null printed side by side (7k). Rule 7g:
crash-strip = drop the top-20 R from **both** book and every null draw; read the stripped lift.
Rule 7h: every R accompanied by bps/trade and R/yr/symbol. Rule 7l: per-bar in-cell sd of the
trigger is non-zero by construction (the trigger depends on the candle), and the share of book
trades whose date is shared by ≥ 3 symbols is printed.

## 5. THE BAR (frozen — E1, next-open, NET 5 bps + funding, vs N2)

| # | criterion | threshold |
|---|---|---|
| B1 | lift vs N2 | ≥ +0.25R, 95% bootstrap CI > 0, in BOTH TRAIN and TEST |
| B2 | cross-symbol | ≥ 3 of 4 majors with lift > 0 and n ≥ 15 each (FULL); if unscoreable, the cluster bootstrap over symbols (500 resamples) must have CI > 0 |
| B3 | G2g price baseline | a count-matched price-only control (best of: Donchian-N breakout in the SMA200 regime, N ∈ {10,20,40,60,90,140,200,300}; EMA-n pullback `low ≤ EMA_n ∧ close ≥ EMA_n` in the regime, n ∈ {10,20,34,50}) reproduces < 70% of the lift vs N3 |
| B4 | DSR | > 0.95 on the TEST per-trade R series, `n_trials` = 12 (independent signal cells: 3 looks × 2 sides × 2 TFs) and = 116 (12 × 4 exits + 20 ablation + 12 filters-off + 36 parameter alternatives), both printed (7j) |
| B5 | gross | lift vs N2 > 0 at zero fee / zero funding |
| B6 | dead band (7e) | a half with `|lift| < 0.1R` and CI covering 0 is INCONCLUSIVE, not a sign |

TEST `n < 15` → PARKED (n-blocked), never KILL.
**Verdict mapping**: all pass → PROMISING · B5 fails → KILL 1 · B5 passes, B1 fails on NET only →
KILL 2 · B3 fails or (lift vs N2 ≤ 0 while vs N1/N3 > 0) → KILL 4 · sign flip between halves with
both |lift| > 0.3R → KILL 1 unless a clean halving-band story → PHASE-LOCAL (FORWARD-ONLY) · TEST
trades/yr < ⅓ TRAIN → KILL 5 · n-blocked → PARKED. The **shipped model's `status_tag` = the L1
verdict string** whatever it is.

## 6. BATTERY (every primary cell)

G2c per-year + halving bands (`alpha_lib` bands) for book and N2 · G2e crash-strip vs stripped
null · G2b fees 0/1.5/5/10/16.4 and funding on/off · 7i entry bracket · exit decomposition E1-E4
book vs N1/N2/N3 · axis ablation table (L1) · filters ON vs OFF · parameter alternatives (one at a
time) · phase-vs-SMA200 overlap and N2-vs-N3 gap · phase occupancy (share of daily bars in each of
the six phases + NA) · cross-symbol clustering share · majors sub-book.

## 7. MULTIPLICITY

Independent signal cells 12; primary printed cells 48 (× 4 exits); nested extras 68 (ablation 20,
filters-off 12, parameters 36). Expected chance passes of a 5%-shaped bar: ~0.6 over 12, ~5.8 over
116. One passing cell is the null result.

## 8. EXPECTED FAILURE MODES (before the first number)

F1 L1 ≈ N2 (lift < 0.1R): the five-axis pullback is the same with-trend continuation the lab has
measured before. **Most likely.** F2 a plain EMA-pullback or Donchian reproduces ≥ 70% → KILL 4.
F3 short legs negative (7th confirmation). F4 `noI` and `noM` ablations change nothing → the
volume axes are zero-info on daily/4h crypto (cvd-effort precedent) — the book's thesis fails.
F5 N2 ≈ N3 and Markup∩SMA200-UP ≥ 0.85 → the classifier is the overlay in Wyckoff clothes. F6
TRAIN/TEST sign flip. F7 L2/L3 n-blocked (rare phases × rare triggers). F8 filters ON cut n
without moving lift. F9 (interesting) L1 clears B1/B3/B5 with `noI` or `noM` collapsing the lift
→ PROMISING ceiling; G3/G4/G5 out of scope.

## 9. DELIVERABLES

`ESSENCE.md`, `PREREG.md`+`.sha256`, `prism.py`, `harness.py`, `out_run.txt`, `results.csv`,
`verdict.json`, `DISCLOSURES.md`, `FINDINGS.md` (faithfulness audit + "Cho user"),
`hlbot/signals/prism.py` (`PrismModel(SignalModel)`, L1 on 4h/1d, `reason` = phase + agreeing
axes, `status_tag` = verdict), `tests/test_prism.py`. Ruff clean. No commits.
