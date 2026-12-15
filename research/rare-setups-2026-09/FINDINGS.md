# FINDINGS — campaign `rare-setups-2026-09` (rare, strict, high-payoff entries)

**Stage: Tier-1 / STAGE 1.** Nothing here is validated, deployable or a recommendation.
Pre-registration frozen 2026-09-16 before any number
(`PREREG.sha256` = `efdbb52ebae1a430576c8091ddf4abd56d1ca68c2367d2ea6d4a169d2e13ec48`).
Deviations: `DISCLOSURES.md` (13 entries; **D1, D4, D5 material**). Full log: `out_run.txt`.

## 0. VERDICT

**0 of 7 setups clear the frozen bar. The question "which rare pattern has the best R:R?" has a
measured answer, and it is not a pattern: it is the exit.**

| Look | What it is | Verdict | Kill-type |
|---|---|---|---|
| **S1** first pullback to the SMA200 | the most-cited trend entry there is | **KILL** | **1** — −0.17R *below* a random entry using the same stop and exit, negative in both halves and **gross** (−0.223R at zero fees) |
| **S2** long-compression breakout | strictest version of the only entry info the lab has | **PARKED (n-blocked)** | — largest lift in the family (+0.32 / +0.36R) but n = 51/34, neither half's CI excludes 0, payoff **1.16 < its null's 1.68**, DSR 0.07 |
| **S3** 20-week breakout | the extreme end of the Donchian curve | **KILL** | **4** — TRAIN lift +0.06R, and a trade-count-matched Donchian posts **4.2×** the book's TRAIN gap |
| **S4** Wyckoff Spring / SOS, daily | the lab's one un-killed PA structure | **PARKED** (forward-monitor) | — the only lift positive in **both halves** (+0.24 / +0.29R, CI > 0 both), **7/7 years**, Donchian redundancy **0.08**; but payoff **1.84 < null 1.95**, ~zero on the 4 majors (+0.05R, n=64), DSR ≈ 0 |
| **S5** capitulation exhaustion | declared control, negative prior | **KILL** | **1** — −0.09R; the funding-gated version is **worse** (−0.34R at z ≤ −2). "Extremes continue", confirmation **#8** |
| **S6** regime-flip confirmation | the #014 franchise entry, as anchor | **KILL** | **4** — TRAIN lift **+0.005R**. The cross adds nothing over being long in the regime, which is exactly what #014's "DD-reduction, not return" claim says |
| **S7** failed breakdown at a 60-day low | structural false break | **KILL** | **1** — TRAIN +0.19R → TEST **−0.30R**; textbook regime luck |

**The one-line answer.** Under an identical stop and an identical let-it-run exit, a **random**
entry already produces a payoff ratio of **1.79 (trailing) / 2.61 (3R target) / 3.80 (60-bar time
stop)**. Of the ten setup × timeframe cells tested, **seven have a payoff ratio BELOW their own
matched random-entry null** — and the only three that beat the null on payoff (S1 1d 2.14 vs
2.01, S1 4h 1.64 vs 1.13, S7 4h 1.47 vs 1.34) are all **loss-making**. Put the other way:
**every setup that beats random on expectancy (S2, S3, S4, S6 — 4 of 4) has a payoff ratio worse
than random.** Where a rare entry does carry information, it pays in **hit-rate**, never in R:R.

---

## 1. WHAT WAS RUN

Binance USDⓈ-M perps, **73 symbols** (every USDT perp onboarded ≤ 2021-06-01 and still trading —
D1; the frozen gate universe BTC/ETH/SOL/XRP is reported separately in §K), **2020-01-01 →
2026-08-31**, TRAIN 2020-01→2023-12 / TEST 2024-01→2026-08. Timeframes 1d (all setups) and 4h
(S1/S2/S7). Long only.

Detectors: `setups.py`, shipped as `hlbot/signals/rare_setups.py` and verified bar-for-bar
against it (**730 comparisons, 0 mismatches**, D12). S4 imports the repo's own
`wyckoff_gates.detect_spring_long` / `detect_lps_long` and `volume_profile` unmodified.

Three exits, applied **identically to book and null**: **E1** structural stop then a 3×ATR
trailing stop armed at +1R (primary); **E2** 1R stop / 3R target; **E3** stop + 60-bar time exit.
One stop formula everywhere — `min(low, K days) − 0.35×ATR` — so book and null carry the **same R
units**. Entry at the next bar's open; taker 5 bps/side + Binance funding; GROSS = zero of both.

Two nulls, 200 draws each, matched per symbol on trade count and run through the same exit
machinery: **N1** random bars anywhere, **N2 (primary)** random bars satisfying only the setup's
*regime precondition* — which makes N2 simultaneously the **#014 trend-overlay redundancy
control**. Beating N2 means adding information beyond "be long in an uptrend".
*Limitation, declared in PREREG §4:* S4, S5 and S6 have no regime precondition, so for them
**N2 ≡ N1** and the franchise control is carried instead by the exposure-overlap diagnostic
(§E: S4 spends 32% of its trade-bars inside SMA200-UP, so it is not a franchise proxy) — a
state-distribution-matched null would be the stricter test and was not run.

**30 primary cells** (10 setup×tf × 3 exits); **7 independent signal families**.

---

## 2. §A — THE FROZEN BAR: 0 of 7

Primary exit E1, next-open entry, NET (5 bps + funding), pooled, vs N2.

| setup | tf | n | tr/yr/sym | hit | payoff | **N2 payoff** | expR | **lift TRAIN** | **lift TEST** | bps/trade | N2 bps | B1 | B2 | B3a | B3b | B5 | B6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 1d | 291 | 0.74 | .230 | 2.14 | 2.01 | −0.259 | −0.039 | −0.220 | −692 | −178 | ✗ | ✗ | ✓ | ✗ | n/a | ✗ |
| S1 | 4h | 266 | 0.70 | .289 | 1.64 | 1.13 | −0.232 | −0.148 | −0.159 | −368 | −135 | ✗ | ✗ | ✓ | ✗ | n/a | ✗ |
| S2 | 1d | 85 | 0.33 | .624 | **1.16** | 1.68 | +0.316 | **+0.316** | **+0.362** | +729 | +115 | ✗(CI) | ✗ | ✓ | ✗ | ✓ | ✗ |
| S2 | 4h | 84 | 0.33 | .631 | **0.96** | 1.05 | +0.191 | +0.268 | +0.269 | +225 | −128 | ✗(CI) | ✗ | ✓ | ✗ | ✓ | ✗ |
| S3 | 1d | 305 | 0.78 | .551 | **1.07** | 1.39 | +0.131 | +0.060 | +0.408 | +510 | −197 | ✗ | ✗ | ✓ | ✗ | **✗** | ✗ |
| S4 | 1d | 1238 | **3.16** | .427 | **1.84** | 1.95 | +0.197 | **+0.242** | **+0.291** | +307 | −132 | ✗(0.008) | ✗ | ✓ | **✓** | ✓ | ✗ |
| S5 | 1d | 338 | 0.86 | .308 | 1.69 | 2.83 | −0.155 | −0.222 | +0.061 | −382 | −80 | ✗ | ✗ | ✓ | ✗ | n/a | ✗ |
| S6 | 1d | 219 | 0.58 | .498 | **1.35** | 1.63 | +0.144 | **+0.005** | +0.312 | +226 | −116 | ✗ | ✗ | ✓ | ✗ | dead band | ✗ |
| S7 | 1d | 144 | 0.38 | .306 | 1.40 | 2.93 | −0.251 | +0.187 | −0.303 | −458 | −147 | ✗ | ✗ | ✓ | ✗ | n/a | ✗ |
| S7 | 4h | 171 | 0.48 | .368 | 1.47 | 1.34 | −0.074 | +0.287 | −0.087 | −77 | −143 | ✗ | ✗ | ✓ | ✗ | n/a | ✗ |

B1 = lift ≥ +0.25R with 95% CI > 0 in both halves · B2 = TEST payoff ≥ 2.0 · B3a/b = rarity
band (D4) · B5 = Donchian redundancy < 70% · B6 = DSR > 0.95. **B2 is failed by every single
cell that makes money** — that is the campaign's result, not a footnote.

---

## 3. §B — THE CENTREPIECE: HOW MUCH OF THE R:R IS THE EXIT?

What a **random** entry earns, pooled over all cells, using each setup's own stop and each exit
(N2, FULL sample, net of 5 bps + funding):

| exit | random-entry expR | random-entry hit | **random-entry payoff** | mean hold |
|---|---|---|---|---|
| **E1** structural stop + 3×ATR trail armed at +1R | −0.072R | 34.6% | **1.79** | 35 bars |
| **E2** 1R stop / 3R target | −0.076R | 25.8% | **2.61** | 49 bars |
| **E3** structural stop + 60-bar time exit | **+0.062R** | 24.8% | **3.80** | 32 bars |

Read E3 slowly: a **coin-flip entry** with a structural stop and a 60-bar time exit posts a
realised **3.8 : 1 payoff and a positive expectancy**, on the same symbols, the same period and
the same costs as everything else in this campaign. Every "my setup wins 3R and only risks 1R"
claim has to be read against that row, not against zero.

The corresponding comparison per setup (E1, FULL):

| setup | book payoff | N2 payoff | book hit | N2 hit | verdict on the R:R claim |
|---|---|---|---|---|---|
| S1 1d | 2.14 | 2.01 | .230 | .301 | better R:R than random — **and loses 692 bps/trade** |
| S2 1d | 1.16 | 1.68 | .624 | .385 | **worse** R:R; the edge is +24pp of hit-rate |
| S3 1d | 1.07 | 1.39 | .551 | .380 | **worse** R:R; +17pp hit-rate |
| S4 1d | 1.84 | 1.95 | .427 | .311 | **worse** R:R; +12pp hit-rate |
| S6 1d | 1.35 | 1.63 | .498 | .362 | **worse** R:R; +14pp hit-rate |
| S5 1d | 1.69 | 2.83 | .308 | .243 | worse R:R **and** negative expectancy |
| S7 1d | 1.40 | 2.93 | .306 | .230 | worse R:R **and** −0.25R |

And the exit, not the entry, sets the shape: the *same* S4 entries post payoff **1.84 (E1) /
2.78 (E2) / 3.85 (E3)** and expectancy **+0.197 / +0.196 / +0.513R**. Changing only the exit
moves the payoff ratio by 2.1× and the expectancy by 2.6× — a bigger swing than the difference
between the best and worst entry in this campaign.

*Why the "better stop = better R:R" intuition fails here.* It is not that these setups have
tighter stops: the book's stop width is **wider** than the null's in 8 of 10 cells (S3 38.7% vs
25.2% of price; S6 35.3% vs 19.1%; S5 23.1% vs 9.7%). A strict setup buys you a *higher
probability of the trade working*, and pays for it with a stop that sits further away.

---

## 4. §C — SETUP vs NULL: THE EXPECTANCY LIFT, BOTH HALVES

| setup | tf | TRAIN n | TRAIN lift | CI lo | pct | TEST n | TEST lift | CI lo | pct |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 1d | 123 | −0.039 | −0.629 | .46 | 168 | **−0.220** | −0.372 | .04 |
| S1 | 4h | 127 | −0.148 | −0.435 | .08 | 139 | −0.159 | −0.428 | .09 |
| S2 | 1d | 51 | **+0.316** | −0.042 | .88 | 34 | **+0.362** | −0.033 | .96 |
| S2 | 4h | 49 | +0.268 | **+0.030** | .96 | 35 | +0.269 | −0.005 | .92 |
| S3 | 1d | 167 | +0.060 | −0.117 | .69 | 138 | +0.408 | +0.219 | 1.00 |
| **S4** | **1d** | **627** | **+0.242** | **+0.060** | **.99** | **611** | **+0.291** | **+0.162** | **1.00** |
| S5 | 1d | 184 | −0.222 | −0.425 | .17 | 154 | +0.061 | −0.160 | .64 |
| S6 | 1d | 112 | +0.005 | −0.201 | .53 | 107 | +0.312 | +0.041 | .95 |
| S7 | 1d | 56 | +0.187 | −0.250 | .75 | 88 | **−0.303** | −0.490 | .08 |
| S7 | 4h | 75 | +0.287 | −0.029 | .96 | 96 | −0.087 | −0.282 | .29 |

`pct` = the book's percentile inside its own 200-draw null distribution. **S4 is the only row
whose CI excludes zero in both halves.** S7 is the clean regime-luck corpse (+0.19 → −0.30).
S6 is the clean redundancy corpse: in TRAIN, the franchise entry is worth **+0.005R** over simply
being long at a random moment in the same regime.

---

## 5. §D — G2g REDUNDANCY (count-matched Donchian, same stop, same exit, same null)

Scoreable only where the book's gap is positive and the count match landed within 50% (rule 7k,
D10):

| cell | period | Donchian N | n control | n book | control lift | book lift | **redundancy** |
|---|---|---|---|---|---|---|---|
| **S4 1d** | TRAIN | 10 d | 687 | 627 | −0.011 | +0.242 | **−0.05** |
| **S4 1d** | TEST | 10 d | 611 | 611 | +0.018 | +0.291 | **0.06** |
| **S4 1d** | FULL | 10 d | 1298 | 1238 | +0.022 | +0.197 | **0.08** |
| **S3 1d** | TRAIN | 200 d | 175 | 167 | **+0.252** | +0.060 | **4.23** |
| S3 1d | FULL | 200 d | 338 | 305 | +0.125 | +0.216 | 0.58 |
| S2 4h | FULL | 4200 bars | 86 | 84 | +0.065 | +0.250 | 0.26 |
| S2 1d | FULL | 700 d | 63 | 85 | −0.388 | +0.285 | −1.36 |
| S6 1d | TRAIN | 300 d | 124 | 112 | +0.135 | +0.005 | *dead band* (D10) |

**S4 is not a breakout in disguise** — a trade-count-matched channel breakout reproduces 5-8% of
its gap, the cleanest redundancy result this lab has produced on a PA family (P&F's was 104%).
**S3 is** — in TRAIN a plain 200-day Donchian beats it four-fold, which is kill-type 4 and the
`pnf-2026-09` lesson repeating.

---

## 6. §E — THE REST OF THE BATTERY (none of it rescues, none of it kills alone)

- **Entry bracket (rule 7i).** S4 FULL: sig_close +0.197 / next_open +0.197 / next_close +0.182;
  TEST +0.117 / +0.116 / +0.082. S2 1d FULL: +0.316 / +0.316 / +0.274. **Both brackets' lower
  ends are positive** — these are not fill-optimism artifacts, which is the same clean result
  P&F produced.
- **Costs (G2b).** Nothing here is cost-sensitive: S4 expR runs 0.205 (0 bps) → 0.197 (5) →
  0.177 (16.4). Funding is 3-108 bps/trade; the longest-held books pay most (S2 1d and S3 1d:
  107 bps). **No kill-type 2 anywhere** — these R units are simply too large for fees to matter,
  which is itself a warning that R is a bad unit here (rule 7h; money columns are in §A).
- **Crash-strip vs a crash-stripped null (rule 7g).** Dropping the top 20 trades from **both**
  sides *increases* the lift for every positive cell: S2 1d +0.285 → **+0.467**, S3 +0.216 →
  +0.323, S4 +0.273 → **+0.261**, S6 +0.190 → +0.294. **Not kill-type 3.** (Read against zero
  instead of against the stripped null, S2/S3/S6 would all have "died" — the exact false kill
  rule 7g exists to prevent.)
- **Concentration (G2d).** Leave-one-symbol-out on the pooled expectancy: S4 stays in
  **[0.176, 0.210]** around 0.197 across all 73 symbols; S2 1d [0.249, 0.370]; S3 [0.108, 0.147].
  No single coin carries any of them.
- **Liquidity cut (G2d).** By symbol-median dollar volume, S4's lift is **monotone increasing**
  (T1 low-ADV +0.16 → T2 +0.26 → T3 high-ADV +0.38) — the opposite of the `wyckoff-cohorts`
  result that the daily Wyckoff edge lived only below $1M. But the top tercile's median ADV is
  $139M, and at the very top (the 4 majors, §K) the lift collapses to **+0.05R on n = 64**. So:
  rising in liquidity across the alt universe, absent on the mega-caps.
- **Clustering (rule 7l cousin).** 47-80% of book trades fall in a 3-day window shared by ≥3
  symbols (S4: **80%**). The cluster bootstrap over symbols is reported everywhere
  (`cboot`: S4 lower bound +0.166), but **time clustering is not bootstrapped** — the effective
  independent sample for every cell in this campaign is materially smaller than its n.
- **Exposure overlap with #014.** Share of book trade-bars sitting inside SMA200-UP: S4 **32%**,
  S7 22%, S5 39% — genuinely outside the franchise; S3 83%, S2 78-82% — mostly inside it.

---

## 7. §F — S4, THE ONE LEAD, READ PROPERLY

S4 is the only cell with a lift positive in both halves whose CI excludes zero, it is **7/7
positive by calendar year** (+0.32, +0.68, +0.15, +0.42, +0.49, +0.26, +0.40 for 2020…2026, n
21-343 per year), it is the only cell inside the rarity band (3.16 trades/yr/symbol), and a
count-matched Donchian gets 8% of it. In money it is **+307 bps/trade net** against a matched
random entry's **−132 bps**, i.e. **+439 bps of excess per trade**.

Four things stop it being a candidate:

1. **It misses its own frozen bar on TRAIN by 0.008R** (+0.242 vs +0.25). Reported as a fail,
   not re-read. It fails B2 outright (payoff 1.84 < 2.0, and below its own null's 1.95).
2. **DSR ≈ 0 at every budget.** The per-trade Sharpe is 0.067 against an expected-maximum-Sharpe
   under the null of 0.42 (7 trials) / 0.63 (30 trials). Nothing in this family survives
   multiplicity — the dispersion across the seven families is far larger than any single
   family's signal.
3. **It is absent where it would be tradable.** On the four majors the lift is +0.054R on n=64,
   and TEST alone is **−0.080R**. The edge lives in the alt tail, which is where this lab has
   twice before found Wyckoff edges that could not be executed.
4. **The mechanism is narrower than "Wyckoff".** Splitting the two gates: the **Spring** (poke
   below range support, reclaim into value) carries n = 1084, lift **+0.307R**; the **SOS/LPS**
   continuation carries n = 154, lift **+0.038R**. Nearly all of it is the Spring — which is a
   *failed-breakdown* structure. That sits uneasily beside S7 (also a failed breakdown, at a
   60-day low, with a trend filter) posting **−0.16R**, and beside seven prior "extremes
   continue" confirmations. Either the Spring's extra conditions (reclaim above the *volume*
   value area, a 60-bar range as context) are doing real work, or S4 is the one cell in 30 that
   luck was owed. **This campaign cannot tell those apart**, which is exactly why the verdict is
   PARKED with a forward monitor and not PROMISING.

---

## 8. §G — MULTIPLICITY, STATED PLAINLY

- Independent signal families: **7**. Primary cells: **30**. Printed rows: 1143.
- Cells clearing the frozen 6-criterion bar: **0**.
- Cells clearing B1 alone (the expectancy-lift criterion): **0** — the closest is S4, short by
  0.008R on one half, and S2 4h, whose TEST CI lower bound is −0.005.
- Expected by chance at a ~5%-shaped bar: ~0.35 over 7 independent trials, ~1.5 over 30 nested
  cells. **We found 0.** That is the honest reading: this family produced *less* than chance
  would hand you.
- DSR (both budgets, rule 7j): max **0.17** (S2 4h at n_trials = 7), 0.00-0.07 everywhere else.

---

## 9. §H — GRAVEYARD / REGISTRY ROWS THIS CAMPAIGN EARNS

| Corpse | Kill-type | Died of | Resurrect when | Source |
|---|---|---|---|---|
| "Rare strict setups have high R:R" (the general claim, 10 cells, 3 exits, 73 symbols) | 1 | A matched random entry under the same stop and exit posts payoff **1.79/2.61/3.80**; **7 of 10** setups score a payoff ratio **below** their own null, and **4 of 4** profitable setups do | never — this is a measurement of the exit, re-usable as a baseline | `rare-setups-2026-09/FINDINGS.md` §B |
| First pullback to the SMA200 in an uptrend (S1), 1d + 4h | 1 | −0.17R vs matched random, negative in both halves and gross (−0.223R at zero fees); the classic "high R:R" profile (payoff 2.14) with a losing expectancy | no | §A, §C |
| 20-week / 140-day breakout, rare-filtered, with-trend (S3) | 4 | TRAIN lift +0.06R; a count-matched 200-day Donchian posts **4.2×** the book's TRAIN gap — `pnf` §B repeating | no (the Donchian family is closed) | §D |
| Capitulation exhaustion, −8% on 3× volume + reclaim (S5) | 1 | −0.09R vs its null; **the funding gate makes it worse** (z ≤ −1: −0.27R; z ≤ −2: −0.34R, n=58). "Extremes continue" **#8**, now with funding as a dose variable | no | §A, §I of `out_run.txt` |
| Regime-flip confirmation, 3 closes above SMA200 after 60 below (S6) | 4 | TRAIN lift **+0.005R** vs a regime-matched random entry — the franchise entry adds nothing beyond the franchise's exposure | no; it stays what #014 says it is: exposure management | §C |
| Failed breakdown at a 60-day low, reclaim ≤ 2 bars, with-trend (S7), 1d + 4h | 1 | TRAIN +0.187R → TEST −0.303R; the 4-major sub-book's lift is −0.69R (n=10) | no | §C, §K |
| Long-compression breakout, lowest-decile Donchian-40 width ≥15d then break (S2) | **PARKED (n-blocked)** | n = 85 in 6.7 years across 73 symbols; lift +0.32/+0.36R both halves but neither CI excludes 0; payoff 1.16 < null 1.68 | a universe wide enough (or a window long enough) to give n ≥ 150 per half | §A, §C |
| Wyckoff Spring / SOS on daily bars (S4) | **PARKED** + forward monitor | misses B1 by 0.008R on TRAIN, fails B2 (payoff 1.84 < null 1.95), DSR ≈ 0, ~zero on the 4 majors | forward evidence from 2026-09 onward, or a G4 repro that separates the Spring's value-area condition from luck | §F |

**Reusable facts (not corpses).** (a) The **free-lunch table** (§B) is now this lab's baseline
for any future claim about realised R:R — quote it before quoting a payoff ratio. (b)
`hlbot/signals/rare_setups.py` is causal, tested (46 tests) and verified identical to the
research detectors; any future question about these seven shapes is a drop-in. (c) The harness's
**matched random-entry null under an identical exit** (`harness.run_exit` + `null_raw`) is the
piece this lab was missing and should be reused by every future entry-timing campaign.
(d) The `wyckoff_gates` + `volume_profile` detectors work unmodified on daily bars.

---

## 10. §I — CHO USER (tiếng Việt)

**Câu hỏi:** *"Tìm pattern nào chặt chẽ, vào được ít lệnh, nhưng đã vào thì tỉ lệ RR ăn cao."*

**Trả lời thẳng: tỉ lệ R:R cao KHÔNG đến từ pattern — nó đến từ cách THOÁT lệnh.** Và khi đã đo
đúng, **không có pattern nào trong 7 cái đạt chuẩn đóng băng.**

**1. Con số quan trọng nhất của cả campaign.** Vào lệnh **NGẪU NHIÊN** (bốc đại một cây nến, cùng
coin, cùng giai đoạn, cùng cắt lỗ theo cấu trúc, cùng phí + funding) cho ra:

| Cách thoát | Tỉ lệ thắng | **R:R thực hiện** | Kỳ vọng |
|---|---|---|---|
| Trailing 3×ATR sau khi lãi 1R | 34,6% | **1,79** | −0,07R |
| Chốt 3R / cắt 1R | 25,8% | **2,61** | −0,08R |
| Cắt lỗ + thoát sau 60 nến | 24,8% | **3,80** | **+0,06R** |

Đọc kỹ dòng cuối: **vào lệnh bằng tung đồng xu**, đặt cắt lỗ dưới đáy gần nhất, giữ 60 phiên rồi
thoát → R:R **3,8 : 1** và kỳ vọng hơi dương. Vậy nên bất kỳ ai khoe "setup của tôi ăn 3R, lỗ 1R"
thì con số đó **chưa chứng minh được gì cả** — phải so với dòng này, không phải so với số 0.

**2. Bảy setup, đo so với chính cái null đó.** 7/10 ô có **R:R THẤP HƠN** vào ngẫu nhiên. Ba ô có
R:R cao hơn ngẫu nhiên thì **cả ba đều lỗ**. Nói ngược lại cho rõ: **4/4 setup kiếm được tiền thì
đều có R:R tệ hơn ngẫu nhiên** — chúng thắng bằng **TỈ LỆ THẮNG** (cao hơn 12-24 điểm phần trăm),
không bằng R:R. Đây là điều trái ngược trực giác nhất mà campaign này đo được, và nó trả lời trực
tiếp câu hỏi của anh.

**3. Từng setup:**
- **Hồi về MA200 lần đầu trong xu hướng tăng (S1)** — setup kinh điển nhất — **LỖ**: −0,26R/lệnh,
  **−692 bps/lệnh**, âm ở cả hai nửa và âm cả khi **miễn phí**. Nó có R:R đẹp (2,14) đúng như sách
  nói, nhưng thắng chỉ 23% nên tổng vẫn lỗ. → GIẾT.
- **Bắt đáy sau nến sập ≥8% volume gấp 3 (S5)** — **LỖ**, và **lọc thêm funding cực âm thì càng
  lỗ nặng hơn** (z ≤ −2: −0,34R). Đây là lần thứ **8** lab xác nhận "cực đoan thì đi tiếp". → GIẾT.
- **Thủng đáy 60 ngày rồi thu hồi (S7)** — TRAIN +0,19R, TEST **−0,30R**. Đảo dấu giữa hai nửa =
  ăn may theo chu kỳ. → GIẾT.
- **Cắt lên MA200 sau 60 ngày ở dưới (S6)** — chính là điểm vào của hệ thống #014 đang chạy thật.
  Lift ở TRAIN = **+0,005R**, tức là **bằng 0**: cái cú cắt lên đó không thêm thông tin gì so với
  việc cứ long bừa trong cùng trạng thái xu hướng. Đúng như #014 vẫn tự nhận: nó quản trị rủi ro,
  không tạo ra lợi nhuận. → GIẾT (trùng lặp).
- **Phá vỡ đỉnh 20 tuần (S3)** — ở TRAIN, một cái kênh Donchian 200 ngày tầm thường **ăn gấp 4,2
  lần** phần hơn của nó. → GIẾT (trùng lặp), lặp lại đúng bài học P&F.
- **Phá vỡ sau nén dài (S2)** — phần hơn **lớn nhất** họ (+0,32 / +0,36R hai nửa, +729 bps/lệnh)
  nhưng **chỉ 85 lệnh trong 6,7 năm trên 73 coin**, khoảng tin cậy không loại được số 0 ở cả hai
  nửa, và R:R chỉ 1,16 (thua null 1,68). → **TREO vì thiếu mẫu**, không giết.
- **Wyckoff Spring/SOS trên nến ngày (S4)** — ô sáng giá duy nhất: dương ở **cả hai nửa** với
  khoảng tin cậy loại được 0, **dương 7/7 năm**, Donchian chỉ tái tạo **8%**, +439 bps/lệnh so với
  vào ngẫu nhiên, và là setup **duy nhất** nằm trong dải "ít lệnh nhưng đủ đo" (3,2 lệnh/năm/coin).
  **Nhưng:** trượt chuẩn TRAIN đúng 0,008R, R:R 1,84 vẫn **thua null 1,95**, DSR ≈ 0 (không sống
  nổi qua hiệu chỉnh đa phép thử), và **gần như biến mất trên 4 coin lớn** (+0,05R, TEST −0,08R) —
  tiền nằm ở đuôi altcoin. Thêm nữa, 87% phần hơn đến từ **Spring** (thọc thủng đáy vùng tích luỹ
  rồi thu hồi vào "value"), chứ không phải từ SOS. → **TREO + theo dõi forward**, chưa phải ứng
  viên.

**4. Vậy nên làm gì?** Nếu anh muốn "ít lệnh, R ăn lớn": thứ tạo ra R lớn là **để lệnh chạy** (giữ
lâu, trailing rộng hoặc thoát theo thời gian) chứ không phải tìm mẫu hình chuẩn hơn. Điều một
pattern chặt chẽ **thật sự** mua được cho anh là **xác suất lệnh đó chạy**, và cái giá phải trả là
lệnh dừng lỗ nằm xa hơn. Trong 7 mẫu đã thử, chỉ **Wyckoff Spring ngày** và **phá vỡ sau nén dài**
mua được thứ đó — và cả hai đều chưa đủ bằng chứng để đưa vào tiền thật (một cái thiếu mẫu, một
cái không sống qua DSR và biến mất trên coin lớn).

**5. Cần người quyết (PM):** (a) chấp nhận 8 dòng registry ở §H; (b) có mở monitor forward $0 cho
**S4-Spring trên nến ngày** (ngưỡng kích hoạt: lift so với null cùng cách thoát > +0,25R trên ≥150
lệnh forward, và > 0 trên nhóm coin ADV cao) hay đóng luôn hướng PA hiếm; (c) `hlbot/signals/
rare_setups.py` giữ lại (sạch, 46 test, đã gắn nhãn verdict) hay xoá — nó dùng lại được nếu sau
này muốn kiểm tra riêng điều kiện "thu hồi vào value area" của Spring, thứ duy nhất trong campaign
này chưa bị bóc tách.
