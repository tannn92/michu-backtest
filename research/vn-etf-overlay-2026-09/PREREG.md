# PRE-REGISTRATION — campaign `vn-etf-overlay-2026-09`

**Frozen 2026-09-02, BEFORE any hypothesis computation.** Alpha Lab G0.
Researcher: opus5 subagent. Adjudicator: PM (S0). Stage ceiling: **Tier-1 / STAGE 1**.

Nothing here is a live change, an order, or a recommendation to trade. Read-only public data.

---

## 1. QUESTION (the ONE claim being tested)

Franchise **#014 trend-overlay** (`pos = 1 if close > SMA200 else 0`, long/flat, daily) is
VALIDATED on BTC/ETH (G0-G5, live) and has been shown to TRANSFER at index level on
SPY/QQQ, VNINDEX cash and VN30F1M futures (`vn30f-suite-2026-08` §3).

**Does it still transfer when the vehicle is a Vietnamese index ETF bought SPOT, at real
Vietnamese spot cost (commission + 0.1% sell tax + ETF spread), with the T+2 sell
constraint, and with the ETF's own tracking error / premium-discount in the signal?**

This is the first version of the question that the owner can actually act on: the household
has VN brokerage accounts, buys **spot / long-only**, and does **not** trade derivatives.
The futures test (`vn30f-suite` V2) explicitly could NOT answer it — futures cost is ~16×
lower than VN cash cost, and a futures series has no ETF tracking layer.

**Claim under test is #014's claim, unchanged: DRAWDOWN REDUCTION.** We do NOT claim
"beats buy-and-hold on return"; that was never #014's claim and will not be used as a
pass criterion (`research/trend-overlay-prereg.md`).

## 2. MECHANISM (Foundation-Analyst field — required)

Time-series momentum (TSMOM: Moskowitz-Ooi-Pedersen 2012; Faber 2007 TAA). Equity index
drawdowns are not i.i.d. shocks: deep bears are **persistent, autocorrelated multi-month
declines**, so a slow filter exits after the first leg and sits out the rest. Vietnam should
if anything be a FAVOURABLE host for the mechanism, because HOSE is retail- and
margin-dominated: forced deleveraging produces exactly the long, deep, self-reinforcing
declines (2018, 2022) the filter is designed to sit out.

The price paid for that insurance is mechanical and known in advance: (a) whipsaw switches in
range-bound markets, each costing a full spot round trip; (b) missing the first, sharpest leg
of every rebound, because the filter re-enters only after price is back above a 200-day
average.

**Why this could fail even though the mechanism is real:** VN spot round-trip cost is ~0.5%
(~14× the crypto 0.045%/switch assumption of the original #014 pre-reg and ~10× VN30F1M's
~0.05%). At ~8 switches/yr that is ~4%/yr of drag — enough to erase the entire Sharpe
improvement. A thin ETF's own price noise (premium/discount, wide spread, 10-VND tick) can
also add false crossings the underlying index never had.

## 3. GRAVEYARD-CHECK (required, `registry/GRAVEYARD.md` + prior VN campaigns)

| Nearest corpse / prior result | Why this campaign is NOT a repeat |
|---|---|
| **VN momentum / reversal / low-vol — KILL type 1** (`opus5-sweep/vn-factors`) | Those are CROSS-SECTIONAL stock-picking factors on a 1,554-name panel. This is a TIME-SERIES holding overlay on a single index vehicle. Different family, different mechanism, disjoint evidence. |
| **VN30F1M day-of-week — KILL** (`vn30f-suite`) | Calendar mining, 5-cell selection. This has a single pre-registered rule with no free parameter chosen on this data. |
| **VN30F1M SMA200 overlay — TRANSFERS** (`vn30f-suite` V2) | Same franchise, **but a futures instrument at ~0.05% RT cost and no ETF layer**. That campaign's own FINDINGS flags the cash version as untradeable at "T+2.5 and 0.4% round-trip fees" — this campaign tests exactly that objection with a real vehicle. |
| **Breadth/dispersion + F&G overlays — KILL type 4 (redundant with franchise)** | Those tried to ADD a new overlay. This one does not propose new alpha at all; it asks whether an existing, already-validated overlay survives a new cost/venue layer. |
| `vn-factors` fact: *"every equal-weighted basket loses to VN-Index; index return concentrates in mega-caps"* | Consistent with, and a reason for, this design: we do NOT build a basket. We buy the index vehicle itself. |

**What is genuinely new here:** the spot-cost layer, the sell tax, the T+2 constraint, and the
ETF-vs-index tracking layer. Nothing else.

## 4. DATA (frozen)

Source: VCI `POST https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart`, one symbol
per request, `timeFrame=ONE_DAY`, `countBack=6000`, headers identical to
`research/opus5-sweep-2026-08/vn-factors/fetch_vn_universe.py`. Fetched by
`fetch_etf.py` into `research/vn-etf-overlay-2026-09/scratch/daily/<SYM>.parquet`
(gitignored). `data_store/stock_vn/` is being refreshed by another agent in parallel and is
**not** written to by this campaign.

Pre-freeze coverage (data QC only — see §11):

| Symbol | n (vol>0) | first | last | dup | NaN | OHLC viol. | zero-vol days | median turnover last-250 (tỷ VND) |
|---|---|---|---|---|---|---|---|---|
| **E1VFVN30** (VN30) | 2,631 | 2016-01-07 | 2026-08-28 | 0 | 0 | 0 | 24 | **13.36** |
| FUEVFVND (VN Diamond) | 1,572 | 2020-05-12 | 2026-08-28 | 0 | 0 | 0 | 0 | **9.20** |
| FUEVN100 (VN100) | 1,522 | 2020-07-21 | 2026-08-28 | 0 | 0 | 0 | 0 | 1.37 |
| FUESSVFL (VNFIN LEAD) | 1,606 | 2020-03-18 | 2026-08-28 | 0 | 0 | 0 | 2 | 1.10 |
| FUESSV30 | 1,502 | 2020-08-18 | 2026-08-28 | 0 | 0 | 0 | 0 | 0.39 |
| FUEMAV30 | 1,422 | 2020-12-08 | 2026-08-28 | 0 | 0 | 0 | 1 | 0.20 |
| FUESSV50 (VNX50) | 2,204 | 2016-02-29 | 2026-08-28 | 0 | 0 | 0 | 414 | 0.14 |
| FUEDCMID | 977 | 2022-09-29 | 2026-08-28 | 0 | 0 | 0 | 0 | 0.08 |
| FUEKIV30 | 1,142 | 2022-01-07 | 2026-08-28 | 0 | 0 | 0 | 0 | 0.05 |
| FUEIP100 | 1,098 | 2021-10-12 | 2026-08-26 | 0 | 0 | 0 | 0 | 0.008 |

Indices VN30 / VNINDEX / VN100 requested from the same endpoint; if VCI's rate-limiter
(HTTP 418) is still blocking at run time, the **read-only fallback** is
`data_store/stock_vn/{VN30,VNINDEX,VN100}/1d/*.parquet` (same vendor, same endpoint, stored
in thousands VND, `scale=0.001`). Whichever source is used will be stated in FINDINGS, and
the ETF series common to both stores will be cross-checked for identity.

**Known / declared data facts frozen here:**
- VCI serves a **fake pre-listing pad** (flat price, volume 0) for some ETFs — FUESSV50 has
  199 padded bars at 10,000 VND before 2016-02-29. **Rule: drop all `volume == 0` bars
  before any computation.** (Same class of vendor artifact as the HL `n=0` candle rule.)
- VCI's daily history horizon starts **2016-01-07** for the ETFs, so E1VFVN30's 2014-10 →
  2015-12 listing history is NOT available. Sample = 10.6 years, ~2 full bear episodes.
- Last bar for every VCI symbol is **2026-08-28 (Fri)**; 2026-08-31 and 2026-09-01 are absent.
  Whether that is the 2/9 National-Day holiday block or a vendor lag is **not resolvable from
  the data** and will be reported as an open caveat, not silently assumed.
- `ts` is the bar date at UTC midnight; parse naive, do not tz-convert.
- **Adjustment status must be VERIFIED, not assumed.** ETF distributions, if not adjusted
  away, create a spurious one-day drop that both understates hold return and can trigger a
  false SMA cross. Test declared in §8-D3.

## 5. FROZEN SIGNAL AND EXECUTION MODEL

**Signal (no free parameter chosen on this data):**
- `sma_t = mean(close_{t-199..t})`, `min_periods = 200`.
- `sig_t = 1 if close_t > sma_t else 0`; **`sig_t = NaN` while the SMA is not warm** — the
  warm-up is EXCLUDED, never coerced to flat (the disclosed `vn30f-suite` bug).
- **S-ETF (PRIMARY):** signal computed on the ETF's own close.
- **S-IDX (secondary):** signal computed on the underlying index close, executed on the ETF.

**Execution (models what a manual VN retail trader can actually do):**
- Decide after the close of day *t*. Place an ATC / near-ATC order for day *t+1*. Fill at
  `close_{t+1}`. Therefore the position earns from `close_{t+1}` onward:
  `pos_held(u) = sig(u-2)`, P&L `= pos_held(u) * r_cc(u)` where `r_cc(u) = close_u/close_{u-1} - 1`.
  This is **BASE lag = shift(2)** and is the PRIMARY.
- Declared lag sensitivities (reported, not selected): **FAST = shift(1)** (fill at the
  decision close — the convention used by `#014` and by `vn30f-suite` V2, kept only so the
  transfer comparison is apples-to-apples) and **SLOW = shift(3)** (the mandated "+1 day
  delay" battery item).
- **T+2 SELL CONSTRAINT (explicitly simulated):** shares bought with a fill on day *F* cannot
  be sold before the close of day *F+2*. Implemented as a stateful loop: a sell fill whose
  scheduled day is `< F+2` is **postponed to `F+2`** (the position stays long in the interim
  and eats those returns). No such constraint on buying. Cash pays 0% while flat.

**Costs — VN spot, charged per side on each 0↔1 transition, as a fraction of notional:**

`one_way_buy = commission + spread_half`, `one_way_sell = commission + spread_half + 0.10% tax`
(0.10% personal-income tax on transfer of securities is charged on the SELL notional only).

Liquidity tiers frozen by a measured rule (median turnover over the last 250 bars with
volume > 0, computed pre-freeze as data QC and tabulated in §4):

| Tier | rule | members | spread_half BEST / MEDIAN / WORST |
|---|---|---|---|
| A | ≥ 5 tỷ VND/day | E1VFVN30, FUEVFVND | 0.03% / 0.05% / 0.15% |
| B | 0.5 – 5 tỷ VND/day | FUEVN100, FUESSVFL | 0.10% / 0.20% / 0.30% |
| C | < 0.5 tỷ VND/day | FUESSV30, FUEMAV30, FUESSV50, FUEDCMID, FUEKIV30, FUEIP100 | 0.20% / 0.40% / 0.80% |

Commission: BEST 0.10% / **MEDIAN 0.15%** / WORST 0.25% per side (VN online-broker range).

So for the PRIMARY (E1VFVN30, tier A, MEDIAN): buy 0.20%, sell 0.30%, **round trip 0.50%**.
Additionally the mandated **×2-cost** battery run doubles every component (RT 1.00%).
Tier-C members are reported but pre-declared **NOT INVESTABLE** whatever the numbers say
(median turnover 0.008–0.39 tỷ VND/day; FUEIP100 has 20.8% of days with high == low).

Buy-and-hold benchmark pays ONE buy-side cost at the start of the window and is not sold.
The overlay pays every switch. Sharpe = mean/std of the per-trading-day net return series
(flat days = 0.0) × √252, rf = 0. maxDD on the compounded equity curve.

## 6. FROZEN PASS RULE (transfer test — identical wording to `vn30f-suite` V2)

Evaluated **only** on the PRIMARY look (E1VFVN30, S-ETF, SMA200, BASE lag, MEDIAN cost),
against buy-and-hold **of that same ETF** over the **same post-warm-up window**:

- **T1 — maxDD(overlay) is less negative than maxDD(hold) in BOTH time-halves.**
- **T2 — Sharpe(overlay) ≥ Sharpe(hold) − 0.10.**

- `T1 ∧ T2` → **TRANSFERS**
- `¬T1 ∨ ¬T2` → **DOES-NOT-TRANSFER** + kill-type (2 = killed-by-costs if the gross book
  passes and the net book fails; 4 = redundant/no-benefit if the gross book already fails)
- **INCONCLUSIVE** is reserved for insufficient sample and is decided by a rule frozen here:
  fewer than **6 post-warm-up years** OR fewer than **15 switches** OR fewer than **2
  distinct maxDD episodes ≥ 15% in the hold benchmark**. Under this rule every secondary ETF
  except E1VFVN30 is INCONCLUSIVE-BY-CONSTRUCTION (all list 2020+, one cycle) and may only be
  reported as **sign agreement / disagreement**, never as an independent confirmation.

No other outcome vocabulary is admissible. Verdict is taken at MEDIAN cost; BEST and WORST
are reported as the robustness bracket.

## 7. LOOK LIST — CLOSED (multiplicity budget)

| # | Look | Role |
|---|---|---|
| 1 | **E1VFVN30, S-ETF, SMA200, BASE, MEDIAN** | **PRIMARY — the only look the verdict uses** |
| 2 | E1VFVN30 buy & hold, same window | benchmark (not a look, no free choice) |
| 3 | E1VFVN30, **S-IDX** (VN30 index signal → ETF execution) | secondary |
| 4-12 | FUEVFVND, FUEVN100, FUESSVFL, FUESSV30, FUEMAV30, FUESSV50, FUEDCMID, FUEKIV30, FUEIP100 — S-ETF, SMA200, BASE, MEDIAN | secondary, INCONCLUSIVE-by-construction, sign-agreement only |
| 13-15 | VN30, VNINDEX, VN100 index overlays (no vehicle) | reference only, untradeable |
| 16-18 | PRIMARY at SMA ∈ {100, 150, 250} | declared sensitivity — reported in full, NOT selected from |
| 19-20 | PRIMARY with re-entry/exit band ±2%, ±5% | declared sensitivity |
| 21-22 | PRIMARY at BEST and WORST cost | cost bracket |
| 23-24 | PRIMARY at FAST and SLOW lag | lag bracket |

**Declared multiplicity budget = 24 signed looks.** Because this is a *transfer test of an
already-validated franchise with one pre-specified primary and a 2-condition bar*, and not a
"pick the best of 24" search, DSR is **not** the operative gate; it is not claimed. The
budget is declared so a reader can discount the sensitivity grid appropriately. **No
parameter will be chosen on this data**: SMA200 is inherited from #014, the cost tiers are
frozen above, and the verdict is read off look #1 only.

## 8. MANDATORY BATTERY (downgrade-only; run after the frozen TEST)

- **B1 halves** — TRAIN/TEST by time, Sharpe and maxDD in each.
- **B2 crash-strip** — drop the top-20 pnl days from the overlay **and** from hold (matched
  control), re-read both.
- **B3 cost ×2** — every component doubled.
- **B4 delay +1** — SLOW lag.
- **B5 per-year** — return, Sharpe and maxDD by calendar year; worst year of each book.
- **B6 turnover** — switches/yr, time-in-market, total cost paid in %/yr.
- **B7 gross vs net** — the same book with zero cost, to separate kill-type 2 from kill-type 4.
- **D1 tracking** — ETF vs its index: daily return correlation, tracking error (std of daily
  difference, annualised), and the **drift of the price ratio ETF/index** (a price index pays
  no dividend but the ETF collects and reinvests/distributes them, while charging ~0.65%/yr
  management fee — so the ratio's slope is the empirical `dividend − fee` term, and its sign
  is a data-fact this campaign is expected to establish).
- **D2 signal disagreement** — on how many days do S-ETF and S-IDX disagree, and does the
  disagreement cost or earn?
- **D3 adjustment check** — locate days where the ETF return minus the index return is below
  −1.5%; test whether they cluster annually (⇒ unadjusted distributions) or not (⇒ adjusted).
- **D4 overnight vs intraday** — descriptive replication of `vn30f-suite` V3 on E1VFVN30
  (close→open vs open→close decomposition). **Descriptive data-fact, not a look, no verdict.**
- **CURRENT STATE** — for every symbol: latest close, SMA200, distance %, LONG/FLAT state,
  date of the last state flip, days in state. Deliverable for manual use.

## 9. EXPECTED FAILURE MODES (written before seeing any result)

1. **Cost drag.** ~8 switches/yr × 0.50% RT ≈ 4%/yr. If the ETF's gross overlay gains less
   than that, T2 fails and the verdict is DOES-NOT-TRANSFER, kill-type 2.
2. **Whipsaw amplification.** The ETF's own price is noisier than its index (spread, premium/
   discount, 10-VND tick ≈ 2.8 bps at 35,000 VND) → more crossings than the index signal → the
   S-ETF primary could lose to the S-IDX secondary. If so, the honest finding is "use the
   index signal", and it must be reported as such rather than swapped into the primary.
3. **Single-episode dependence.** If nearly all the DD benefit is 2022, T1 will fail in one
   half by construction and the result is one observation, not two.
4. **Short sample.** 10.6 years ≈ 2 bear episodes. Even a PASS is low-powered; the verdict
   ceiling for this campaign is a franchise-transfer statement, never new alpha.
5. **Unadjusted distributions** (D3) would contaminate both books; if found, the finding is
   BLOCKED-DATA, not a number.

## 10. WHAT A PASS DOES AND DOES NOT AUTHORISE

A PASS means: *#014's drawdown-reduction claim survives VN spot cost on a real, buyable
vehicle* — i.e. it is information for the owner's **manual, personal** account. It authorises
**nothing** in michu: no config, no engine change, no live unit, no capital. michu has no VN
venue and `run_from_config` has no VN instrument, so Tier-2 engine validation does not exist
and is not claimed. Every number in the FINDINGS is Tier-1.

## 11. PRE-FREEZE DISCLOSURE (what was computed before this file was frozen)

Data QC ONLY: row counts, first/last dates, duplicate/NaN counts, OHLC-consistency
violations, zero-volume-bar counts, maximum calendar gaps, counts of |daily return| > 8%
(HOSE limit is ±7%, so this is a data-error probe), the first and last raw rows of
E1VFVN30 and FUESSV50 (to detect the pre-listing pad), the weekday of the last bar, tick
size in bps, fraction of days with high == low, and median daily turnover (used to freeze
the cost tiers in §5).

**No SMA, no signal, no position, no P&L, no ETF/index ratio, and no return statistic of any
kind** was computed on any symbol before this file was frozen.

## 12. RUN DISCIPLINE

`harness.py` implements this file exactly and is executed **once**; stdout → `out_run.txt`,
table → `results.csv`. The battery (§8) may only downgrade. No parameter is tuned after the
run. Any deviation from this file is disclosed in FINDINGS with before/after numbers.
