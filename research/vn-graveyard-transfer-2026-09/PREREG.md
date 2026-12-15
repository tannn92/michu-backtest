# PRE-REGISTRATION — `vn-graveyard-transfer-2026-09`

**Do crypto-dead XS alphas transfer to Vietnamese equities?**

**Author:** Alpha Researcher (fable), Alpha Lab.
**Written / frozen:** 2026-09-02, **BEFORE any factor number on VN data was computed.**
**Stage:** Tier-1 / STAGE 1. Research only. michu has **no VN venue**; nothing here
authorises a config, a position, or capital. It is information for the owner's personal,
manual brokerage account, and an entry in the lab's registry.
**Freeze artifact:** `PREREG.sha256` (sha256 of this file, written at freeze time).

---

## 0. THE QUESTION (owner's words)

> "xem các alpha khác thất bại với coin xem có work với ck VN không?"

Take alphas that the lab **killed on crypto perpetuals**, and test whether they are alive on
**Vietnamese stocks**. This is not a fishing trip through the graveyard: an alpha is admitted
to this campaign **only if I can state, in advance, a structural reason why VN differs from
a perp market on the exact axis that killed it.** The mechanism is the admission ticket
(ARCHITECTURE §A, Foundation Analyst veto). Corpses without such a reason are not tested.

**Why VN is the right place to look.** Four institutional facts, all absent from crypto perps:

| VN fact | Perp market |
|---|---|
| Retail ≈ 85-90% of HOSE matched value | institution/algo-dominated, retail is a minority of volume |
| **No stock borrow, no short selling** for retail | short is one click, and is *cheaper* than long (funding) |
| **Margin capped** (~50% initial, i.e. ≤2:1; many names margin-ineligible) | 20-50× leverage available to anyone |
| **±7 / ±10 / ±15% daily price limits**, T+2 settlement | no limits, 24/7, instant settlement |

Three of the graveyard's stated kill-mechanisms are *literally* one of these four rows
("perp không có leverage constraint", "perp cung co giãn", "dump completes in one candle").
That is the campaign.

---

## 1. GRAVEYARD-CHECK (ARCHITECTURE anti-duplication rule)

Corpses consulted: `research/alpha-lab/registry/GRAVEYARD.md` (full table),
`research/alpha-factory-2026-08/{beta-structure, higher-moments, volume-liquidity,
ohlc-geometry, sign-patterns, interactions, jump-response, vol-dynamics, path-drawdown}`,
`research/crash-event-2026-08`, `research/second-listing-2026-08`,
`research/opus5-sweep-2026-08/vn-factors`, `research/vn30f-suite-2026-08`,
`research/vn-etf-overlay-2026-09`.

**Already dead ON VN — NOT retested, no variant, no rescue attempt:**

| Corpse | VN result | Source |
|---|---|---|
| Momentum 12-1 quintile, long-only | **−9.9%/yr** vs index, 9/9 variants negative in TEST | `vn-factors` |
| 1-week reversal | **−36.3%/yr**, wrong-signed in BOTH halves | `vn-factors` |
| Low-vol 126d quintile | −1.4%/yr and maxDD **worse** by 7.1pp; = a 12-name permanent blue-chip basket | `vn-factors` |
| VN30F1M day-of-week | DSR fail in every framing; best day moves between eras = DOW-mining | `vn30f-suite` |
| VN30F1M overnight-short after a down day | mirror negative in both halves | `vn30f-suite` |
| SMA200 trend overlay on VN index ETFs | already adjudicated **TRANSFERS (DD-claim only)** — a different campaign, not re-opened here | `vn-etf-overlay` |

**Distinctness of every look below from those six** is stated per-look in §2 and enforced
mechanically by the redundancy gates in §8. In particular: L1/L2 must clear the low-vol
gate, L5/L7/L8 must clear the momentum gate, L9 must clear the 1-week-reversal gate.

---

## 2. THE FROZEN LOOK LIST — 9 primary looks

Every look is: **long-only, equal-weighted quintile (20 names) of a 100-name PIT universe,
rebalanced MONTHLY, signed a priori.** A wrong sign is a negative result and is reported as
such; **no sign is flipped after seeing a number.** The mirror leg (bottom quintile) is
computed for every look as a diagnostic and is counted in the multiplicity budget (§9).

Notation: `C,H,L,O,V` = adjusted close/high/low/open/volume; `ret` = daily simple return;
`turnover_t = C_t × V_t` in VND; all windows are in **trading sessions**; every statistic at
row *t* uses data **through the close of t only**.

---

### L1 — `BAB_lowbeta` · corpse: beta-structure A1/A1n (BAB), kill-type 1

* **Formula:** `beta126 = OLS slope of ret_i on ret_VNINDEX over the last 126 sessions`
  (min 100 obs). **LONG LOW beta.**
* **Why it died on crypto (verbatim from the graveyard):** *"BAB neutralized âm — perp không
  có leverage constraint"*. Frazzini-Pedersen's BAB requires **leverage-constrained investors
  who bid up high-beta assets as a substitute for leverage**. On perps everyone has 20-50×
  leverage on tap, so the constraint that generates the premium does not exist.
* **Why VN is different:** the constraint is **regulatory and binding**. Retail margin is
  capped near 2:1, a large part of the board is margin-**ineligible** (UPCOM, <6 months
  listed, loss-making), and there is **no short leg at all** to arbitrage the resulting
  overpricing of high-beta names. These are the exact Frazzini-Pedersen conditions, in a
  stronger form than the US market where the theory was written.
* **Claim type:** **RISK-ADJUSTED, not return.** A long-only low-beta book in a rising market
  under-returns by construction (β<1 × positive market) and cannot be levered back by a VN
  retail investor. So L1's bar is the Sharpe/DD form (§7, BAR-A′), declared here, before any
  number — the same discipline `vn-factors` applied to F3.
* **Distinctness:** must clear the **low-vol redundancy gate** (§8-R1). Beta is
  correlation-scaled volatility; a high-vol, low-correlation name has low beta and high vol.
  If the two quintiles are the same names, L1 is the already-dead low-vol factor and is
  reported as such regardless of its number.

### L2 — `MAX_lottery` · corpse: higher-moments A2 `max20`, kill-type 1

* **Formula:** `max20 = max(ret over the last 20 sessions)`. **LONG LOW.**
* **Why it died on crypto:** *"MAX effect không tái hiện"* (sign-inconsistent). Bali-Cakici-
  Whitelaw's mechanism needs (a) investors with **lottery preferences** who overpay for
  recent extreme upside, and (b) **limits to arbitrage** that stop the overpricing being
  shorted away. Perps fail both: shorting is one click and cheaper than being long, and the
  whole asset class is a lottery ticket, so there is little cross-sectional dispersion in
  lottery-ness to rank.
* **Why VN is different:** retail 85-90%, **no short leg whatsoever**. Overpricing of the
  hot lottery names cannot be arbitraged by anyone; it can only be *avoided*. Avoidance is
  exactly what a long-only low-MAX quintile does, which is why the long-only form is the
  economically meaningful form here and not a compromise.

### L3 — `LIMITUP_lottery` · VN-native form of the same corpse

* **Formula:** `nlimup20 = count of limit-UP sessions in the last 20` (limit flag per §4d).
  **LONG LOW** (long the names with the fewest ceiling-locks).
* **Why a second look on the same mechanism:** VN's ±7% band **truncates** `max20` — the
  crypto formula's own measurement channel is capped by regulation, and dozens of names print
  the identical `+6.9%`. Under a limit regime, the observable signature of lottery-chasing is
  not the *size* of the best day but the **number of ceiling-locks** ("đua trần"). L3 is the
  measurement instrument the VN market actually admits; L2 is the literal transfer of the
  crypto formula. Running only L2 would test the formula, not the mechanism; running only L3
  would abandon the transfer. Both are declared, both are counted.

### L4 — `AMIHUD_illiq` · corpse: volume-liquidity A2, kill-type 4 (regime luck)

* **Formula:** `amihud20 = mean over the last 20 sessions of |ret| / turnover_VND`.
  **LONG HIGH** (illiquid).
* **Why it died on crypto:** *"TRAIN +0.87 → TEST −1.01, small-cap-beta"*. The perp universe
  is top-50 by ADV — every member is deeply liquid, so "illiquid" means *newly listed and
  degenerate*, and the factor picks up lottery/listing risk, not a liquidity premium.
* **Why VN is different:** liquidity in VN is genuinely scarce and genuinely priced —
  institutions and foreign funds have hard capacity limits, so the compensation for holding
  hard-to-exit names is a real premium in the EM equity literature.
* **⚠️ THIS LOOK IS NOT BLIND — declared now, before running.** `vn-factors`'
  `qa_benchmark.py` already published that in VN, **high-turnover names return −7.3%/yr vs
  −1.6%/yr for low-turnover** (a ~5.8pp attention effect), and that new entrants to a
  turnover-ranked universe return −6.5% over the following 12 months. I therefore already
  know the *sign* is likely favourable before running. What is **not** known and is what this
  look actually tests: (i) whether it survives monthly-rebalance costs as a book, (ii) whether
  it is stable across the TRAIN/TEST split, (iii) whether it beats the index, and (iv)
  **whether it is an illiquidity premium at all or merely a restatement of the known
  attention screen.** (iv) is settled mechanically by gate §8-R3 and by the price-baseline
  control §8-G2g, not by my judgement.

### L5 — `NEARHIGH_52w` · corpse: ohlc-geometry A6 `nearhigh` (+ `nearhigh` on HL universe)

* **Formula:** `nearhigh252 = C_t / max(H over the last 252 sessions)`. **LONG HIGH**
  (closest to its 52-week high).
* **Why it died on crypto:** `nearhigh_wk` violated the pass-bar with TRAIN −0.2, and the
  HL-universe re-run gave gross +0.54 / net ≈ 0. George-Hwang's mechanism is **anchoring**:
  unsophisticated investors treat the 52-week high as a reference point and under-react to
  good news near it. A market where half the assets are younger than one year, that trades
  24/7 with no session boundary and whose participants are already trend-followers, has no
  such anchor — there is no "52-week high" convention to anchor to.
* **Why VN is different:** the 52-week high is a **published, ubiquitous convention** on every
  VN broker screen ("đỉnh 52 tuần"), the audience is 85-90% retail, and the ±7% band means a
  genuine break to new highs frequently locks limit-up for several sessions, mechanically
  slowing the price discovery that anchoring theory says is slow anyway.
* **Distinctness:** must clear the **momentum redundancy gate** (§8-R2) against the already-
  dead 12-1 momentum. George-Hwang's own claim is that nearness-to-high **dominates**
  momentum; if in VN it merely reproduces it, that is a kill-type-4 finding and is reported.

### L6 — `CLV10` · the lab's **only living** crypto series (ohlc-geometry A1 `clv10_wk`, FORWARD-ONLY)

* **Formula:** `clv10 = mean over the last 10 sessions of (C − L) / (H − L)`.
  **Convention (declared, PREREG-CHECKLIST §1/§5):** on a session with `H == L` (a fully
  locked limit day — routine in VN, impossible in crypto) the ratio is **0.5**, i.e. neutral,
  not NaN and not 1.0. **LONG HIGH.**
* **Why this look exists:** `clv10_wk` is the **single surviving signal** of the 134-look
  alpha-factory campaign (FORWARD-ONLY, DSR 0.577 — it failed G3 on multiplicity, not on
  mechanism). An **independent out-of-market replication** is the highest-value evidence
  obtainable for it today: a signal that pays on both 684 crypto perps and 1,700 VN equities
  is far harder to explain as a fluke than one that pays on either alone. This look can
  therefore *strengthen* a live lead as well as test a transfer, and is the only look here
  whose null result is also informative for the crypto book.
* **Why VN is different (and possibly better):** VN's close is set by a **call auction**
  (ATC, 14:30-14:45), not by continuous trading. Closing strength is a discrete, watched,
  gameable event in VN ("kéo ATC"), so `(C−L)/(H−L)` measures something structurally sharper
  than it does in a 24/7 continuous tape.
* **Horizon note:** the crypto survivor is the **weekly-hold** version. VN costs (§5) are
  ~5× crypto's, so monthly is the cost-viable primary; a weekly variant is declared in §9 and
  reported with its fee drag, but **cannot carry the verdict.**

### L7 — `UPFRAC20` · corpse: sign-patterns A1 `upfrac20`, kill-type 1

* **Formula:** `upfrac20 = fraction of the last 20 sessions with ret > 0`
  (**declared: `ret == 0` counts as NOT up**, matching the crypto PREREG — CHECKLIST §5).
  **LONG HIGH.**
* **Why it died on crypto:** 0/16 looks; *"sign-sequencing không mang thông tin"* —
  magnitude-free sign patterns carried nothing over and above momentum.
* **Why VN is different — the strongest structural argument in this list:** the ±7% band
  **caps the magnitude channel**. When information arrives that is worth more than 7%, the
  market cannot express it in one bar; it is forced to express it as a **sequence of days**.
  Under a price limit, information is mechanically transferred from the magnitude channel
  into the frequency channel — which is exactly the channel `upfrac` measures and exactly the
  channel that carries nothing in an unbounded market. Supporting VN evidence already in the
  lab: `vn-factors` measured that **VN continues** at the weekly horizon (loser-minus-winner
  −0.21%/wk, consistent in both halves) rather than reverting.
* **Distinctness:** momentum redundancy gate §8-R2 (upfrac is magnitude-free, so it is not
  arithmetically momentum, but it must be shown not to be momentum in ranks).

### L8 — `MOM_IN_LOWVOL` · corpse: interactions I1, kill-type 1 (family 0/24)

* **Formula:** at each rebalance, split the 100-name universe into halves by `vol126`
  (median split); **within the low-vol half only**, rank by `mom(252, skip 21)` and long the
  top quintile **of that half** (20 names of ~50 — the same 20-name book size as every other
  look). **LONG HIGH momentum.**
* **Why it died on crypto:** the interactions family was 0/24 and conditioning made the alpha
  *worse* than its base in 5/6 cases. I1 was the one **structured positive** cell, and the
  graveyard explicitly leaves it re-openable **only by a new pre-registration**. This is that
  pre-registration.
* **Why VN is different — and this is the sharpest ex-ante case in the campaign:** the base
  factor's VN death certificate names the exact channel the conditioning removes.
  `vn-factors` killed VN momentum with **β = 1.21 and maxDD −71.6% against the index's
  −46.1%** — i.e. VN momentum did not die of having no signal, it died of **riding a
  high-beta crash**. Barroso-Santa-Clara / Daniel-Moskowitz momentum crashes are a
  high-volatility, high-beta phenomenon, and low-vol conditioning is the standard published
  remedy. Predicting "the conditioned version differs from the base" here is not curve
  fitting; it is the direct implication of the *published reason the base failed*.
* **INTERACTION BAR (inherited from the interactions PREREG, declared now):** the conditioned
  book must beat its **own base** (plain 12-1 momentum quintile, same universe, same
  frictions, recomputed in this harness) by **≥ +3.0%/yr of TEST excess**. If it does not,
  the conditioning is decoration and L8 is KILLed as redundant **even if it clears BAR-A.**

### L9 — `LIMITDOWN_BOUNCE` · corpses: jump-response A3, dump-on-volume, crash-event (kill-types 1+3)

* **Formula:** `nlimdn5 = count of limit-DOWN sessions in the last 5`. **LONG HIGH**
  (long the names that have just been locked down the most).
* **Why it died on crypto — four separate times:** *"dump CONTINUES"* (dump-on-volume),
  *"down-streak CONTINUES"* (sign-patterns), post-crash bounce = *"event lottery,
  crash-strip −0.42"* (jump-response A3), and the dedicated `crash-event` campaign:
  ISOLATED −8.6%/10d, SYSTEMIC −2.6%/10d **net**. In an unbounded 24/7 market a shock
  **completes inside one candle**; there is no leftover unpriced move for the next day to
  revert, so what remains is continuation.
* **Why VN is different:** the price limit is a **mechanical circuit-breaker that forbids the
  move from completing**. A shock worth more than 7% produces a *queue*, not a price — a run
  of limit-down sessions with no bid ("sàn liên tiếp, trắng bên mua"). Two consequences that
  do not exist in crypto: (i) the adjustment is **spread over days**, and (ii) VN's margin
  system **force-sells into the locked market** ("call margin, bán giải chấp") — sellers who
  must transact at any price into a market with no bid. The bounce after forced liquidation is
  a **liquidity-provision premium**, a different object from "the dump continues".
* **⚠️ PRIOR DECLARED AS LOW.** `vn-factors` already killed 1-week reversal in VN at
  −36.3%/yr, wrong-signed in **both** halves, and attributed it to *"consecutive limit-down
  runs, not bounces"*. That is close to a direct refutation. L9 survives admission only
  because it is the **conditional** version — reversal *after forced selling*, not after
  ordinary weakness — and because the mechanism is crisply VN-specific. I expect it to fail.
* **Declared hazards, to be reported whether or not they bite:** the high-`nlimdn5` quintile
  will be loaded with fraud/suspension/delisting names (2022 FLC/ROS-type events). This look
  is therefore evaluated with **both** tails: the standard crash-strip (drop top-20 pnl days)
  **and** a left-tail strip (drop worst-20 days), plus the **delisting rate** of its holdings.
  A book that only works because of a handful of resurrections is kill-type 3.
* **Horizon mismatch, declared:** a 5-session event signal held ~21 sessions is a poor match.
  The monthly book is the verdict-bearing object (it is what a person could trade against
  35bps); the **event study** (§10-D2) carries the mechanism reading. A weekly-rebalance
  variant is declared in §9 and cannot carry the verdict.

---

### Looks considered and REJECTED for this campaign (stated so the budget is auditable)

| Corpse | Why not admitted |
|---|---|
| `ivol20` (higher-moments A3, Ang et al.) | Bali et al. show MAX subsumes IVOL; admitting both would spend two looks on one mechanism. Demoted to a **control series** (§10-D1). |
| `skew20`, `kurt20`, `dsemi20` | same lottery mechanism as L2/L3; no additional VN-specific argument. |
| `volz` / `ADV-rank delta` (attention chase/fade) | the VN answer is already published (`vn-factors` §3) and the residual question is fully covered by L4's gates §8-R3. Spending a primary look to re-measure a known VN fact is not a transfer test. |
| `ac1_30` (trendiness) | 30 observations give se(ρ̂) ≈ 0.18 — the estimator is mostly noise at this window; no honest power. |
| **`second-listing` / index-add demand curve** | **BLOCKED-DATA, and the best untested idea in this campaign.** Its crypto kill-mechanism is *"hiệu ứng index-add không chuyển sang venue-add — **perp cung co giãn**"*: perp supply is elastic, so index-style demand shocks do not move price. **VN equity float is fixed**, and VN30 / VNDiamond / VNFIN-LEAD run *scheduled quarterly reviews* with index funds that must trade. The exact property that killed it on crypto is absent in VN. It needs a **point-in-time VN30 membership history** (effective dates + adds/drops), which `data_store/stock_vn` does not contain. Recorded here as a data request, **not run, not counted.** |
| Turn-of-month / pre-Tết calendar | the lab has closed the calendar/seasonality direction twice (`calendar-cycle-research`, `vn30f-suite` DOW-mining). With ~17 Tết events, a 2% effect against 5% dispersion gives t ≈ 1.65 — **it cannot reach the bar even if true.** Demoted to a power-capped diagnostic (§10-D3) whose verdict is capped at INCONCLUSIVE-POWER; it can never return TRANSFERS. |

---

## 3. DATA

**Source:** `data_store/stock_vn/<SYM>/1d/YYYYMM.parquet`, schema `ts` (ms, UTC midnight of
the session date), `open, high, low, close, volume`. Vendor = VCI (same vendor and endpoint
as `vn-factors`' scratch fetch and as `vn-etf-overlay`).

**Declared conventions (PREREG-CHECKLIST §1-§5, so a QA re-run is bit-reproducible):**

1. **Units.** `data_store` stores VCI prices scaled ×0.001, i.e. **thousand VND**
   (`_meta/refresh_*.jsonl` field `scale`). The panel builder multiplies close/open/high/low
   by **1000 → VND**, so that every constant inherited from `vn-factors`
   (`MIN_TURNOVER = 1e9` VND, `MIN_PRICE = 1000` VND) keeps its original meaning unchanged.
2. **Adjustment.** VCI daily bars are **back-adjusted** for splits/dividends (`vn-factors`
   established this; `vn-etf-overlay` §4 independently confirmed that VCI's VN ETF series are
   distribution-adjusted, ratio drift +0.98%/yr vs the price index). Consequence, carried
   forward as a caveat, not a correction: **returns are right, historical price *levels* are
   not what was quoted**, which is why the `≥1,000 VND` filter and the limit-lock detector
   both carry false positives on large ex-dividend adjustments.
3. **Master calendar** = VNINDEX session dates (the real HOSE calendar).
4. **Symbol window.** Leading rows with `volume == 0` are dropped before a symbol's first
   print (VCI serves a **fake flat pre-listing pad** — `vn-etf-overlay` DATA-fact). A symbol
   is NaN outside `[first print, last print]`; inside, a missing session is forward-filled up
   to **10** sessions with `volume = 0` (a halt: you could not trade, and the price did not
   move for you). A return exists only where **both** ends exist.
5. **Universe pool** = `_meta/listing_20260902.csv` rows with `type == STOCK`
   (1,751 rows: HSX 405, HNX 299, UPCOM 818, **DELISTED 229**). The DELISTED bucket is the
   survivorship remedy and **is included in the PIT universe.**
6. **Split/date sanity:** every symbol series is de-duplicated on `ts` and sorted before use.

**Data-completeness gate for the TEST run (declared, and this is a hard gate):** the TEST is
run **only** when (a) `ls data_store/stock_vn | wc -l ≥ 1,400` and (b) the refresh manifest
shows the batch has finished. At freeze time the store holds **53** symbols (26 VN30-core
stocks — 25 of them **stale at 2026-07-03** — plus ETFs and indices) and the manifest holds
34 rows. **The TEST has not been run and cannot be run against this store.** If the store is
never completed, the campaign's honest verdict is `BLOCKED-DATA`, not a result computed on
53 survivors — which would be exactly the curated-universe artifact the lab already paid for
once (`xsec-momentum` curated-43).

---

## 4. VN MICROSTRUCTURE — modelled, inherited unchanged from `vn-factors` §4

The simulator is `research/opus5-sweep-2026-08/vn-factors/vn_sim.py`, **imported, not
re-implemented**, so that this campaign's frictions are bit-identical to the campaign whose
KILLs it is trying to overturn. That symmetry is deliberate: a transfer must not be able to
win by being scored on a gentler simulator than the one that killed the incumbents.

(a) **Lag.** Signal through the close of *t*; fill at the close of *t+1*.
(b) **Settlement.** Date-dependent minimum hold: **T+3 before 2022-08-29, T+2 after**
   (HOSE moved settlement into the T+2 afternoon session on that date). Sensitivity at +1.
(c) **Price limits.** A buy is refused if the name closed limit-**up**; a sell is refused if
   it closed limit-**down**; retried on the next 2 sessions, then abandoned. Bands, **by
   exchange** (this campaign's one extension to `vn_panel`, because the universe is no longer
   HOSE-only): HSX 5% → **7%** from 2013-01-15; HNX 7% → **10%**; UPCOM 10% → **15%**.
   Detection tolerance `0.9899` of the band (tick-grid rounding), as in `vn_panel`.
   **Declared approximations:** exchange membership is **today's**, not point-in-time (a name
   that moved HOSE↔HNX↔UPCOM is treated as one venue), and the **DELISTED** bucket — venue
   unknown — is assigned the **HSX** schedule, the *narrowest* band, which flags more locks
   and therefore blocks more **sells**, i.e. errs conservative for a long-only book.
(d) **Costs.** Charged on traded notional, buys and sells separately.
   **PRIMARY = 0.125% buy / 0.225% sell = 35 bps round trip** (commission ~0.125%/side plus
   the 0.1% sale transfer tax). Declared bracket, run for every look: **25 bps RT**
   (0.10/0.15 — discount broker) and **50 bps RT** (0.20/0.30). `vn-factors` used 40 bps RT,
   which sits inside this bracket. Costs are charged to the benchmarks' own turnover too.
(e) **Board lots (100 shares)** — not simulated; a weight error of order
   (lot notional / sleeve notional), i.e. tracking noise above ~500m VND of capital.
(f) **Foreign ownership limits** — irrelevant; the owner is domestic retail.

---

## 5. UNIVERSE — point-in-time, survivorship-free, inherited unchanged

Identical to `vn-factors` §3 (`vn_factors.eligibility` / `universe_at`, imported):
at each rebalance date *t*, eligible iff (1) ≥ 252 sessions of history ending at *t*
(≥126 for the 5-session signals), (2) trailing-60-session **median turnover ≥ 1.0 bn VND**,
(3) close ≥ 1,000 VND, (4) a price exists at *t*. **Universe = top 100 by trailing-60d median
turnover; quintile = 20 names; a rebalance is skipped below 50 eligible names.**
Delisted names drop out naturally on their last print and are liquidated there, paying the
sell cost (declared, mildly optimistic; frequency reported).

**Known and carried forward:** this liquidity screen is itself a **negative-alpha attention
screen** in VN (`vn-factors` §3). That is precisely why BAR-A is scored against the
construction-matched EW-UNIV and referenced to a **random-quintile null** (§7), and not
against an absolute zero.

---

## 6. BENCHMARKS

| id | definition | role |
|---|---|---|
| **BM1 VN-Index** | VNINDEX buy-and-hold over the same window | actionability (BAR-B). **Price index vs a dividend-adjusted book**: the gap is ~+1.5-2%/yr in the index's favour, partly given back by the ~0.65%/yr ETF fee of the only vehicle that can buy it. BAR-B therefore requires excess **> +1.0%/yr**, not > 0. |
| **BM2 EW-UNIV** | equal-weighted, all 100 PIT universe members, same frictions and costs | **construction-matched**; the BAR-A comparator. Nets out EW-vs-cap and the size tilt. Known-contaminated in level (attention screen) — which is why BAR-A does **not** read its level but its position in the null distribution. |
| **BM3 LIQW30** | top 30 of the universe, weighted by trailing-60d median turnover | cap-weight proxy the owner could approximate. **Reported only, never verdict-bearing** — turnover-weighting is not capitalisation-weighting and carries its own attention tilt. |
| **NULL** | 50 seeds × a random 20-name draw from the *same* universe at *every* rebalance, same frictions and costs | **the true zero line.** `vn-factors` measured this at −0.71%/yr: a 20-name quintile carries a structural concentration/vol drag against a 100-name EW book, so "0" is the wrong null and using it would manufacture false KILLs and false PASSes in opposite directions. |

---

## 7. PASS BAR — frozen before any result

Verdict is read from the **primary spec only** (quintile, monthly, 35 bps RT, all frictions
on, TEST). All statistics are net.

Let `E = CAGR(book) − CAGR(EW-UNIV)`, measured separately on TRAIN and TEST.
Let `μ_null, σ_null` be the mean and cross-seed sd of `E` over the 50 null seeds, computed
**separately for TRAIN and TEST**.

**BAR-A — "the signal carries information in VN"** (all of):
* **A1** `E_TEST > μ_null + 2 σ_null` (a ≥2σ position in the null distribution, i.e. t ≥ 2).
* **A2** sign agreement: `E_TRAIN > μ_null` as well.
  **DEAD BAND (CHECKLIST §7e):** if `|E_TRAIN − μ_null| < σ_null` the look is
  **TRAIN-INCONCLUSIVE** — it may not pass and may not fail on A2. Knife-edge TRAIN values do
  not decide anything.
* **A3** sign survives the whole declared cost bracket (25 / 35 / 50 bps RT).
* **A4** crash-strip: drop the **top-20** daily excess-return days → `E_TEST` still > `μ_null`.

**BAR-A′ — L1 only (risk-adjusted claim, declared in §2-L1):** replace A1/A2 with
`Sharpe(book) ≥ Sharpe(EW-UNIV) + 0.20` and `maxDD strictly shallower than EW-UNIV`, **in
both TRAIN and TEST**; A3/A4 unchanged. Return-neutrality (`E ≥ −1%/yr`) is acceptable and a
return *shortfall* beyond that is a fail. This mirrors the F3 bar `vn-factors` used, so L1 and
the dead low-vol factor are judged on the same scale.

**BAR-B — "it is a book a person should actually run"** (BAR-A **and** all of):
* **B1** `CAGR(book) − CAGR(VN-Index) > +1.0%/yr` in TEST **and** `> 0` in TRAIN.
* **B2** survives **cost ×2** (70 bps RT) with the same sign.
* **B3** survives **delay +1 session**.
* **B4** **DSR > 0.95** at `n_trials = 20` (§9).

**VERDICT VOCABULARY (fixed; ARCHITECTURE's list, specialised for a transfer test):**

| verdict | condition |
|---|---|
| **TRANSFERS** | BAR-A **and** BAR-B |
| **TRANSFERS-AS-SIGNAL** | BAR-A only. The cross-section carries information in VN, but the long-only book does not beat the index. Registry entry, **not** an instruction to trade. |
| **STILL-DEAD** | BAR-A fails. **A kill-type is mandatory** (1 zero-info-gross · 2 killed-by-costs/fill · 3 killed-by-tail · 4 redundant-with-franchise/momentum/low-vol · 5 self-gating). |
| **INCONCLUSIVE** | dead band on A2, or a power bound declared in advance (§10-D3), or a data gate not met. Never a substitute for a kill. |
| **REDUNDANT-WITH-`X`** | a §8 gate fires. Overrides any number, including a passing one. |

---

## 8. REDUNDANCY GATES AND ANTI-ARTIFACT BATTERY (declared; they can only downgrade)

**R1 low-vol gate (L1, L2, L3).** Mean month-over-month **membership overlap** of the look's
long quintile with the (already dead) `vol126` low-vol quintile. Overlap ≥ **70%** **and**
`|E − E_lowvol| < 1.0%/yr` → **REDUNDANT-WITH-KILLED-LOWVOL**, whatever the number.

**R2 momentum gate (L5, L7, L8).** Mean daily cross-sectional **Spearman rank correlation**
of the signal with `mom(252, skip 21)` > **0.8** → **REDUNDANT-WITH-KILLED-MOMENTUM**.
(Threshold and statistic taken from the sign-patterns PREREG so the two campaigns are
comparable.)

**R3 attention gate (L4).** Spearman rank correlation of `amihud20` with
`−rank(median turnover 60d)` > **0.8**, **and** the two books' `E` within 1.0%/yr →
**ATTENTION-SCREEN-RESTATEMENT** (a re-labelling of a published VN fact, not an illiquidity
premium).

**R4 reversal gate (L9).** If L9's long quintile overlaps the already-dead 1-week-reversal
quintile ≥70% **and** its `E` is within 1.0%/yr of it → **REDUNDANT-WITH-KILLED-REVERSAL**.

**G2g PRICE-BASELINE CONTROL (standing lab rule since 2026-08-30; applies to L4, the only
look built on a non-price variable).** Re-run L4 with the **matched pure-price** variable
`mean(|ret|, 20)` — same window, same count, same construction, volume removed. If the price
control reproduces **≥ 70%** of L4's `E`, L4 is **kill-type 4** regardless of significance.
This rule has already killed two campaigns that had passed their own frozen bars.

**Standard battery, run for every look and reported in full whether it helps or hurts:**
per-year excess; TRAIN/TEST halves; universe **top-60 / top-150**; **tercile** instead of
quintile; min-hold **+1**; delay **+1**; cost bracket; crash-strip (top-20) and, for L9,
left-tail strip (worst-20); turnover ×/yr and the fee bill in %/yr; count of blocked
buys/sells and forced liquidations; **delisting rate of the book's holdings**.

**Simulator QA before any verdict is read (ported from `vn-factors/qa_sim.py`, all four must
pass or the campaign stops):** NULL not positively biased; ORACLE (next-hold return as the
signal) enormous; LAG-SHIFT monotone degrading; COST monotone decreasing; and the
independent weight-based accounting replication (`ls_spread`) correlating ≥0.99 with the
simulator's own equity.

---

## 9. MULTIPLICITY BUDGET (declared before the run)

| item | count |
|---|---|
| Primary looks (§2, declared sign, long-only quintile, monthly) | **9** |
| Mirror legs (bottom quintile of each — diagnostic, but a thing I could have selected) | **9** |
| Declared weekly-rebalance variants (L6 `clv10_wk` — the crypto survivor's own horizon; L9 — event-horizon match) | **2** |
| **TOTAL SIGNED SERIES = `n_trials` for DSR** | **20** |

Robustness-grid runs (cost bracket, universe size, tercile, min-hold, delay, strips) are
**not** additional trials: they are declared perturbations of an already-counted look and
**no variant may promote a KILL to a PASS.** A variant disagreeing with its primary is
reported as fragility.

**Honest note on inherited multiplicity, declared now:** these 9 corpses were selected from a
graveyard populated by ~134 alpha-factory looks plus the wider sweep. A strict accounting of
the *forking path that produced this shortlist* is therefore much larger than 20. DSR will be
reported **twice — at n_trials = 20 and at n_trials = 152** — and any `TRANSFERS` verdict
must clear DSR > 0.95 at **20**, with the 152 figure printed beside it as the honest upper
bound on the correction. I am not going to pretend the shortlist was drawn blind.

---

## 10. DECLARED DIAGNOSTICS (computed and reported; **not** candidates, not in `n_trials`)

* **D1 `ivol126` control** — idiosyncratic vol, `std(ret − α − β·ret_index)` over 126
  sessions. Used only to answer "does MAX/limit-up survive controlling for IVOL in VN, as
  Bali et al. claim it does in the US?". Reported as a correlation and an overlap, never
  scored as a book.
* **D2 limit-down event study (L9's mechanism reading).** Forward mean return at +5/+10/+21
  sessions after a name's first limit-down of a run, split by run length (1, 2, 3+ locks),
  **against the matched base rate of the same universe on the same dates.**
  **Rules that bind (CHECKLIST §6, §7b):** every hit-rate is reported **with its base rate and
  the lift**; event windows use `min_obs` and the number of truncated events is printed —
  **`np.nansum` over a fixed event window is forbidden.**
* **D3 Tết flow (power-capped).** Long VNINDEX from session −10 to +5 around Lunar New Year.
  **~17 events; power is stated up front: a 2% mean effect against 5% dispersion gives
  t ≈ 1.65 — below the bar by construction.** This diagnostic **cannot return TRANSFERS**;
  its verdict is capped at `INCONCLUSIVE-POWER` or `STILL-DEAD`. It exists to record the
  size and sign for a future campaign with a longer sample, not to be evidence today.
* **D4 survivorship reference.** EW buy-and-hold of *today's* VN30-core vs the index, to
  re-measure the ~+8.7pp/yr gift that `vn-factors` quantified, on this store.

---

## 11. EXPECTED FAILURE MODES (written now, so they cannot be rationalised later)

1. **Everything loses to the index.** `vn-factors` found every EW quintile loses to VN-Index
   because VN's index return concentrates in a few mega-caps. Most looks are therefore
   expected to reach at most `TRANSFERS-AS-SIGNAL`. This is anticipated, not a surprise to be
   explained away — it is why BAR-A and BAR-B are separate.
2. **L1/L2/L3 collapse into the dead low-vol basket** (a dozen permanent defensives, 83%
   month-over-month retention). Gate R1 catches it.
3. **L4 is the attention screen with a Greek name.** Gates R3 + G2g catch it.
4. **L5/L7 are momentum in disguise** — and VN momentum is dead at −9.9%/yr. Gate R2.
5. **L9 is a delisting lottery**: a few resurrections carry the book, and the rest go to zero.
   The two-tail strip and the delisting-rate report catch it.
6. **Limit-lock false positives from ex-dividend adjustments** inflate L3/L9's signals. The
   ±band detector cannot distinguish a lock from a large adjustment; frequency is reported.
7. **The store is never completed** → `BLOCKED-DATA`. A result computed on 53 surviving
   large-caps would be a curated-universe artifact and is forbidden by this pre-registration.

---

## 12. DISCLOSURES AT FREEZE TIME

1. **What I had looked at before freezing:** the source documents (ARCHITECTURE,
   PREREG-CHECKLIST, GRAVEYARD, the six alpha-factory PREREGs, `vn-factors` PREREG+FINDINGS,
   `vn-etf-overlay` FINDINGS, `vn-cost-verify` FINDINGS) and **data QC only** on the store:
   row counts, date ranges, dtypes, duplicate-`ts` counts, price ranges, the count of
   `|ret| > 7.5%` days on FPT/VNM/VNINDEX, the listing's exchange/type breakdown, and the
   refresh manifest's status counts. **No factor, signal, portfolio, excess return or
   correlation on VN data existed before this file was frozen.**
2. **`vn-factors`' published VN results are prior knowledge** and are used above as priors —
   explicitly for L4 (declared **NOT-BLIND**), L8 (the base's β and maxDD motivate the
   conditioning) and L9 (the reversal kill sets a low prior). This is disclosed rather than
   hidden; it is why L4 carries two mechanical gates it cannot argue with.
3. **Smoke test on an incomplete store — and how it is prevented from contaminating.**
   A code-validation run on the ~26 stock symbols currently present is necessary to prove the
   port executes. To stop it functioning as a peek, `qa_smoke.py` **prints no factor
   performance number at all**: per look it prints only plumbing (rebalance count, names per
   rebalance, annual turnover, blocked buys/sells, forced liquidations) plus the **sha256 of
   the equity series**, never its return. The simulator checks it does print — NULL, ORACLE,
   LAG-SHIFT, COST-MONOTONIC — are properties of the *simulator*, not of any candidate alpha.
   **Any change to a §2 formula, direction, parameter or bar after the smoke run will be
   reported in FINDINGS as a disclosed deviation, with its justification.**
4. **`n_trials` honesty** — see §9's inherited-multiplicity note.
5. **Authority.** Read-only campaign. No order, no `hlbot/live`, `hlbot/risk` or `configs/`
   file is touched, nothing is written to `data_store/`, no git commit is made by this
   campaign's author.
