# PREREG — campaign `prism-claims-2026-09` (four PRISM claims from the ZEC thread, tested as claims)

**Tier-1 / STAGE-1.** Frozen 2026-09-23 **before any signal→outcome number was computed**. Freeze =
`shasum -a 256 PREREG.md` in `PREREG.sha256`. Later method changes go to `DISCLOSURES.md`.
Nothing here is validated, deployable or a recommendation.

---

## 0. THE QUESTION

Two campaigns mechanised PRISM: the *book* (`prism-2026-09`: KILL / n-blocked) and the author's
*actual BTC trade* (`va-retest-2026-09`: KILL 1, payoff is the exit's). On 2026-09-23 the author
(@prismtape) posted a ZECUSDT.P 1d thread (ZEC 450 → 1,680 in six weeks) that states four
**claims about how price behaves**, not an entry. This campaign tests the claims, each against the
null that would be true if the claim were vibe: a distance-matched / state-matched random
comparison. Claims (Vietnamese, verbatim intent → operational reading):

| # | claim | reading tested |
|---|---|---|
| **C1** | "Market có xu hướng giao dịch 2-sided. Khi xuất hiện 3 vùng 2-sided, đó là bất tương xứng, price sẽ di chuyển hướng ngược lại nhằm tạo điều kiện cho 2-sided lớn hơn" — after three stacked balances price reverts to the previous balance ("vùng mà seller mắc bẫy lần gần nhất", ~1,000 on ZEC) | after 3 non-overlapping, stair-stepped value areas, P(price returns to the POC of the 2nd area within H bars) exceeds the same-distance revisit rate of random same-state bars; as a BOOK, fading the third area to that POC beats a geometry-matched random entry |
| **C2** | "Ở vùng trên cùng, buy vô cùng hung hãn với delta dương, nhưng nến lại không có màu, tức đây là buying vacuum" | at the top area, top-quintile 5-bar delta proxy + uncoloured (Dead / no-Harmony, no-result) bars = exhaustion; tested as a flag on C1 and unconditionally at 20-bar highs |
| **C3** | "time peak/node: magnet cực mạnh, khi breakout giá sẽ quay trở lại bởi lực hút" | after a ≥ 1.5-ATR breakout away from a top-decile time-at-price level, the revisit rate beats a random level at the same distance |
| **C4** | "unaccepted: lượng volume cực lớn trong khoảng thời gian cực nhỏ … giá sẽ quay trở lại nhằm xác nhận"; "single print: GAP hiện đại — đi xuyên nhanh hoặc reject nhanh" | high-volume / small-range bars and single prints (gap bars, fast-pass bars) get their midpoint revisited more often than a random level at the same distance |

Author's definitions (used as given): absorption = price absorbed with disproportionately large
volume vs the recent range; harmony = spread consistent with volume (3 tiers); dead = small /
unsupported volume. The PRISM VSA engine (`hlbot/signals/prism.py`, robust-z over 50 bars) is
reused verbatim: Harmony `vz ≥ 1 ∧ sz ≥ 1`, Absorption `vz ≥ 2 ∧ sz ≤ 0.5`, Dead `vz ≤ −0.5 ∧
sz ≤ −0.5`.

**Mechanism (stated so it can be falsified):** AMT — a market alternates balance (two-sided
trade) and imbalance; imbalance that has not been "paid for" by two-sided trade (three stacked
balances, an unaccepted print, a single print, a breakout away from where most time was spent)
leaves participants trapped on one side, and price returns to let them out. If true, the return
rate must exceed the mechanical mean-reversion of any ATR-distance after any bar — that is the
whole test.

**Why it may be nothing (prior LOW, stated first):** (a) "price returns to X" is true for any
level a few ATR away, often enough — the lab has never measured a revisit claim that beat its
distance-matched null; (b) "extremes continue" has been confirmed ×4 in the lab (rare-setups,
cvd-effort, …): fading three up-steps is fading momentum; (c) the ZEC example is a discovery
observation on one coin at its high; (d) C2 as specified (top-quintile delta AND Dead bars) is
close to a contradiction in terms and will be rare.

### GRAVEYARD-CHECK
`prism-2026-09` (book: KILL 1 / n-blocked; Migration phase ≈ SMA200 state) · `va-retest-2026-09`
(author's trade: KILL 1, payoff is the exit's) · `rare-setups-2026-09` (S1 first pullback KILL 1;
"extremes continue") · `cvd-effort-2026-08` (effort-result KILL; extremes continue ×4) ·
`mechanical-PA` ×11 KILL 1 · `wyckoff-swing` PARKED. Different here: these are **revisit /
magnet claims**, scored as *rates vs distance-matched nulls* — a kind of statement the lab has not
scored before — and the one tradeable claim (C1) is a **counter-trend fade to a volume-defined
target**, not a with-trend pullback.

### What was looked at BEFORE this freeze (declared; no outcome was computed)
Signal-only count pass on the 73-perp cache (no price after a signal bar was touched): the number
of C1 balances / stacks, C3 breakout events and C4 bars per symbol-year on 1d and 4h, to confirm
the detectors fire at sane rates and that the parameters below do not produce n = 0 or a signal
on every bar. Counts are recorded in §7. ZEC was **not** looked at before the freeze (no ZEC
file existed in the cache; it is fetched for the faithfulness check only).

## 1. DATA

- Binance USDⓈ-M perpetual klines (`hlbot/data/binance_loader.py`, `https://fapi.binance.com`),
  cached parquet `research/rare-setups-2026-09/scratch/klines` (symlinked to `scratch/klines`):
  **73 symbols** = every USDT perp onboarded ≤ 2021-06-01 and still trading (survivorship-biased;
  hits claim and null identically; levels not quotable, lifts are). Gate universe = **BTC, ETH,
  SOL, XRP**. Timeframes **1d** (primary — the author's frame) and **4h** (secondary robustness
  frame; all bar-count parameters below are used unchanged in 4h bars).
- Window 2020-01-01 → 2026-08-31 UTC (klines from 2019-12-01 for warm-up). TRAIN 2020-01-01 →
  2023-12-31, TEST 2024-01-01 → 2026-08-31, by **event / entry** timestamp. TEST run once.
- Faithfulness data: ZEC (+ BTC/ETH/SOL/XRP) 1d + 4h refetched through 2026-09-22
  (`scratch/klines_ext`) — used ONLY for the ZEC check (§6), never in the battery.
- Funding (rule 7d): Binance 8h funding per symbol (`rare-setups-2026-09/scratch/funding`),
  booked over the hold for the C1 book (short receives positive funding) — identical for book and
  null.
- Costs (C1 book): taker **5 bps/side** primary; also 0 (gross) / 1.5 / 10 / 16.4 bps.

## 2. DETECTORS (frozen; code = `hlbot/signals/prism_claims.py`, imported by `claims.py` /
`harness.py`)

All series causal (bar t uses bars ≤ t). `ATR` = Wilder ATR(14) of the signal frame. Log-price
bins **1.0%** (1d) / **0.5%** (4h); volume-at-price = `prism.price_matrix` (body uniform, wicks
tapering); value area = `prism.value_area` (POC-anchored greedy expansion to **70%**); POC = the
max-volume bin centre. `SMA200` = 200-bar SMA of the **daily** close, mapped as-of the last
closed daily bar on 4h; state UP = `close > SMA200`, DN otherwise.

### C1 — stacked balances
- **Window profile**: at bar t, the profile of bars `[t−W+1, t]`, **W = 20**; `VA_t = (val, vah)`,
  `POC_t`.
- **Balance at t**: `vah − val ≤ k·ATR_t`, **k = 3.0**, AND at least **B = 14** of the W closes
  lie inside `[val, vah]` (70% acceptance, mirroring the 70% value area).
- **Balance episode**: a maximal run of consecutive balance-true bars. Episode VA / POC = the
  values at its LAST balance-true bar (the fullest profile of that balance); episode start /
  end = first / last balance-true bar; episode high / low = max high / min low over the
  episode's bars.
- **Stack (UP)**: three episodes E1 < E2 < E3 with `val(E2) > vah(E1)` and `val(E3) > vah(E2)`
  (non-overlapping, ascending), each start within **G = 30** bars of the previous episode's end,
  and `start(E1) ≥ t − 120`. DOWN = mirror. E3 is the *current* episode: a stack is recognised
  at the first bar `t0` at which E3 is balance-true and non-overlapping with E2 (E3's VA at that
  bar is used for the recognition test; E3's running VA keeps updating while balance holds).
- **Signal variants** (one signal per stack per variant; a stack is "consumed" once E3 ends):
  - **V0 recognise** = `t0` (the literal "khi xuất hiện 3 vùng");
  - **V1 breakout** = the first bar `t > t0` with `close_t > vah_ref + 0.25·ATR_t`
    (price leaves the third area with the trend), `vah_ref` = E3's running VA high as of `t−1`,
    frozen at the episode's last balance-true bar once the run has ended;
  - **V2 failed extension** = the first bar `t > t0` with `high_t > vah_ref + 0.25·ATR_t` and
    `close_t ≤ vah_ref` (an upthrust of the third area).
  V1/V2 are searched while E3 is balance-true or within 10 bars after its end; DOWN = mirror.
- **k-stack comparators**: the same machinery with 2 episodes (target = POC(E1)) and with 1
  episode (target = the episode's own POC; V1/V2 only, since "recognise" has no target below).
- **Outcome (claim)**: `revisit_H` = some bar in `(t, t+H]` has `low ≤ POC(E2)` (UP) /
  `high ≥ POC(E2)` (DOWN), **H = 20 / 40**. Distance `D = (close_t − POC(E2)) / ATR_t`.
- **Book (UP → SHORT; DOWN → LONG mirror)**: entry = next bar's open; **target = POC(E2)**;
  **stop = max(high over E3 from its start through t) + 0.35·ATR_t**; **time stop 40 bars**
  (exit at close); stop checked before target within a bar; gap-through fills at the open;
  entry-bar stops live. R = stop − entry. One trade per stack per variant; overlapping trades of
  the same symbol/variant are dropped (first wins).
- **C2 flag** on the C1 signal bar (see C2): recorded in `reason`, scored as a split.

### C2 — buying vacuum
- `delta5_t = Σ_{i=t−4..t} vol_i·(2·pos_i − 1)`, `pos = (close − low)/(high − low)`
  (the lab's delta proxy; klines carry no trade-level delta). **Top quintile** = `delta5_t ≥`
  the rolling 80th percentile of `delta5` over `[t−250, t−1]` (causal; bottom quintile for the
  mirror).
- **C2a (primary, as specified)**: top-quintile `delta5` AND bars `t, t−1, t−2` all **Dead**
  (prism engine). **C2b (declared alternative "uncoloured")**: top-quintile `delta5` AND bars
  `t, t−1, t−2` all `¬Harmony ∧ sz ≤ 0` (effort without result — closer to the words "nến lại
  không có màu" than Dead, which requires *small* volume).
- **"At the top"**: the 20-bar high `max(high[t−19..t])` was printed in `[t−2, t]` and
  `close_t ≥ that high − 1.0·ATR_t`; state UP. Mirror: at the bottom, state DN.
- **Conditional on C1**: within C1 signals, split by C2a / C2b true in `[t−2, t]`.
- **Unconditional**: all at-the-top bars with C2 true (dedupe: first in any 5-bar window);
  outcome `exh_20` = some bar in `(t, t+20]` has `low ≤ close_t − 1.5·ATR_t` (UP; mirror DN),
  plus the mean 20-bar forward log return (sign-adjusted so that "exhaustion" is positive).
  **Null**: count-matched random at-the-top bars of the same symbol, period and state **without**
  C2 (200 draws) — the local-high null.

### C3 — time node as magnet
- **Time-at-price** at t: over bars `[t−120, t−1]`, `T[bin]` = number of bars whose `[low, high]`
  overlaps the bin. **Node bins** = local maxima of `T` (±2 bins) with `T ≥` the 90th percentile of
  `T` over bins with `T > 0` (top decile). Node level `L` = bin centre. Adjacent node bins are one
  node (its max bin).
- **Breakout event (UP)** at t: a node `L` with `close_{t−1} < L + 1.5·ATR_t`,
  `close_t ≥ L + 1.5·ATR_t`, and `L` touched in `[t−20, t−1]` (some bar with `low ≤ L ≤ high`).
  Nearest such node below `close_t` if several. DOWN = mirror. Dedupe: first event per
  direction in any 10-bar window (raw count also printed).
- **Outcome**: `revisit_H` = some bar in `(t, t+H]` has `low ≤ L + 0.25·ATR_t` (UP; mirror DN),
  **H = 20 / 40 / 60**. Distance `d = (close_t − L)/ATR_t` (≥ 1.5 by construction).
- **Nulls** (200 draws per event, same symbol, same period): **N-dist (primary)** = a random bar
  `t'` in the same SMA200 state, pseudo-level `L' = close_{t'} − d·ATR_{t'}`, same revisit test;
  **N-move (secondary)** = the same with `t'` restricted to bars whose close-to-close move is
  `≥ 1.0·ATR_{t'}` in the event's direction (a big-move bar, no node) — separates "magnet" from
  "any 1.5-ATR excursion mean-reverts".

### C4 — unaccepted prints and single prints
- **UNACC** at t: `vol_t ≥ 4 × median(vol[t−30..t−1])` AND `high_t − low_t ≤ 1.0·ATR_{t−1}`.
- **SP-gap** at t: `[low_t, high_t] ∩ [low_{t−1}, high_{t−1}] = ∅` (the one-sided, causal
  reading of "no overlap with neighbours"; the bar is known at its close).
- **SP-fast** at t: `high_t − low_t ≥ 2.0·ATR_{t−1}` AND `|close_t − open_t| ≥ 0.7·(high_t −
  low_t)` (a fast pass-through — the author's "đi xuyên nhanh").
- Dedupe: first bar of each type in any 5-bar window. Direction of the level relative to the
  close: `d = (close_t − mid_t)/ATR_t`, `mid = (high_t + low_t)/2`, signed.
- **Outcome**: `revisit_H` = some bar in `(t, t+H]` has `low ≤ mid_t ≤ high`, **H = 20 / 40**.
- **Nulls**: N-dist (primary) and N-move as in C3, with the signed pseudo-level
  `L' = close_{t'} − d·ATR_{t'}` and the same touch test (`low ≤ L' ≤ high`).

### Price-only controls (G2g) for the C1 book
- **"3 up-steps → fade"**: block means `m1, m2, m3` of closes over `[t−59, t−40]`, `[t−39, t−20]`,
  `[t−19, t]`; staircase if `m2 − m1 ≥ θ·ATR_t`, `m3 − m2 ≥ θ·ATR_t`, `close_t ≥ m3`;
  `θ ∈ {1, 1.5, 2, 3}` chosen by FULL trade-count match to the C1 V0 book; dedupe 20 bars.
  Fade: short next open, target `m2`, stop `max(high[t−19..t]) + 0.35·ATR_t`, cap 40 bars.
  Mirror for down-staircases. Its lift vs its own geometry-matched same-state null is the G2g
  reference: ratio `lift_control / lift_C1 ≥ 0.70` (only when `lift_C1 > 0`) → KILL 4.
- **"Extremes continue"**: the C1 signal traded WITH the trend (long at next open, target
  `entry + D·ATR`, stop `entry − s·ATR` with `D, s` the fade's target / stop distances), same
  null construction. Reported beside the fade.

## 3. NULLS (rule 7k: count- and geometry-matched; rule 7l: same SMA200 state)

- **C1 revisit**: for every signal, 200 random bars `t'` of the same symbol, same period, same
  SMA200 state; pseudo-target `POC' = close_{t'} − D·ATR_{t'}`; same `revisit_H` test. Lift =
  P(revisit | signal) − mean over draws of P(revisit | null). Also the unconditional-state
  version (N1, any bar) for the N2 − N1 gap.
- **C1 book**: per real trade, 200 random same-state bars `t'`; null trade = same side, entry
  `open_{t'+1}`, stop `entry + s·ATR_{t'}`, target `entry − D_e·ATR_{t'}` with `s, D_e` the real
  trade's stop / target distances in ATR; same exits, costs, funding. Null expectancy = mean per
  draw over the count-matched trades → 200-draw mean, p95; lift CI = bootstrap (2000, trade
  level) and symbol-cluster bootstrap (500) of the book minus the null mean. Rule 7g: crash-strip
  = drop the top-20 R from the book AND from every draw, read the stripped lift. Rule 7h: every R
  with bps/trade. Hold and turnover of the null printed beside the book's.
- **C2 / C3 / C4**: as declared in §2.
- Bootstrap CIs for all rate lifts: event-level (2000) and symbol-cluster (500).

## 4. THE BAR (frozen)

**C1 book** (E-primary = the frozen exits, next-open, NET 5 bps + funding, vs the same-state
geometry-matched null): **B1** lift ≥ **+0.25R** with 95% CI > 0 in BOTH halves; **B2**
cross-symbol: ≥ 3 of 4 majors with lift > 0 and n ≥ 15 each (FULL), else the symbol-cluster CI
of the ALL-pool lift > 0; **B3** G2g ratio < 0.70; **B4** DSR > 0.95 on the TEST per-trade R
series with `n_trials = 12` independent C1 book cells (3 variants × 2 sides × 2 TFs) and the
nested count printed (7j); **B5** gross lift > 0; **B6** dead band (7e): a half with |lift| < 0.1R
and CI covering 0 is INCONCLUSIVE; **B7** crash-strip lift vs stripped null > 0. TEST n < 15 →
PARKED (n-blocked), never KILL.
Mapping: all pass → PROMISING · B5 fails → KILL 1 · B5 passes, B1 fails on NET only → KILL 2 ·
B7 fails → KILL 3 · B3 fails → KILL 4 · lift ≤ 0 with the continuation book > 0 → KILL 1
("extremes continue", recorded as such) · positive both halves but B1 not met → PARKED · sign
flip with both |lift| > 0.3R → KILL 1.
**C1 claim (rate)**: lift of `revisit_40` vs the same-state distance-matched null ≥ **+10 pp**
with CI > 0 in both halves → the claim "holds as measured" (a statement, not a book); else
"does not hold". The 1-/2-/3-stack lifts are printed for the "asymmetry grows" reading.
**C2**: as a C1 split — (C2-true expR − C2-false expR) ≥ +0.25R, CI > 0, both halves, n ≥ 15 in
each cell; unconditionally — `exh_20` lift vs the local-high null ≥ +10 pp, CI > 0, both halves
→ TRANSFERS-AS-SIGNAL; else KILL. n-blocked → PARKED.
**C3 / C4** (not books): `revisit_H` lift vs N-dist ≥ **+10 pp** with CI > 0 in both halves at
the primary horizon (**H = 40**), AND lift vs N-move > 0 in both halves → **TRANSFERS-AS-EXIT-RULE**
(usable as a target / exit rule); lift vs N-dist passes but vs N-move ≤ 0 → KILL 4 ("magnet" =
big-move mean reversion); else KILL 1. n < 30 in a half → PARKED (n-blocked).
Verdict vocabulary: KILL (1–5) / PARKED / FORWARD-ONLY / PROMISING / TRANSFERS-AS-SIGNAL /
TRANSFERS-AS-EXIT-RULE. The shipped model's `status_tag` = the C1 book verdict (1d, V0 primary).

## 5. BATTERY

Per claim: TRAIN / TEST / FULL, per-year (2020–2026), majors sub-pool and per-major, 1d primary /
4h secondary, event-level and symbol-cluster CIs, N2 − N1 gap where both exist. C1 book: fees
0 / 1.5 / 5 / 10 / 16.4, funding on/off, crash-strip, exit-reason mix, hold, MFE, three signal
variants, k-stack comparators, G2g control, continuation comparator, C2 split. Parameter
alternatives (nested, one at a time, C1 V0 1d only): **W = 10 / B = 7** ("fast" areas — the ZEC
areas are ~2 weeks), **k = 2.0**, **k = 4.0**; C3: breakout **1.0·ATR**; C4: volume **3×**.
Faithfulness (§6). Clustering share (7l) printed for C1 and C3.

## 6. ZEC FAITHFULNESS CHECK (discovery observation; excluded from every statistic)

On ZECUSDT 1d through 2026-09-22: list the balance episodes the C1 detector finds from
2026-07-01 (start / end, VA, POC), whether a 3-stack is recognised and on which bar, the V1/V2
bars if any, and the "prior balance POC" the detector would print (the author says ≈ 1,000). Also
the C2a / C2b flag on the last bars, the C3 nodes / events and C4 bars in 2026-09. Reported
verbatim, with the W = 10 alternative beside it; whichever fires is reported, neither is chosen
post hoc.

## 7. MULTIPLICITY AND SIGNAL COUNTS

Primary cells: C1 book 12 (3 variants × 2 sides × 2 TFs); C1 rate 24 (× H 20/40); k-stack 16;
C2 8 (2 readings × conditional/unconditional × 2 TFs); C3 12 (3 H × 2 dir × 2 TF); C4 12 (3
types × 2 H × 2 TF); controls 8; parameter alternatives 5. ≈ 97 cells. Expected chance passes of
a 5%-shaped bar with CI > 0 in both halves: ≈ 0.25 over 97. One passing cell is the null result.

Signal-only counts (pre-freeze pass `scratch/count.py` → `scratch/out_count.txt`, no outcomes;
73 symbols, 392 symbol-years on 1d / 402 on 4h): balance-true share of bars 0.67 (1d) / 0.69
(4h), episodes 23 / 130 per symbol-year, mean episode length 10.8 / 11.7 bars. C1 3-stacks
(k ≥ 3): V0 **239** (1d) / **1,146** (4h), V1 134 / 652, V2 109 / 604; 2-stacks V0 1,971 /
11,299; lone balances V1 6,437 / 37,212. C3 events after the 10-bar dedupe **6,623** (1d) /
**38,623** (4h), median distance 1.74 ATR. C4: UNACC 314 / 1,201; SP-gap **1** / 16 (empty on
24/7 perps — F6 as expected, reported as n-blocked); SP-fast 1,921 / 15,030. C2 unconditional at
the top: C2a 53 / 181 (near-empty — F4), C2b 868 / 2,983; at-the-top share of bars 5.5%.
No parameter was changed after seeing these counts.

## 8. EXPECTED FAILURE MODES (before the first number)

F1 C1 on 1d is n-blocked: three non-overlapping 20-bar balances within 120 bars is a specific
staircase; 4h carries the n. **F2 (most likely)** C1 `revisit_40` ≈ the same-distance null: a
1–3 ATR pullback after a run-up is ordinary; lift inside ±5 pp. F3 the C1 fade book is
negative — "extremes continue" (lab ×4): the stop above the top area is hit before POC(E2), and
the continuation comparator is the positive one. F4 C2a (Dead ∧ top-quintile delta) is
near-empty; C2b carries n and moves nothing. F5 C3 revisit rates are high in absolute terms
(60–80% within 60 bars) but equal to distance-matched random levels; the lift vs N-move ≤ 0 →
"magnet" = mean reversion of any excursion. F6 C4 UNACC midpoints sit ~0.3 ATR from the close
and are revisited ~90% of the time by event and null alike; SP-gap is near-empty on 24/7 perps
(1d); SP-fast reverts like any big bar (N-move ≈ event). F7 TRAIN/TEST sign flips carried by
2021 / 2024 alt pumps. F8 ZEC: with W = 20 the detector does not find three areas in six weeks
(the author's areas are ~2 weeks); W = 10 or 4h marks them — the parameters, not the claim,
decide the faithfulness; reported as is. F9 (interesting) C3 clears both nulls at +10 pp → the
time node is a usable target rule (TRANSFERS-AS-EXIT-RULE) even though nothing here is an entry.

## 9. DELIVERABLES

`PREREG.md` + `.sha256`, `claims.py` (campaign wrapper importing the detectors from
`hlbot/signals/prism_claims.py` — single source of truth, never copied),
`harness.py`, `out_run.txt` (single run), `results.csv`, `verdict.json`, `DISCLOSURES.md`,
`FINDINGS.md` (one section per claim: quote, operationalisation, number vs null, one-line
verdict; ZEC check; "Cho user"), `hlbot/signals/prism_claims.py` (`StackedBalanceModel` — C1
book on 1d closes, C2 flag in `reason`, `status_tag` = C1 verdict), `tests/test_prism_claims.py`
(3-step staircase, time-node / revisit logic, causality; no network). Ruff clean. No commits.
