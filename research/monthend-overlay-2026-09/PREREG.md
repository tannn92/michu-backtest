# PRE-REGISTRATION — campaign `monthend-overlay-2026-09`

**Frozen 2026-09-03, BEFORE any signal / position / P&L computation on any series.**
Alpha Lab G0. Researcher: opus5 subagent. Adjudicator: PM (S0). Stage ceiling: **Tier-1 / STAGE 1**.

Nothing here is a live change, an order, or a recommendation to trade. Read-only public data.
No file under `hlbot/`, `configs/`, `data_store/` is written by this campaign.

---

## 1. QUESTION (the ONE claim being tested)

Campaign `vn-etf-overlay-2026-09` closed with a **disclosed post-hoc look** (its FINDINGS §8-5):
on E1VFVN30, checking the franchise-#014 rule **once a month** (last trading session of the
month, execute on the first session of the next month) instead of **every day** gave
Sharpe **0.898** vs the daily version's **0.753** and vs hold's 0.713, annual return **+13.63%**
(daily: +10.81%; hold: +13.71%), maxDD **−23.32%** (daily −38.03%, hold −47.67%) and **14**
switches in 9.65 years instead of 63.

That number was found **after** seeing that 35 of the daily book's 64 stints were ≤5-bar
whipsaws. It is one variant on one series in one window. This campaign asks:

> **Is a MONTHLY decision cadence a genuine improvement to franchise #014 — fewer whipsaws while
> keeping the drawdown-reduction claim — or is 0.898 a property of the E1VFVN30 window?**

The generalisation bar is fixed in advance: the improvement must point the **same way across
several markets and eras that were not the discovery series**, and it must **not** be specific to
the month-end date (see the offset test, §6-C-e — the single most important test in this file).

**Claim under test is still #014's claim: DRAWDOWN REDUCTION.** "Beats buy-and-hold on return"
is not a pass criterion here any more than it was in `research/trend-overlay-prereg.md`. What IS
newly claimed, and newly testable, is a **relative** statement: *M is not worse than D on Sharpe,
is much cheaper in turnover, and closes part of D's return gap to hold.*

## 2. MECHANISM (Foundation-Analyst field — required)

Two mechanisms, pulling in opposite directions; the campaign measures which dominates.

**(+) Sampling-rate mismatch.** #014's edge is time-series momentum: deep drawdowns are
**persistent, multi-month, autocorrelated** declines. The signal it reads (a 200-day average
crossing) therefore carries information at a *multi-month* horizon. Sampling that signal *daily*
adds no information about the multi-month state, but it does add every day's microstructure noise
as a fresh trading decision. Each false crossing costs a full round trip **plus** the re-entry lag.
Faber (2007), the paper the franchise descends from, rebalances **monthly** for exactly this
reason; daily checking is michu's own variation, not the literature's. Monthly sampling is a crude
low-pass filter on the decision, not on the signal — it should delete short whipsaws while leaving
the multi-month regime read intact.

**(−) Exit latency.** A monthly cadence can be up to ~21 sessions late leaving a falling market.
In a *fast* crash (VN 2026-01→03: −15.9% in 2.3 months; US 2020-02→03; crypto 2020-03) the daily
rule at least turns within days, whereas the monthly rule may hold the entire leg. The
drawdown-reduction claim is exactly the thing exit latency attacks. If the VN number came from
month-ends happening to land well relative to two bear markets, it will not survive other markets.

**Why the post-hoc could be luck even though the mechanism is real:** the M book on E1VFVN30 makes
**14 switches in 9.65 years** — its Sharpe is effectively estimated from ~7 round trips.
`vn-etf-overlay` FINDINGS §3-E2 already measured that merely changing the execution lag on the
*daily* book moves its Sharpe over 0.64–0.80 — a ±0.08 band from pure timing noise. A +0.145
Sharpe difference from 7 trades on 1 series sits barely outside that band.

## 3. GRAVEYARD-CHECK (`research/alpha-lab/registry/GRAVEYARD.md` + prior campaigns)

| Nearest corpse / prior result | Why this campaign is NOT a repeat |
|---|---|
| **Calendar / seasonality / day-of-week — KILL type 4** (`research/calendar-cycle-research.md`) | Those bet **on the calendar** ("long in October", "long good weekdays"). This campaign does not use the calendar as a signal at all: the signal is unchanged SMA200 price state; the calendar only sets *when the same rule is re-read*. The §6-C-e offset test exists precisely to kill this campaign if the month-end **date** (rather than the monthly **cadence**) is doing the work — i.e. it is built to detect the calendar corpse and die of it. |
| **Banding / speed frontier — `NOT-ADOPTED` 0/3 books** (`research/banding-speed-2026-08`) | Same *family* of question (turnover reduction) — and its result is prior evidence **against** this hypothesis: on HL cross-sectional books, rank-buffer/weight-band turnover cuts did not dominate in both halves. But that campaign banded a **cross-sectional L/S book's weights**; this one changes the **decision clock of a single-asset long/flat overlay**. Different book, different mechanism (there, banding suppresses rank churn; here, subsampling suppresses signal noise). The prior lowers the expected effect, and is quoted as such in §9. |
| **`vn-etf-overlay-2026-09` L19/L20 ±2%/±5% bands (declared sensitivity, both passed)** | Bands are a *price* hysteresis; monthly cadence is a *time* hysteresis. This campaign runs the ±2% band **on top of** the M cadence (variant `MB`) so the two are separable rather than confounded. |
| **F&G / breadth / dispersion overlays — KILL type 4 (redundant with franchise)** | Those proposed **new** overlays. This proposes no new alpha at all; it asks whether #014's existing rule is being *executed* at the wrong sampling rate. |
| **#014 trend-overlay — PASS, live-gated** (`research/trend-overlay-prereg.md`) | This is a franchise-amendment test against #014 itself as the control arm. #014 (daily, `D`) is the benchmark M must beat-or-match, alongside buy-and-hold. |

**What is genuinely new here:** the decision **clock** as the object of study, tested across five
markets, four decision cadences, six month-anchors and 21 fixed-cadence phases, with the
discovery series explicitly quarantined from the confirmation count.

## 4. DATA (frozen)

All read-only. Two series are fetched by this campaign into
`research/monthend-overlay-2026-09/scratch/daily/` (gitignored); everything else is read from
`data_store/`, which this campaign does not write to.

| id | market | series used | source | n (post-filter) | first → last |
|---|---|---|---|---|---|
| **M1** | **VN30 group — DISCOVERY** | **E1VFVN30** ETF close | `data_store/stock_vn/E1VFVN30/1d` (VCI/SSI, adjusted, thousand VND) | 2,631 | 2016-01-07 → 2026-08-28 |
| **M2** | VN broad market | **VNINDEX** close | `data_store/stock_vn/VNINDEX/1d` | 5,634 | 2004-01-05 → 2026-08-28 |
| **M3** | crypto — BTC | **BTCUSDT spot** close | `api.binance.com/api/v3/klines` → `scratch/daily/BTCUSDT.parquet` | 3,304 | 2017-08-17 → 2026-09-02 |
| **M4** | crypto — ETH | **ETHUSDT spot** close | same | 3,304 | 2017-08-17 → 2026-09-02 |
| **M5** | US large-cap | **SPY** adjusted close (`a`) | stockanalysis.com → `scratch/daily/SPY.parquet` | 8,455 | 1993-02-01 → 2026-09-02 |

**Same-market alternates (declared, reported in full, NOT counted in the 5-market pass rule):**

| id | series | source | why it is an alternate, not a market |
|---|---|---|---|
| A1 | **VN30 index** (2012-02 →) | `data_store/stock_vn/VN30/1d` | same underlying as M1 |
| A2 | **VN30F1M** futures (2017-08 →) | `data_store/vn_futures/VN30F1M/1d` | same underlying as M1, different venue/cost |
| A3 | **QQQ** adjusted close (6,913 bars, 1999-03-11 → 2026-09-02) | stockanalysis.com → `scratch/daily/QQQ.parquet` | same market as M5 |
| A4 | **^GSPC** price index (1970-01 →, 14,289 bars) | Yahoo chart v8 via the `r.jina.ai` proxy → `scratch/daily/GSPC.parquet` — **best effort, may be BLOCKED-DATA** | same market as M5, but **23 years of pre-SPY history** — used for the era test, §8-B-ERA |

**Frozen data rules (identical to `vn-etf-overlay` where applicable):**
- Drop every `volume == 0` bar **before any computation** (vendor pre-listing pads / non-trading
  days). Affects E1VFVN30 (24 bars), VNINDEX (2), VN30 (2); zero on the others.
- `ts` is the bar date at UTC midnight; parse naive; no tz conversion.
- **SPY/QQQ use the vendor's adjusted close** (split **and** dividend adjusted = total-return proxy), so the
  buy-and-hold benchmark is a real total return, matching the VN ETF series which
  `vn-etf-overlay` §4 established is distribution-adjusted (+0.98%/yr ratio drift vs VN30).
- **^GSPC and VNINDEX and VN30 are PRICE indices**: they omit dividends, so their hold benchmark
  is understated by roughly the dividend yield of the era (US 1970-1993 ≈ 3-4%/yr). Declared here;
  it biases the comparison **in the overlay's favour** on those three series and must be repeated
  in FINDINGS wherever their return numbers appear.
- **Cash pays 0.0% while flat, on every market and every cadence.** Over 1970-2026 US this is a
  large penalty on both overlay books (T-bills averaged ~4-5%/yr). It is identical for D and M, so
  the M−D read is unaffected; the overlay-vs-hold read is biased **against** the overlay.
- **US SOURCES (declared before the run).** Yahoo answers **HTTP 429 to this host on every
  direct call** (both `query1` and `query2`), and stooq's CSV endpoint answers `Access denied`
  after its proof-of-work gate. Therefore:
  * **SPY and QQQ come from stockanalysis.com** (`api/symbol/e/<sym>/history?period=Daily&range=Max`),
    field `a` = split **and** dividend adjusted close. **Independent cross-check, run before the
    freeze:** over the 2,512 bars this series shares with the completely separate stooq ingest in
    `data_store/stock/SPY/1d`, the daily-return correlation of `a` against the stored close is
    **1.000000** (max abs difference 2.5e-4) — two independent vendors agree, and this also
    establishes that the stored stooq close is itself dividend-adjusted. `adjclose/close` runs
    0.5485 (1993) → 1.0000 (today) on SPY and 0.8437 → 1.0000 on QQQ, i.e. ~33 / ~27 years of
    reinvested distributions live inside the series.
  * **^GSPC** is not served by stockanalysis and is fetched **best effort** from Yahoo chart v8
    through the **`r.jina.ai` read-only text proxy** (same endpoint, same JSON, different egress
    IP). That proxy is intermittently Cloudflare-gated; if it never answers, ^GSPC is reported
    as **BLOCKED-DATA** and B-ERA falls back as described in §8.
- BTC's `data_store` 1d series starts 2020-01-01 and contains **none of the 2018 bear market**;
  this campaign therefore fetches BTCUSDT/ETHUSDT spot from Binance back to 2017-08-17 and
  **cross-checks the overlapping bars against `data_store/binance/{BTC,ETH}/1d` in the run**.
- Last VN bar is **2026-08-28** (2026-08-31 / 09-01 / 09-02 absent — the 2/9 National-Day block,
  not resolvable from the data); last crypto/US bar is 2026-09-02. Windows are per-series; no
  attempt is made to align them, and no cross-market portfolio is formed.

## 5. FROZEN SIGNAL, CADENCE AND EXECUTION MODEL

### 5.1 Signal (unchanged from #014 — no free parameter chosen on this data)
- `sma_t = mean(close_{t-199..t})`, `min_periods = 200`.
- `raw_t = 1 if close_t > sma_t else 0`; **NaN while the SMA is not warm** (warm-up EXCLUDED, never
  coerced to flat — the disclosed `vn30f-suite` bug).
- Band form (used only by variant `MB` and by declared sensitivities): two-sided hysteresis,
  flip to LONG only above `sma·(1+b)`, to FLAT only below `sma·(1−b)`, initialised on the plain
  rule at the first warm bar. Identical implementation to `vn-etf-overlay/harness.py::sma_signal`.

### 5.2 Decision cadence (THE object of study)
A cadence is a set of **decision days** `T`. The acted signal is
`sig_t = raw_t if t ∈ T else sig_{t-1}` (forward-filled from the last decision day; NaN before the
first warm decision day). The signal itself is never resampled — only the decision is.

| code | decision days `T` |
|---|---|
| **D** | every trading day — **the control arm = franchise #014 as it stands today** |
| **W** | last trading session of each ISO week (Friday, or the last session of that week) |
| **M** | **last trading session of each calendar month** — the variant under test |
| **MB** | `M` cadence with the ±2% band from §5.1 (named `MB`, not `M2`, so it cannot be confused with market **M2** = VNINDEX) |
| **Mk**, k ∈ {1,5,10,15,20} | the **k-th trading session of each calendar month**, clipped to the last session if the month has fewer than k sessions (**clip counts reported per market**) |
| **P21_p**, p ∈ {0..20} | every 21st trading session counting from the first warm bar, phase `p` — a pure fixed-cadence control with **no calendar in it at all** |

### 5.3 Execution (identical for every cadence — this is what makes M vs D a clean contrast)
- **BASE (PRIMARY):** decide after the close of decision day `t`; place the order for the **next**
  session; fill at `close_{t+1}`; the position therefore earns from `r(t+2)` onward. In code,
  `desired[f] = sig[f-1]` and `held(u) = pos_after(u-1)`.
- **FAST (declared sensitivity):** fill at the decision close (`desired[f] = sig[f]`, earn `r(t+1)`).
  This is #014's and `vn30f-suite`'s convention, kept so the comparison to published numbers is
  apples-to-apples.
- **SLOW (battery B4):** BASE + 1…+5 further sessions of delay.
- **T+2 sell constraint** simulated on the **VN spot** series only (M1 E1VFVN30, M2 VNINDEX-as-spot-proxy):
  shares filled on day `F` cannot be sold before `F+2`; a sell scheduled earlier is postponed and the
  book stays long in the interim. Not applied to VN30F1M (futures), crypto, or US.
- **COMMON EVALUATION WINDOW (frozen).** On a given series every book — `D`, `W`, `M`, `MB`, every
  `Mk`, every `P21_p`, and buy-and-hold — is simulated from `warm0` (the first bar at which the
  SMA200 is warm), starts **flat**, and acts at its own first decision day. P&L is measured over the
  identical window `[warm0, last bar]` for all of them, so Sharpe / maxDD / annual return are
  directly comparable. A slow cadence is therefore flat for up to ~21 sessions at the very start;
  `bars_to_first_decision` and `bars_to_first_buy` are reported per cadence so the size of that
  edge effect is visible. Buy-and-hold buys at the close of `warm0` and pays one buy-side cost
  there (the `vn-etf-overlay` convention, kept so the numbers stay comparable to that campaign).
- No shorting anywhere. No leverage. Long/flat only.

### 5.4 Costs (frozen, per side, charged on the fill day, as a fraction of notional)

| series | buy | sell | source of the number |
|---|---|---|---|
| M1 E1VFVN30 (VN spot) | **0.20%** | **0.30%** | `vn-etf-overlay` §5 tier-A MEDIAN: commission 0.15% + half-spread 0.05% (+0.10% transfer tax on the sell) — RT **0.50%** |
| M2 VNINDEX (untradeable proxy) | 0.20% | 0.30% | same VN spot cost, applied so the index book is not flattered; **declared proxy** |
| A2 VN30F1M | **2.77 bps** | 2.77 bps | task-frozen VN futures all-in |
| M3/M4 BTC, ETH (spot) | **6.5 bps** | 6.5 bps | lab Tier-1 constant |
| M5/A3/A4 SPY, QQQ, ^GSPC | **2 bps** | 2 bps | task-frozen US ETF |

Buy-and-hold benchmark pays **one buy-side cost** at the start of the evaluation window and is
never sold. Battery **B3** doubles every cost component.

**Crypto funding — checklist rule 7d.** The frozen verdict is read on the **SPOT** book above
(spot is #014's actual vehicle and the only one whose hold benchmark pays no funding). A parallel
**PERP** book is mandatory and reported for M3/M4: every LONG day pays HL funding at
**12.8%/yr → 0.128/365 per day**, charged on the overlay's long days **and on every day of the
hold benchmark** (a perp hold is long every day). Frozen requirement: **the sign of
`Sharpe(M) − Sharpe(D)` must not flip between the SPOT and PERP books on M3 or M4**; if it does,
an otherwise-ADOPT verdict is downgraded to INCONCLUSIVE.

### 5.5 Metrics
- Sharpe = mean/std of the per-**trading-day** net return series (flat days = 0.0) × √ANN, rf = 0,
  with **ANN = 252** for VN and US equity series and **ANN = 365** for crypto (365 bars/yr).
- maxDD on the compounded net equity curve. Halves = the evaluation index split into two equal
  halves **by bar count**. Annual return = `eq_end^(ANN/n) − 1`.
- Switch = one 0↔1 transition actually executed (a blocked T+2 sell is not a switch until it fills).

## 6. FROZEN PASS RULE

**Sample gate (per market).** A market is `INCONCLUSIVE-BY-SAMPLE` if, on its own evaluation
window: fewer than **6** post-warm-up years, OR fewer than **15** switches in the **D** book, OR
fewer than **2** distinct hold drawdown episodes of ≥15%.

**Criteria — all evaluated on the 5-market primary panel (M1…M5), BASE lag, frozen per-market cost,
M vs D on the same series and the same window:**

- **C-a — the DD claim survives the cadence change.** `M` satisfies **T1** (maxDD(M) less negative
  than maxDD(hold) in **both** halves) on **≥4 of 5** markets.
- **C-b — Sharpe not degraded vs D.** `Sharpe(M) ≥ Sharpe(D) − 0.05` on **≥4 of 5** markets, **and**
  `Sharpe(M) ≥ Sharpe(D) − 0.15` on **all 5**.
- **C-c — turnover.** `switches(M) ≤ 0.50 × switches(D)` on **≥4 of 5** markets **and** on the
  5-market median.
- **C-d — the return gap to hold narrows.** `ann(M) ≥ ann(D)` on **≥4 of 5** markets. (Not required
  to be positive vs hold — that was never #014's claim.)
- **C-e — OFFSET / CALENDAR-LUCK TEST (decisive).** Re-run C-b's condition with `Mk` in place of
  `M` for each k ∈ {1,5,10,15,20}. Let `q` = how many of those five anchors satisfy C-b.
  - `q ≥ 3` → **C-e PASS** (the benefit belongs to the monthly *cadence*)
  - `q = 2` → **C-e INCONCLUSIVE**
  - `q ≤ 1` → **C-e KILL** (the benefit belongs to the month-end *date* = calendar luck)
- **C-f — NON-CIRCULARITY.** M1 is the **discovery series**; the campaign exists because its number
  was already seen. C-b's condition must therefore **also** hold on **≥3 of the 4 non-discovery
  markets** (M2, M3, M4, M5) considered alone.
- **C-g — PHASE-DISTRIBUTION FLAG.** For each market compute Sharpe of the 21 `P21_p` books. If the
  `M` book's Sharpe exceeds the **90th percentile** of its own market's 21-phase distribution on
  **≥3 of 5** markets, append the flag `CALENDAR-SPECIFIC` and downgrade an otherwise-ADOPT verdict
  to **INCONCLUSIVE**.

**VERDICT vocabulary (no other outcome is admissible):**
- **ADOPT** ⟺ C-a ∧ C-b ∧ C-c ∧ C-d ∧ C-f ∧ (C-e = PASS) ∧ ¬C-g-flag ∧ (§5.4 PERP sign check holds)
- **NOT-ADOPTED** ⟸ any of C-a, C-b, C-c, C-d, C-f fails, or C-e = KILL
- **INCONCLUSIVE** ⟸ all of C-a…C-d, C-f hold but C-e = INCONCLUSIVE, or C-g fires, or the PERP
  sign check fails, or **≥2 of the 5 markets** are `INCONCLUSIVE-BY-SAMPLE`

The verdict is read at the frozen per-market cost. `W` and `MB` are reported for shape but are
**not** part of any criterion — they cannot rescue or sink `M`.

## 7. LOOK LIST — CLOSED (multiplicity budget)

Series = 5 primary (M1-M5) + 4 alternates (A1-A4) = **9**.
Cadence configurations per series = `D, W, M, MB` (4) + `Mk` k∈{1,5,10,15,20} (5) +
`P21_p` p∈0..20 (21) = **30**.

**Declared multiplicity budget = 9 × 30 = 270 signed cadence looks**, plus the declared
sensitivity/battery arms (FAST lag, SLOW +1…+5, SMA150/250, cost ×2, gross, PERP) which are
downgrade-only and are enumerated in §8. **DSR is computed with `n_trials` = the actual number of
distinct configuration × series cells run, taken from `results.csv` at run time**, reported for
every market's `M` book (§8-B11). As in `vn-etf-overlay`, DSR is **reported, not the operative
gate**: this is a two-arm comparison against a pre-specified control (D) with a bar frozen before
the run, not a "pick the best of 270" search. **No parameter is chosen on this data**: SMA200 is
inherited from #014, the ±2% band is inherited from `vn-etf-overlay` L19, the cadences and anchors
are enumerated above, and the verdict reads only the M-vs-D contrast.

## 8. MANDATORY BATTERY (downgrade-only; run after the frozen TEST)

- **B1 halves** — Sharpe and maxDD of D, M and hold in each half of every series (feeds C-a).
- **B2 crash-strip with NULL control (checklist 7g)** — strip the top-20 pnl days from **M, D and
  hold separately** and re-read all three. The read is *M vs the stripped hold*, **never vs zero**;
  report each book's top-20 share of total pnl.
- **B3 cost ×2** — every cost component doubled, both arms.
- **B4 delay +1…+5** — BASE lag plus 1..5 extra sessions, both arms. (`vn-etf-overlay` E2 showed
  the daily book's Sharpe swings 0.64–0.80 under this; the same band must be reported for M so the
  M−D difference can be read against its own noise.)
- **B5 SMA sensitivity** — SMA150 and SMA250, both arms, all 5 markets.
- **B6 per-year** — return / Sharpe / maxDD by calendar year for D, M, hold on every market.
- **B7 turnover & cost** — switches, switches/yr, time-in-market, cost paid %/yr, T+2 blocked count,
  plus the **LONG-stint structure** of each arm (number of stints, median/mean length in bars, share
  of stints ≤5 bars = the whipsaw share, share of stints profitable gross). Purely descriptive: it
  is the direct measurement of the mechanism in §2 and carries **no verdict role**.
- **B8 gross (zero cost)** — both arms with all costs off, to separate "killed by costs"
  (kill-type 2) from "no effect at all" (kill-type 4).
- **B9 phase-conditioning (crypto)** — `alpha_lib.halving_band` × `alpha_lib.btc_state` (already
  shift-1) breakdown of the M and D books on M3/M4; a phase-local result is FORWARD-ONLY and
  can only downgrade.
- **B10 PERP funding book (rule 7d)** — §5.4; sign check on `Sharpe(M) − Sharpe(D)`.
- **B-ERA — independent US era.** `^GSPC` restricted to **1970-01-02 → 1993-01-28**, a 23-year
  window that overlaps **no other series in this campaign**. Same M-vs-D read (plus the five `Mk`
  anchors). **Declared fallback if ^GSPC is BLOCKED-DATA:** run the same test on **SPY restricted
  to 1993-02-01 → 2009-12-31**, a 16.9-year window that likewise overlaps **none** of the VN
  (2004+/2016+) or crypto (2017+) evidence and contains two >45% bear markets (2000-02, 2007-09).
  Whichever window is used, this is the campaign's only genuinely independent-era observation and
  is reported next to the headline.
- **B11 DSR** — `hlbot.backtest.deflated_sharpe.deflated_sharpe_ratio` on each market's M book,
  `trial_sharpes` = the non-annualised Sharpe of every cell in `results.csv`, `n_trials` = the
  number of those cells.
- **CURRENT STATE** — for each of the 9 series: last close, SMA200, distance %, D-state, M-state
  (i.e. the state implied by the most recent month-end decision), the date of the last M decision,
  and the price at which the next month-end decision would flip. Deliverable for manual use.

## 9. EXPECTED FAILURE MODES (written before seeing any result)

1. **Fourteen switches is not a sample.** The M book's Sharpe on M1 rests on ~7 completed round
   trips. The M−D Sharpe difference (+0.145 on the discovery series) is of the same order as the
   ±0.08 lag-noise band `vn-etf-overlay` E2 measured on the daily book. Expect most markets to show
   |M − D| inside noise, which would satisfy C-b (it is a *not-worse* bar) while proving nothing
   about superiority. **The FINDINGS must not read "≥ D − 0.05" as "better than D".**
2. **Exit latency should hurt in fast crashes.** 2020-03 (all markets), 2026-01→03 (VN), 2022-05/06
   (crypto). If M's DD advantage on M1 came from month-ends landing well in 2018-2020 and 2022, it
   should reverse somewhere in 33 years of SPY and 57 years of ^GSPC.
3. **Turn-of-month effects are real in equities** (documented since Ariel 1987). A month-end
   *decision* could pick up a genuine but tiny calendar effect that has nothing to do with #014 and
   would not survive costs on its own. C-e and C-g exist to detect exactly this.
4. **The 5 markets are not 5 independent draws.** M1 and M2 are both Vietnam (VN30/VNINDEX daily
   correlation is high); M3 and M4 are both crypto majors; A3/A4 are M5's own market. Effective n is
   closer to **3**. Even a clean sweep is 3 observations, and the FINDINGS must say so in the headline.
5. **`data_store` VN prices are vendor-adjusted and were refreshed 2026-09-02** (whole history
   overwritten on refresh). A future refresh can change history; numbers here are a snapshot.
6. **Cash = 0%** over the 1970-2026 US window understates both overlay books by roughly the T-bill
   rate of the era. It cancels in M−D but not in overlay-vs-hold.
7. **Yahoo `adjclose`** back-propagates dividend adjustments, so the *level* of a 1993 SPY bar is
   not what traded that day. Returns are correct; the SMA is computed on the adjusted series, which
   is the standard total-return convention but is **not** what a 1993 trader's chart showed. Declared.
8. If **M fails on the alternates that share M1's underlying** (A1 VN30 index, A2 VN30F1M), the
   E1VFVN30 result is a vehicle artifact and the campaign is over regardless of the other markets.

## 10. WHAT A PASS DOES AND DOES NOT AUTHORISE

**ADOPT** would mean exactly one thing: *franchise #014's decision cadence is amended, in research
terms, from "check daily" to "check at month-end"* — a change in when the same rule is read, for
the same drawdown-reduction claim. It authorises **nothing** in michu: no config change, no engine
change, no live unit, no capital, no change to any paper track. #014 itself remains
research-validated-not-live, and michu has no VN venue. Every number in FINDINGS is Tier-1;
there is no Tier-2 engine validation in this campaign and none is claimed.

**NOT-ADOPTED** would mean the daily cadence stands and the E1VFVN30 0.898 is retired as a window
artifact — which is a useful, publishable outcome and the one prior evidence (`banding-speed`)
mildly favours.

## 11. PRE-FREEZE DISCLOSURE (what was computed / known before this file was frozen)

1. **The discovery numbers are known to the researcher.** `vn-etf-overlay-2026-09` FINDINGS §8-5
   (M on E1VFVN30: Sharpe 0.898 / ann 13.63% / maxDD −23.32% / 14 switches) was read before this
   file was written — that disclosure is *why this campaign exists*. M1 is labelled DISCOVERY
   throughout and quarantined from the confirmation count by **C-f**.
2. **On every other series: data QC only.** Row counts, first/last date, duplicate counts, calendar
   gaps, zero-volume bar counts, OHLC-consistency violations, counts of |daily return| > 8% and
   > 15%, fraction of unchanged closes, and (for the fetched series) HTTP reachability and row
   counts. **No SMA, no signal, no cadence, no position, no P&L, and no return statistic beyond the
   |ret| threshold counts above was computed on any series before this file was frozen.**
3. The QC output that fixed §4's table is reproducible from `fetch_us.py` / `fetch_crypto.py`
   stdout and from the coverage section the harness prints first.
4. Known before the freeze from other campaigns, and used only as priors in §2/§3/§9:
   `vn-etf-overlay` E2 lag-noise band 0.64–0.80; `banding-speed` NOT-ADOPTED; the checklist rules
   7a-7g; #014's own published BTC/ETH numbers.

## 12. RUN DISCIPLINE

`harness.py` implements this file exactly and is executed **once**; stdout → `out_run.txt`, the
per-cell table → `results.csv`, the deliverable state table → `current_state.csv`. The battery (§8)
may only downgrade. No parameter is tuned after the run. Any deviation from this file is disclosed
in FINDINGS with before/after numbers. No `git commit`, no write outside
`research/monthend-overlay-2026-09/`.
