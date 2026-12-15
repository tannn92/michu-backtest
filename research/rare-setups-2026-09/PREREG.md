# PREREG — campaign `rare-setups-2026-09`

**Tier-1 / STAGE-1.** Frozen 2026-09-16 **before any number about the hypothesis was computed**.
Nothing here is validated, deployable or a recommendation. Freeze = `shasum -a 256 PREREG.md`
recorded in `PREREG.sha256`. Every later change of method goes to `DISCLOSURES.md`, never here.

---

## 0. THE QUESTION (owner's words)

> "Tìm pattern nào chặt chẽ, vào được ít lệnh, nhưng đã vào thì tỉ lệ RR ăn cao."

Rare, strict, high-payoff entries: a handful of trades per symbol per year, but a large realised
R when taken.

## 0.1 THE TRAP THIS CAMPAIGN IS BUILT AROUND (read before any table)

A high realised R:R is mostly a property of the **EXIT**, not of the entry. A 3×ATR trailing stop
in a trending market turns *random* entries into a ~25-35% hit-rate book with ~3R average winners.
Any campaign that reports "payoff 3.2, hit-rate 30%" without a matched control has measured its
own stop-loss rule.

Therefore: **every setup is scored against a matched random-entry null that uses the SAME exit
rule, the SAME stop formula, the SAME symbol/TF/period and the SAME trade count** (rules 7g/7k).
The claim under test is NOT "this pattern has good R:R". The claim is:

> **H1.** A rare, strictly-defined entry beats a random entry *under an identical exit* by an
> expectancy margin of at least **+0.25R**, in both halves of the sample, after costs, and that
> margin is not reproduced by a plain channel breakout or by the SMA200 regime filter alone.

**Prior: LOW-MEDIUM.** The only crypto entry information this lab has ever measured is (a)
with-trend volatility/channel breakout held long (`pnf-2026-09` §B: a Donchian reproduces 104% of
P&F's edge; the information is *the size of the noise filter and the length of the hold*), and (b)
the daily Wyckoff Spring/SOS (`wyckoff-cohorts-2026-08`, PARKED, prior lowered twice since).
Mean-reversion entries start with a **negative** prior: "extremes continue" has now been confirmed
seven times (dump-on-volume, down-streak, post-crash bounce, CVD divergence, reversal-confluence,
post-limit-down VN, macro-sweep).

## 0.2 GRAVEYARD-CHECK (G0 requirement)

Read before freezing: every crypto-PA row of `research/alpha-lab/registry/GRAVEYARD.md` —
Mechanical PA ×11, rsi-divergence, reversal-confluence (50 detectors, 0/201), P&F (L1-L6),
macro-sweep, compression-breakout TS, crash-event study, Wyckoff-swing/cohorts, funding-panic,
funding-throttle, jump-response — plus `registry/ALPHA-INDEX.md` (#014 trend-overlay VALIDATED as
**drawdown-reduction only**; monitors M2/M6).

What is genuinely NOT covered by those corpses, and is what this campaign adds:

1. Those campaigns tested **frequent** signals (thousands of trades) with **short, measured**
   exits (2R targets, 24-bar forward returns, 96-bar time stops). This one tests **rare** signals
   (2-15/yr/symbol) with a **let-it-run** exit. `pnf-2026-09` §H showed that a measured target
   throws away 48-93% of a breakout's edge — i.e. the exit family used by the corpses was the
   wrong one for the question the owner is asking.
2. No previous campaign ran the **matched random-entry null under the same let-it-run exit**, so
   the lab has never actually measured how much of "R:R cao" is free.
3. `compression-breakout TS` (kill-type 1) tested the *time-series expansion* claim with a
   symmetric two-sided book; it did not test a **strictly rare, long-only, with-trend** version
   against a count-matched Donchian, which is the specific redundancy test this campaign runs.

What this campaign is NOT allowed to claim: anything about short legs (six negative
confirmations), about intraday PA (≥11 corpses), or about mean-reversion (seven confirmations of
"extremes continue"). S5 below is included **as a declared control with a negative prior**, not as
a candidate.

---

## 1. DATA

- **Source:** Binance USDⓈ-M perpetual klines via `hlbot/data/binance_loader.py`
  (`FUTURES_BASE_URL = https://fapi.binance.com`). Cached to `scratch/klines/*.parquet` by
  `fetch_data.py`; the harness reads **only** the cache (no network at analysis time).
- **Universe (frozen, 8 symbols).** Gate universe = the 4 majors **BTC, ETH, SOL, XRP**.
  Power universe (pooled statistics only) adds **BNB, DOGE, LINK, AVAX**.
  Survivorship: all 8 are alive today and were chosen ex-ante as the largest/longest-listed
  majors; this is a **survivorship-biased long-only universe** and the caveat is carried into
  FINDINGS. No PIT universe construction is attempted (out of scope for a 8-symbol TS study).
- **Timeframes:** `1d` (all setups) and `4h` (S1, S2, S7 only — see §2).
- **Window:** 2020-01-01 → 2026-08-31 UTC. Symbols listed later (SOL, AVAX ≈ 2020-09) simply
  start later; their first 250 bars are burned as indicator warm-up.
- **Split:** TRAIN `2020-01-01 → 2023-12-31`, TEST `2024-01-01 → 2026-08-31`, assigned by the
  trade's **entry** timestamp. TEST is run once.
- **Funding (rule 7d — this is a directional long-only book, funding MUST be booked):**
  HL 8h funding from `data_store/funding/hyperliquid/<SYM>` where it exists (2023-05→). Before
  that: Binance funding ×2 for BTC/ETH (`data_store/funding/binance/`), and for the other six the
  coin's own **HL median rate** as a flat pre-2023 stand-in. This is the identical convention used
  by `pnf-2026-09` (its PREREG §6) and is a known approximation; it is applied **identically to
  book and null**, so it cannot manufacture a lift. Declared as a limitation, not a result.

## 2. THE FROZEN SETUP LIST (7 looks; S8 excluded)

All setups are **LONG ONLY** (six negative confirmations on short legs). All windows are stated in
**days** and converted to bars by `BARS_PER_DAY = {1d: 1, 4h: 6}`. All conditions are evaluated at
a bar's **close** and use only bars ≤ t. `ATR` = Wilder ATR(14) on the signal TF
(`hlbot.strategies.indicators.atr`). `hh_excl(n)` / `ll_excl(n)` = rolling max-high / min-low over
the n days **before** t; `hh_incl` / `ll_incl` include t. `SMA200_1d` = 200-bar SMA of daily
closes; on 4h it is mapped as-of the **last closed daily bar** (no look-ahead).

**Global stop rule (frozen, applies to setup AND null identically).**
`SL = ll_incl(K days) − 0.35 × ATR`, with `K` frozen per setup below. `R = entry_px − SL`.
This single formula — rather than each detector's own bespoke stop — is deliberate: it is the only
way the null can carry the **same R units** as the book, which is what makes the expectancy lift
readable. A setup whose own literature-stop differs (S4's spring low) is disclosed here, in
advance, as using the generic formula.

Rarity target: **2-15 trades per year per symbol**, pooled over the universe. A cell outside that
band fails criterion B3 (§5) and is printed as FAIL-RARITY.

### S1 — First pullback to the SMA200 in an established uptrend (`K = 10d`)
*Mechanism.* Trend-following literature's single most-cited entry: in an established uptrend the
first return to the long moving average is where trend-followers who missed the move add, and
where the trailing-stop crowd has already been shaken out — a liquidity pocket with an
asymmetric structural stop just below. If crypto trends are real (TSMOM is the one thing this lab
validated), the *first* re-test should be the highest-quality add point; later re-tests are
distribution.
Conditions at t: (a) **trend was up before the pullback** — `SMA200_1d` rising over 20 days AND
`close_{t−20d} > SMA200_1d_{t−20d}`; (b) **≥20% run** — `max(close, last 120d) / close_{t−120d} ≥
1.20`; (c) **touch** — `low_t ≤ MA_t` AND `close_t ≥ MA_t − 1.0×ATR_t`, where `MA` = SMA200 of the
*signal TF*; (d) **first** — no bar in the prior 30 days satisfied (c).
TFs: 1d, 4h.

### S2 — Long-compression breakout, strictly (`K = 20d`)
*Mechanism.* The only entry information this lab has measured: a breakout out of a genuinely
compressed range, held. Volatility is the most persistent quantity in markets; a range whose
Donchian-40 width sits in the lowest decile of its own two-year history and *stays* there for 15
days is an inventory build-up, and the break that ends it is the point where positioning has to
chase. The strictness (decile + 15-day persistence + with-trend) is the whole hypothesis: the
already-buried `compression-breakout TS` corpse tested a loose, symmetric version.
Conditions at t: (a) `width = (hh_incl(40d) − ll_incl(40d)) / close`; (b) `compressed = width ≤
rolling 10th percentile of width over 504d (min 252d)`; (c) compressed on **every** one of the 15
days ending at t−1; (d) `close_t > hh_excl(40d)_t`; (e) regime UP: `close_t > SMA200_1d_t`.
TFs: 1d, 4h.

### S3 — Weekly-scale breakout (`K = 20d`)
*Mechanism.* Same information as S2 but at a horizon where noise-chasing is impossible: a close
above the prior 20-week high, when the market has spent ≥12 weeks unable to make one. On the
`pnf-2026-09` Donchian sweep the edge was **monotone in N** (1h: 5.2 bps at N=10 → 77.2 at N=300)
— this setup is the extreme end of that monotone curve, expressed as a rare event.
Conditions at t: (a) `close_t > hh_excl(140d)_t`; (b) the previous bar satisfying (a) was ≥84 days
before t; (c) regime UP: `close_t > SMA200_1d_t`.
TF: 1d only (a 20-week high on 4h bars is the same event, sampled 6× more often for no extra
information; running both would be a nested trial with no new mechanism).

### S4 — Wyckoff Spring / SOS-LPS on daily bars (`K = 10d`)
*Mechanism.* The only non-breakout PA structure that has ever shown gross edge in this lab
(`wyckoff-swing`, `wyckoff-cohorts` — PARKED, not killed on crypto). Spring = supply exhausted by
a failed break of range support, reclaimed into value; SOS/LPS = demand proven by a volume-backed
break of the creek and a no-resupply backup. Prior is **low** (the VN transfer killed the same
structure on 1.499 stocks and the HL-native cohort was negative above $1M liquidity), but the
crypto daily cell was never formally killed and the owner's question is exactly its shape.
Implementation: the shipped detectors `hlbot.strategies.wyckoff_gates.detect_spring_long` and
`detect_lps_long`, with VAL from `hlbot.strategies.volume_profile.volume_profile`.
Frozen daily-scale parameters: `struct_window=60, probe=3, vp_window=60, bins=48, t2_lookback=10,
pullback_max_bars=6, atr_len=14, vol_ma_len=20, sos_range_mult=1.2, sos_vol_mult=1.5,
pullback_vol_mult=0.8, t2_test_atr=0.5`. S4 fires if **either** gate returns non-None.
No regime filter (a Spring is by definition at a range low) — the regime-gated variant is printed
as a secondary cell `S4-UP`.
TF: 1d only.

### S5 — Capitulation exhaustion (DECLARED CONTROL, negative prior) (`K = 3d`)
*Mechanism (and why we expect it to fail).* The retail-favourite "buy the blood". Mechanism as
stated by its believers: forced liquidation overshoots fair value, the next bar's reclaim marks
the end of forced supply. This lab has measured the opposite seven times. It is included so that
the campaign contains at least one setup whose prior is negative, which is the only way to
calibrate how generous the bar is.
Conditions: a crash bar u with `close_u/close_{u−1} − 1 ≤ −0.08` AND `volume_u ≥ 3 ×
median(volume, 30d ending u−1)`; then the confirmation bar `t = u+1` with `close_t ≥ low_{u−1}`
(back inside the pre-crash day's range). Signal at close of t.
**Funding sub-condition (data-conditional, declared now):** the owner's brief asks for
`funding ≤ −2σ`. HL funding only exists from 2023-05 and the pre-2023 stand-in is a flat median,
so a funding z-score is undefined for most of TRAIN. **Primary S5 = price+volume only**; the
funding-gated version is a secondary cell **S5f** computed only over 2023-05→2026-08 and reported
with its (small) n. This is declared here, before running, so it is not a deviation.
TF: 1d only.

### S6 — Regime-flip confirmation (FRANCHISE ANCHOR) (`K = 20d`)
*Mechanism.* This is the entry of the one thing the lab validated (#014 trend-overlay). It is
included **as the anchor**: it tells us what a known-good, known-redundant entry scores on this
scoreboard. If S1/S2/S3 cannot beat S6, they are re-drawings of the franchise.
Conditions at t: `close` above `SMA200_1d` on t, t−1 and t−2; `close_{t−3} ≤ SMA200_{t−3}`; and
**all** 60 days before t−3 had `close ≤ SMA200`.
No additional regime filter (it *is* the regime). TF: 1d only.

### S7 — Failed breakdown at a major level (`K = 3d`)
*Mechanism.* The structural false-break: a close below a 60-day low triggers stops and
breakdown-sellers; an immediate reclaim proves the supply was mechanical, not informational, and
leaves a dense stop cluster below as the structural stop. Note this is the one setup whose
mechanism is *microstructural* rather than trend-following, and note that `macro-sweep-2026-09`
killed its intraday cousin (sweep-and-reverse around macro releases) — the difference is the
horizon (daily/4h levels vs 1-minute pivots) and the absence of a scheduled catalyst.
Conditions: a break bar u with `close_u < ll_excl(60d)_u`; a reclaim at `t ∈ {u+1, u+2}` with
`close_t > L` where `L = ll_excl(60d)_u`; trend-was-up (same test as S1(a)) at t; and no other S7
signal in the prior 20 days.
TFs: 1d, 4h.

### S8 — EXCLUDED
The post-halving / ETF-era conditional setup is **excluded**: the sample contains 2 halvings and 1
ETF launch, so any cell is n≈1-3 and can never be more than `PHASE-LOCAL (FORWARD-ONLY)` by the
lab's own vocabulary (precedent: halving sizing-prior R2, n=3). Declared excluded rather than run
and then discounted.

## 3. THE FROZEN EXITS (identical for setup and null)

Entry is always at the **open of the bar after the signal bar** (primary). Position sizing is
irrelevant to R-metrics; one position at a time per (setup, symbol, TF, exit); signals arriving
while a trade is open are dropped (counted).

- **E1 "let it run"** — stop starts at the structural `SL`; once the running high since entry
  reaches `entry + 1R`, the stop trails to `max(stop, running_high − 3×ATR_bar)`, updated at each
  bar's close and effective from the next bar. Hard cap **250 bars**. This is the exit that
  manufactures high R:R and is therefore the **primary** exit.
- **E2 "fixed"** — SL at `SL` (1R), TP at `entry + 3R`. Hard cap 250 bars. Within a bar the SL is
  checked **before** the TP (conservative).
- **E3 "time"** — SL at `SL`, otherwise exit at the close of bar `j + 60`.

**Fill conventions (frozen).** Stop: if the bar's open is already ≤ stop, fill at the **open**
(gap), else at the stop price. TP: if the open is ≥ TP, fill at the open, else at the TP. Time /
cap exit: that bar's **close**. Entry-bar stops are live (a trade can stop out on its entry bar).

**Costs.** GROSS = zero fee, zero funding. NET = taker **5 bps per side** (majors, ≤$10k clip) +
booked funding over the holding period. Both are reported everywhere, for book **and** null.

**Entry bracket (rule 7i).** The primary is next-open. Also reported for the primary exit: entry
at the **signal bar's close** (limit-at-close, the optimistic end) and at the **next bar's close**
(the adverse end). A cell whose bracket's lower end is ≤ 0 cannot be certified.

## 4. THE NULLS (the centrepiece)

For each `(setup, symbol, TF, period, exit)` the book's trade count `n` is matched exactly.

- **N1 — unconditional null.** `n` entry bars drawn uniformly from the eligible bars of that
  symbol/TF/period (indicators warm, at least one forward bar). Same `K`, same stop formula, same
  exit, same costs. **200 draws.**
- **N2 — regime-matched null (PRIMARY).** Identical, but bars are drawn only from those satisfying
  the setup's **regime precondition alone** (S1/S7: "trend was up"; S2/S3: `close > SMA200_1d`;
  S4/S5/S6: no precondition, so **N2 ≡ N1** and is reported as such). N2 is simultaneously the
  **#014 redundancy control**: beating N2 means the setup adds information *over and above* being
  long in an uptrend, which is exactly what the trend overlay already gives us for free.
  **200 draws.**
- **N3 — date-matched null (pooled diagnostic).** For each pooled book trade on date d, enter a
  uniformly random symbol that has data on d. 200 draws. Reported for any setup whose trades are
  ≥50% clustered (≥3 symbols firing within the same 3-day window) — rule 7l's cousin: it separates
  "the setup picked the right symbol" from "the setup picked a good week for everything".

Holding time is **endogenous** for both book and null (same exit machinery), so turnover matching
is by construction at the entry side; the realised mean hold of book vs null is **reported side by
side** (rule 7k) and a large divergence is itself a finding, not a free pass.

**Statistics.** `expectancy_R` = mean net R per trade. `payoff` = mean(R|R>0) / |mean(R|R<0)|.
`lift = expectancy_R(book) − mean over draws of expectancy_R(null)`. CI: 2000-resample bootstrap
over the book's trades minus the null mean → 95% percentile interval. Also reported: the book's
percentile inside the 200-draw null distribution (one-sided p). Rule 7h: **every R figure is
accompanied by money** — mean net bps per trade, and `R/yr = expectancy_R × trades/yr` (which at a
1%-of-equity risk per trade reads directly as %/yr).

## 5. THE BAR (frozen — primary exit E1, primary entry next-open, NET, primary null N2)

| # | Criterion | Threshold |
|---|---|---|
| **B1** | expectancy lift vs N2 | **≥ +0.25R** with 95% bootstrap CI **> 0**, in **BOTH** TRAIN and TEST |
| **B2** | realised payoff ratio, TEST | **≥ 2.0** |
| **B3** | rarity | **2 ≤ trades/yr/symbol ≤ 15** (pooled) |
| **B4** | cross-symbol | ≥ **3 of 4** majors with positive lift vs N2, **n ≥ 15** each (full sample) |
| **B5** | redundancy (G2g) | count-matched **Donchian** breakout reproduces **< 70%** of the lift (S2, S3, and any breakout-shaped survivor). For S1/S6/S7 the redundancy control *is* N2 and is scored by B1 |
| **B6** | DSR | **> 0.95**, reported both ways per rule 7j: `n_trials = 7` (independent signal families) and `n_trials = 30` (10 setup×TF combos × 3 exits) |

A cell with TEST `n < 15` is **PARKED (n-blocked)**, never KILL.

**Verdict mapping (frozen).**
- all 6 → **PROMISING**
- B1 fails with lift ≤ 0 **gross** → **KILL type 1** (zero-info-gross)
- B1 passes gross but fails net (costs/funding eat it) → **KILL type 2**
- B5 fails, or lift vs N2 ≤ 0 while lift vs N1 > 0 → **KILL type 4** (redundant with the franchise)
- lift positive in one half, negative in the other, both |lift| > 0.3R → **KILL type 1**
  (regime luck) *unless* the phase breakdown shows a clean halving-band story → **PHASE-LOCAL
  (FORWARD-ONLY)**
- trigger frequency collapses OOS (TEST trades/yr < ⅓ of TRAIN) → **KILL type 5** + monitor
- n-blocked → **PARKED**

## 6. THE BATTERY (run for every cell, reported whether it kills or not)

- **G2c per-year and per halving band** (`alpha_lib.halving_band`), for setup and null.
- **G2e crash-strip read against a crash-stripped null** (rule 7g): drop the top-20 trades by R
  from **both** book and null and re-read the lift. Reading a stripped book against zero is a
  false-kill generator and is forbidden here.
- **G2b cost perturbation**: taker 1.5 / 5 / 10 bps, and funding on/off (funding share of the net
  result printed).
- **7i entry bracket** as in §3.
- **Exit decomposition** (the centrepiece table): for each setup, `expectancy_R` and `payoff` of
  book vs N1 vs N2 under **all three** exits — i.e. "how much of the high R:R is the exit".
- **Cross-symbol clustering** (7l cousin): share of book trades whose date is shared by ≥3 symbols.
- **Exposure overlap with #014**: correlation of the setup's in-market indicator with the SMA200
  long/flat state, and the share of book trade-days that sit inside SMA200-UP days.

## 7. MULTIPLICITY BUDGET (declared now)

- **Independent signal families: 7** (S1-S7). S4-UP and S5f are nested variants of S4/S5, counted
  as part of their parent family.
- **Primary cells printed: 30** = 10 setup×TF combos × 3 exits. With 2 periods, 2 nulls and 3
  entry-bracket variants the raw printed count is larger; those are *readings of the same cell*,
  not new trials, and are declared as such (rule 7j).
- Expected number of cells clearing a ~5%-shaped bar by chance over 7 independent trials: **~0.35**.
  Over the 30-cell nested count: **~1.5**. If exactly one cell passes, that is the null result.

## 8. EXPECTED FAILURE MODES (written before the first number — grade the campaign against these)

- **F1 (the headline expectation).** N1/N2 under E1 will themselves post payoff ≥ 2.5 and hit-rate
  25-35%. "R:R cao" will be shown to be free. Most or all setups will post a lift well below
  +0.25R. This is the most likely outcome and the most useful one for the owner.
- **F2.** S2/S3 post a positive gross lift but a count-matched Donchian reproduces ≥70% of it →
  kill-type 4, exactly as `pnf-2026-09` §B found for P&F.
- **F3.** S5 posts a negative lift ("extremes continue", 8th confirmation).
- **F4.** S6's lift vs N2 is ≈0 by construction — it *is* the regime — confirming that the
  franchise entry carries no information beyond exposure, which is precisely what #014's
  "DD-reduction, not return" claim already says.
- **F5.** S1 posts a positive TRAIN lift and flips sign in TEST (the sample holds ~1.3 halving
  cycles; TRAIN is 2020-23, TEST is 2024-26).
- **F6.** Funding (1-3% on multi-week longs) turns gross-positive cells net-negative → kill-type 2.
- **F7.** S3/S5/S7 on 1d are n-blocked (TEST n < 15) → PARKED, not KILL.
- **F8.** Cross-symbol clustering makes the effective n far below the nominal n for S6 (and
  possibly S2/S3): eight symbols flipping regime in the same fortnight is **one** observation.
- **F9 (the one that would make this campaign interesting).** S1 or S7 beats N2 by >0.25R in both
  halves with a Donchian redundancy < 0.7. Prior: low. If it happens, the verdict ceiling for this
  Tier-1 campaign is still **PROMISING** — G3/G4/G5 are out of scope here.

## 9. DELIVERABLES AND SCOPE LIMITS

`PREREG.md` + `PREREG.sha256`, `setups.py` (detectors), `harness.py` (one run, `out_run.txt`),
`results.csv`, `verdict.json`, `DISCLOSURES.md`, `FINDINGS.md` (house style; Vietnamese section
"Cho user"), plus ONE shipped module `hlbot/signals/rare_setups.py` (one `SignalModel` per setup,
each carrying its campaign verdict in `status_tag`) and `tests/test_rare_setups.py`.

Out of scope, stated so nobody reads more into the result than is there: G3 DSR is computed but
this campaign cannot confer VALIDATED (that needs G4 QA repro); no Tier-2 engine run; no config;
no live anything. The ceiling is **PROMISING**.
